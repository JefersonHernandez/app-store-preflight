#!/usr/bin/env python3
"""
app-store-preflight — static pre-submission compliance scan for App Store and Google Play.

Scans a mobile project (Expo / React Native, native iOS, native Android, Flutter) for
the issues that most often get builds rejected, and prints a verdict:

  BLOCKED  at least one critical finding (exit code 2)
  REVIEW   high-severity findings to verify (exit code 1 with --strict, else 0)
  CLEAR    nothing above medium

Python 3.8+ standard library only. Nothing is modified and nothing is sent over the network.

Usage:
  python3 preflight.py /path/to/app
  python3 preflight.py /path/to/app --platform ios --format md --output report.md
  python3 preflight.py /path/to/app --expo-config      # evaluate app.config.js via `npx expo config`
  python3 preflight.py /path/to/app --deep             # also scan native code of direct dependencies
"""
from __future__ import annotations

import argparse
import base64
import fnmatch
import json
import os
import plistlib
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple

__version__ = "1.0.0"

HERE = Path(__file__).resolve().parent
DEFAULT_RULES = HERE.parent / "rules" / "rules.json"

SEV_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
ANDROID_NS = "{http://schemas.android.com/apk/res/android}"
TOOLS_NS = "{http://schemas.android.com/tools}"

EXCLUDE_DIRS = {
    "node_modules", ".git", "Pods", "build", ".gradle", ".expo", ".expo-shared", "dist",
    "web-build", "coverage", "DerivedData", ".idea", ".vscode", "vendor", ".next",
    "__tests__", "__mocks__", "e2e", "test", "tests", "fixtures", "storybook", ".storybook",
    ".dart_tool", ".pub-cache", ".symlinks", "Flutter", "intermediates", "generated", ".cxx",
}
EXCLUDE_FILE_PATTERNS = ("*.test.*", "*.spec.*", "*.stories.*", "*.min.js", "*.map", "*.d.ts")
CODE_EXT = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".swift", ".m", ".mm", ".h", ".kt", ".java", ".dart"}
JS_EXT = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
NATIVE_IOS_EXT = {".swift", ".m", ".mm", ".h", ".c", ".cc", ".cpp"}
TEXT_EXT = CODE_EXT | {".json", ".strings", ".xml", ".arb", ".yaml", ".yml"}
MAX_FILE_BYTES = 1_500_000
MAX_FILES = 25_000
MAX_EVIDENCE = 6


# --------------------------------------------------------------------------------------
# Signal tables (dependency names → feature). Edit freely; they are plain data.
# --------------------------------------------------------------------------------------

TRACKING_SDKS = {
    "react-native-google-mobile-ads", "react-native-fbsdk-next", "react-native-fbsdk", "react-native-appsflyer",
    "react-native-adjust", "react-native-branch", "expo-ads-admob", "expo-facebook", "react-native-applovin-max",
    "@react-native-firebase/admob", "react-native-kochava-tracker", "@singular-labs/react-native",
    "google_mobile_ads", "facebook_app_events", "appsflyer_sdk", "adjust_sdk", "flutter_branch_sdk", "applovin_max",
}
ATT_SDKS = {"expo-tracking-transparency", "react-native-tracking-transparency", "app_tracking_transparency"}

SOCIAL_LOGIN_SDKS = {
    "@react-native-google-signin/google-signin", "react-native-google-signin", "react-native-fbsdk-next",
    "expo-facebook", "google_sign_in", "flutter_facebook_auth", "@react-native-seoul/kakao-login",
    "@xmartlabs/react-native-line", "react-native-line-sdk", "twitter_login",
}
APPLE_LOGIN_SDKS = {
    "expo-apple-authentication", "@invertase/react-native-apple-authentication",
    "react-native-apple-authentication", "sign_in_with_apple", "the_apple_sign_in",
}
PAYMENT_SDKS = {
    "@stripe/stripe-react-native", "react-native-paypal", "react-native-braintree-dropin-ui",
    "react-native-mercadopago-px", "@mercadopago/sdk-react", "react-native-razorpay", "@adyen/react-native",
    "react-native-square-in-app-payments", "react-native-payments", "react-native-checkout-mercadopago",
    "flutter_stripe", "mercado_pago_mobile_checkout", "razorpay_flutter", "flutter_paypal",
}
IAP_SDKS = {
    "react-native-iap", "expo-iap", "react-native-purchases", "react-native-purchases-ui", "expo-in-app-purchases",
    "react-native-adapty", "react-native-qonversion", "@superwall/react-native-superwall",
    "in_app_purchase", "purchases_flutter", "flutter_inapp_purchase", "adapty_flutter", "qonversion_flutter",
}
AI_SDKS = {
    "openai", "@anthropic-ai/sdk", "@google/generative-ai", "@google/genai", "groq-sdk", "@mistralai/mistralai",
    "replicate", "langchain", "@langchain/core", "@langchain/openai", "@langchain/anthropic", "ai",
    "@ai-sdk/openai", "@ai-sdk/anthropic", "@ai-sdk/google", "@react-native-firebase/ai",
    "@react-native-firebase/vertexai", "cohere-ai", "together-ai", "@huggingface/inference",
    "google_generative_ai", "firebase_vertexai", "firebase_ai", "dart_openai", "langchain_dart",
    "@elevenlabs/react-native", "elevenlabs",
}
AI_ENDPOINTS = re.compile(
    r"(api\.openai\.com|api\.anthropic\.com|generativelanguage\.googleapis\.com|aiplatform\.googleapis\.com|"
    r"api\.groq\.com|api\.mistral\.ai|api\.deepseek\.com|openrouter\.ai/api|api\.together\.xyz|api\.cohere\.(ai|com)|"
    r"api\.elevenlabs\.io|api\.perplexity\.ai|api\.x\.ai)"
)
UGC_SDKS = {
    "stream-chat-react-native", "stream-chat-expo", "stream-chat", "@sendbird/chat", "@sendbird/uikit-react-native",
    "react-native-gifted-chat", "@cometchat/chat-sdk-react-native", "@twilio/conversations",
    "stream_chat_flutter", "sendbird_chat_sdk", "flutter_chat_ui", "dash_chat_2",
}
AUDIO_SDKS = {"expo-av", "expo-audio", "react-native-track-player", "react-native-video", "expo-video",
              "react-native-sound", "react-native-audio-api", "just_audio", "audioplayers", "audio_service"}
VOIP_SDKS = {"react-native-callkeep", "react-native-voip-push-notification", "@stream-io/video-react-native-sdk",
             "react-native-agora", "@livekit/react-native", "react-native-webrtc", "react-native-twilio-video-webrtc",
             "flutter_callkit_incoming", "agora_rtc_engine"}
BLE_SDKS = {"react-native-ble-plx", "react-native-ble-manager", "flutter_blue_plus", "flutter_reactive_ble"}
HEALTH_IOS_SDKS = {"react-native-health", "@kingstinct/react-native-healthkit", "health", "react-native-apple-healthkit"}
HEALTH_ANDROID_PLUGINS = {"react-native-health-connect", "expo-health-connect", "health"}

# dependency → [(Info.plist key, Expo config-plugin option or None)]
IOS_PERMISSION_DEPS: Dict[str, List[Tuple[str, Optional[str]]]] = {
    "expo-camera": [("NSCameraUsageDescription", "cameraPermission"), ("NSMicrophoneUsageDescription", "microphonePermission")],
    "expo-image-picker": [("NSPhotoLibraryUsageDescription", "photosPermission"), ("NSCameraUsageDescription", "cameraPermission"),
                          ("NSMicrophoneUsageDescription", "microphonePermission")],
    "expo-media-library": [("NSPhotoLibraryUsageDescription", "photosPermission"),
                           ("NSPhotoLibraryAddUsageDescription", "savePhotosPermission")],
    "expo-location": [("NSLocationWhenInUseUsageDescription", "locationWhenInUsePermission")],
    "expo-contacts": [("NSContactsUsageDescription", "contactsPermission")],
    "expo-calendar": [("NSCalendarsUsageDescription", "calendarPermission"), ("NSRemindersUsageDescription", "remindersPermission")],
    "expo-local-authentication": [("NSFaceIDUsageDescription", "faceIDPermission")],
    "expo-sensors": [("NSMotionUsageDescription", "motionPermission")],
    "expo-tracking-transparency": [("NSUserTrackingUsageDescription", "userTrackingPermission")],
    "expo-av": [("NSMicrophoneUsageDescription", "microphonePermission")],
    "expo-audio": [("NSMicrophoneUsageDescription", "microphonePermission")],
    "expo-barcode-scanner": [("NSCameraUsageDescription", "cameraPermission")],
    "react-native-vision-camera": [("NSCameraUsageDescription", None)],
    "react-native-image-picker": [("NSPhotoLibraryUsageDescription", None), ("NSCameraUsageDescription", None)],
    "react-native-image-crop-picker": [("NSPhotoLibraryUsageDescription", None), ("NSCameraUsageDescription", None)],
    "@react-native-community/geolocation": [("NSLocationWhenInUseUsageDescription", None)],
    "react-native-geolocation-service": [("NSLocationWhenInUseUsageDescription", None)],
    "react-native-contacts": [("NSContactsUsageDescription", None)],
    "react-native-ble-plx": [("NSBluetoothAlwaysUsageDescription", None)],
    "react-native-ble-manager": [("NSBluetoothAlwaysUsageDescription", None)],
    "react-native-nfc-manager": [("NFCReaderUsageDescription", None)],
    "@react-native-voice/voice": [("NSSpeechRecognitionUsageDescription", None), ("NSMicrophoneUsageDescription", None)],
    "react-native-health": [("NSHealthShareUsageDescription", None)],
    "@kingstinct/react-native-healthkit": [("NSHealthShareUsageDescription", None)],
    "react-native-biometrics": [("NSFaceIDUsageDescription", None)],
    "react-native-touch-id": [("NSFaceIDUsageDescription", None)],
    "react-native-audio-recorder-player": [("NSMicrophoneUsageDescription", None)],
    "image_picker": [("NSPhotoLibraryUsageDescription", None), ("NSCameraUsageDescription", None)],
    "camera": [("NSCameraUsageDescription", None), ("NSMicrophoneUsageDescription", None)],
    "geolocator": [("NSLocationWhenInUseUsageDescription", None)],
    "location": [("NSLocationWhenInUseUsageDescription", None)],
    "local_auth": [("NSFaceIDUsageDescription", None)],
    "flutter_contacts": [("NSContactsUsageDescription", None)],
    "contacts_service": [("NSContactsUsageDescription", None)],
    "flutter_blue_plus": [("NSBluetoothAlwaysUsageDescription", None)],
    "health": [("NSHealthShareUsageDescription", None)],
    "speech_to_text": [("NSSpeechRecognitionUsageDescription", None), ("NSMicrophoneUsageDescription", None)],
    "record": [("NSMicrophoneUsageDescription", None)],
    "mobile_scanner": [("NSCameraUsageDescription", None)],
    "app_tracking_transparency": [("NSUserTrackingUsageDescription", None)],
}
EXPO_PLUGIN_DEFAULT = "Allow $(PRODUCT_NAME) to access this resource (Expo plugin default)"

# Permissions some Expo packages add on Android when node_modules is not available to read them.
EXPO_ANDROID_IMPLIED = {
    "expo-camera": ["android.permission.CAMERA", "android.permission.RECORD_AUDIO"],
    "expo-location": ["android.permission.ACCESS_COARSE_LOCATION", "android.permission.ACCESS_FINE_LOCATION"],
    "expo-contacts": ["android.permission.READ_CONTACTS", "android.permission.WRITE_CONTACTS"],
    "expo-calendar": ["android.permission.READ_CALENDAR", "android.permission.WRITE_CALENDAR"],
    "expo-media-library": ["android.permission.READ_MEDIA_IMAGES", "android.permission.READ_MEDIA_VIDEO"],
    "expo-av": ["android.permission.RECORD_AUDIO"],
    "expo-audio": ["android.permission.RECORD_AUDIO"],
}

REQUIRED_REASON_APIS = {
    "NSPrivacyAccessedAPICategoryUserDefaults": re.compile(r"\b(NSUserDefaults|UserDefaults)\b"),
    "NSPrivacyAccessedAPICategoryFileTimestamp": re.compile(
        r"\b(NSFileCreationDate|NSFileModificationDate|NSURLContentModificationDateKey|NSURLCreationDateKey|"
        r"contentModificationDateKey|creationDateKey|fileModificationDate|getattrlist|getattrlistbulk|fgetattrlist|"
        r"fstatat|fstat|lstat)\b|(?<![\w.])stat\("),
    "NSPrivacyAccessedAPICategorySystemBootTime": re.compile(r"\b(systemUptime|mach_absolute_time)\b"),
    "NSPrivacyAccessedAPICategoryDiskSpace": re.compile(
        r"\b(volumeAvailableCapacity\w*|NSFileSystemFreeSize|NSFileSystemSize|NSURLVolumeAvailableCapacity\w*|"
        r"statfs|statvfs|fstatfs|fstatvfs)\b"),
    "NSPrivacyAccessedAPICategoryActiveKeyboards": re.compile(r"\bactiveInputModes\b"),
}

SMS_CALL_PERMS = {
    "READ_SMS", "SEND_SMS", "RECEIVE_SMS", "RECEIVE_MMS", "RECEIVE_WAP_PUSH", "WRITE_SMS", "READ_CALL_LOG",
    "WRITE_CALL_LOG", "PROCESS_OUTGOING_CALLS", "READ_CELL_BROADCASTS",
}
RESTRICTED_PERMS = {  # permission → (severity, alternative)
    "QUERY_ALL_PACKAGES": ("high", "declare specific packages/intents in <queries> instead"),
    "MANAGE_EXTERNAL_STORAGE": ("high", "use MediaStore or the Storage Access Framework"),
    "REQUEST_INSTALL_PACKAGES": ("high", "only app stores, file managers, browsers and approved updaters may use it"),
    "USE_EXACT_ALARM": ("high", "reserved for alarm and calendar apps; use inexact alarms or WorkManager"),
    "USE_FULL_SCREEN_INTENT": ("high", "on Android 14+ only calling and alarm apps get it by default"),
    "BIND_ACCESSIBILITY_SERVICE": ("high", "Accessibility API is for disability tools; declaration required"),
    "SCHEDULE_EXACT_ALARM": ("medium", "denied by default on Android 14+; prefer inexact alarms unless timing is core"),
    "SYSTEM_ALERT_WINDOW": ("medium", "overlays need a strong user-facing reason"),
    "READ_PHONE_STATE": ("medium", "usually added by old libraries; it exposes device identifiers — remove or declare in Data safety"),
    "READ_PHONE_NUMBERS": ("medium", "device identifiers — remove or declare in Data safety"),
    "BODY_SENSORS": ("medium", "health data — complete the Health apps declaration"),
    "BODY_SENSORS_BACKGROUND": ("high", "background health sensors — Health apps declaration and strong justification"),
    "ACTIVITY_RECOGNITION": ("low", "physical activity data — declare in Data safety (Health & fitness)"),
}

SECRET_PATTERNS = [
    ("OpenAI secret key", re.compile(r"\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_\-]{32,}")),
    ("Anthropic API key", re.compile(r"\bsk-ant-[A-Za-z0-9_\-]{20,}")),
    ("Stripe secret key", re.compile(r"\b(?:sk|rk)_live_[0-9A-Za-z]{20,}")),
    ("AWS access key id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Private key block", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----")),
    ("Google service account", re.compile(r"\"private_key_id\"\s*:")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{10,}")),
    ("Groq API key", re.compile(r"\bgsk_[A-Za-z0-9]{40,}")),
]
JWT_RE = re.compile(r"eyJ[A-Za-z0-9_\-]{10,}\.(eyJ[A-Za-z0-9_\-]{10,})\.[A-Za-z0-9_\-]{10,}")
PUBLIC_SECRET_NAME = re.compile(r"^(EXPO_PUBLIC|REACT_APP|NEXT_PUBLIC|VITE)_\w*(SECRET|PRIVATE|SERVICE_ROLE|OPENAI|ANTHROPIC|"
                                r"GEMINI|GROQ|MISTRAL|STRIPE_SECRET|SK_|ADMIN|PASSWORD)\w*", re.I)

RE_SIGNUP = re.compile(r"(?i)(createUserWithEmailAndPassword|auth\.signUp\b|\.signUp\(|signUpWith\w*|['\"/]register['\"/]|"
                       r"['\"/]signup['\"/]|\bsign up\b|create (an |your )?account|crear (una |tu )?cuenta|registrarse|reg[ií]strate)")
RE_DELETE = re.compile(r"(?i)(delete ?(my |your )?account|deleteAccount|delete_account|deleteUser|deleteMe\b|user\.delete\(\)|"
                       r"currentUser\??\.delete\(|eliminar (mi |tu )?cuenta|borrar (mi |tu )?cuenta|eliminarCuenta|"
                       r"accounts?/(me/)?delete|darse de baja)")
RE_LOGIN = re.compile(r"(?i)(signInWith\w*|\.signIn\(|\blogin\b|log ?in\b|iniciar sesi[oó]n|secureTextEntry)")
RE_PRIVACY = re.compile(r"(?i)(privacy[-_ ]?policy|pol[ií]tica de privacidad|aviso de privacidad|/privacy\b|/privacidad\b|privacyUrl)")
RE_TERMS = re.compile(r"(?i)(terms (of use|of service|and conditions)|t[eé]rminos (y condiciones|de uso|del servicio)|/terms\b|"
                      r"/terminos\b|\bEULA\b|stdeula|termsUrl)")
RE_RESTORE = re.compile(r"(?i)(restorePurchases?|restoreTransactions|restoreCompletedTransactions|getAvailablePurchases|"
                        r"restore purchases|restaurar compras|AppStore\.sync|Purchases\.restore)")
RE_IAP_NATIVE = re.compile(r"\b(SKPaymentQueue|SKProductsRequest|Product\.products\(|BillingClient\.newBuilder)\b")
RE_PAY_LINKS = re.compile(r"(checkout\.stripe\.com|buy\.stripe\.com|paypal\.com/(checkout|cgi-bin/webscr)|mercadopago\.com(\.\w+)?/checkout|mpago\.la/)")
RE_AI_CONSENT = re.compile(r"(?i)(ai[_ -]?consent|consent\w*.{0,40}\b(AI|IA)\b|\b(AI|IA)\b.{0,40}consent\w*|consentimiento.{0,40}\bIA\b|"
                           r"third[- ]party AI|IA de terceros|(share|send|compart\w+|env\w+).{0,40}(OpenAI|Anthropic|Gemini|ChatGPT|Claude))")
RE_UGC_CODE = re.compile(r"\b(createPost|addComment|postComment|createComment|uploadPost|publishPost|sendChatMessage)\b")
RE_REPORT = re.compile(r"(?i)(report (this|user|post|message|content|abuse)|report(User|Content|Post|Message|Abuse)\b|reportar|denunciar|"
                       r"block (this )?user|blockUser|bloquear (al )?usuario)")
RE_PLACEHOLDER = re.compile(r"(?i)(lorem ipsum|coming soon|pr[oó]ximamente|under construction|en construcci[oó]n)")
RE_OTHER_PLATFORM = re.compile(r"""(['"`])[^'"`\n]{0,120}\b(Google Play|Play Store|Android)\b[^'"`\n]{0,120}\1|"""
                               r""">[^<>{}\n]{0,120}\b(Google Play|Play Store|Android)\b[^<>{}\n]{0,120}<""")
RE_HTTP = re.compile(r"""['"`]http://(?!localhost|127\.0\.0\.1|0\.0\.0\.0|10\.0\.2\.2|10\.0\.3\.2|192\.168\.|schemas\.|www\.w3\.org|"""
                     r"""ns\.adobe\.com|www\.apple\.com/DTDs|xml\.org|purl\.org)[^'"`\s]+""")
RE_GENERIC_PURPOSE = re.compile(
    r"(?i)^\s*(allow \$\(PRODUCT_NAME\)|\$\(PRODUCT_NAME\) (would like|needs|wants|requires)|this app (needs|requires|uses|would like)|"
    r"we need (access|your)|needs? access|requires? access|necesitamos acceso|la app(licaci[oó]n)? necesita|permit(e|ir) (a )?\$\(PRODUCT_NAME\)|"
    r"todo|tbd|placeholder)")
RE_WL_ENV = re.compile(r"process\.env\.(APP_VARIANT|BRAND|CLIENT|TENANT|FLAVOR|WHITE_?LABEL|APP_ENV_CLIENT|COMPANY)\w*")

SDK_DECLARATIONS = {  # dependency → what to declare in App Privacy / Data safety
    "@react-native-firebase/analytics": "Analytics: App interactions, Device or other IDs (app-instance ID); Advertising ID on Android unless disabled",
    "@react-native-firebase/crashlytics": "Crash logs, Diagnostics, Device or other IDs (App functionality / Analytics)",
    "@react-native-firebase/messaging": "Device or other IDs (push token) — App functionality",
    "@react-native-firebase/auth": "Email address, User IDs (+ Name/Phone if collected) — Account management",
    "@react-native-firebase/firestore": "Whatever user data you store (User content, IDs) — App functionality",
    "@react-native-firebase/storage": "Photos/Videos/Files uploaded by the user",
    "firebase": "Depends on modules used: Auth (Email, User IDs), Analytics (App interactions, IDs), Storage (User content)",
    "@sentry/react-native": "Crash logs, Diagnostics; User IDs/Email if you call setUser()",
    "sentry-expo": "Crash logs, Diagnostics; User IDs/Email if you call setUser()",
    "sentry_flutter": "Crash logs, Diagnostics; User IDs/Email if you call setUser()",
    "expo-notifications": "Device or other IDs (push token) — App functionality",
    "react-native-onesignal": "Device or other IDs, Product interaction; Location if enabled — App functionality / Analytics",
    "onesignal_flutter": "Device or other IDs, Product interaction; Location if enabled",
    "@supabase/supabase-js": "Email address, User IDs + any user content you store",
    "aws-amplify": "Email address, User IDs (Cognito) + any data you store; Analytics if Pinpoint is used",
    "@clerk/clerk-expo": "Email address, Name, User IDs — Account management",
    "mixpanel-react-native": "Product interaction, User/Device IDs — Analytics",
    "@amplitude/analytics-react-native": "Product interaction, User/Device IDs — Analytics",
    "@segment/analytics-react-native": "Product interaction, IDs — Analytics (plus every downstream destination)",
    "posthog-react-native": "Product interaction, IDs; session replay = screen content",
    "@datadog/mobile-react-native": "Crash logs, Performance data, Product interaction",
    "react-native-appsflyer": "Device or other IDs, Advertising data — Tracking (ATT required)",
    "react-native-adjust": "Device or other IDs, Advertising data — Tracking (ATT required)",
    "react-native-branch": "Device or other IDs, Product interaction — Attribution/Tracking",
    "react-native-fbsdk-next": "Device or other IDs, Product interaction, Advertising data — Tracking (ATT required)",
    "react-native-google-mobile-ads": "Device or other IDs, Advertising data, Coarse location — Third-party advertising / Tracking",
    "react-native-purchases": "Purchase history, User IDs (RevenueCat) — App functionality / Analytics",
    "react-native-iap": "Purchase history — App functionality",
    "expo-iap": "Purchase history — App functionality",
    "@stripe/stripe-react-native": "Payment info collected and processed by Stripe — declare as collected; Purchase history",
    "@intercom/intercom-react-native": "Name, Email, Customer support messages, Product interaction",
    "expo-location": "Precise and/or Approximate location (purpose: App functionality)",
    "react-native-maps": "Location only if you show or send the user's location",
    "@rnmapbox/maps": "Location only if you show or send the user's location; Mapbox telemetry (disable or declare)",
    "expo-contacts": "Contacts",
    "expo-calendar": "Calendar events",
    "expo-camera": "Photos or videos (if stored or uploaded); Audio if recording",
    "expo-image-picker": "Photos or videos (if uploaded)",
    "expo-av": "Audio data (if recording)",
    "react-native-health": "Health and fitness data (HealthKit)",
    "@kingstinct/react-native-healthkit": "Health and fitness data (HealthKit)",
    "react-native-health-connect": "Health and fitness data (Health Connect) + Health apps declaration",
    "expo-sensors": "Fitness (motion/pedometer) if collected",
}


# --------------------------------------------------------------------------------------
# Data structures
# --------------------------------------------------------------------------------------

@dataclass
class Finding:
    rule_id: str
    evidence: List[str] = field(default_factory=list)
    note: str = ""
    severity: Optional[str] = None  # override rule default


@dataclass
class PlistEntry:
    value: object
    source: str


def rel(root: Path, p: Path) -> str:
    try:
        return str(p.relative_to(root))
    except ValueError:
        return str(p)


def parse_version(v: Optional[str]) -> Optional[Tuple[int, ...]]:
    if not v:
        return None
    m = re.search(r"(\d+)(?:\.(\d+))?(?:\.(\d+))?", str(v))
    if not m:
        return None
    return tuple(int(x) for x in m.groups() if x is not None)


def load_json(p: Path) -> Optional[dict]:
    try:
        return json.loads(p.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        return None


def load_plist(p: Path) -> Optional[dict]:
    try:
        with p.open("rb") as fh:
            data = plistlib.load(fh)
        return data if isinstance(data, dict) else None
    except Exception:
        # Xcode build-setting placeholders occasionally break strict parsers; try a lenient pass.
        try:
            txt = p.read_text(encoding="utf-8", errors="replace")
            return plistlib.loads(txt.encode("utf-8")) if txt.strip() else None
        except Exception:
            return None


# --------------------------------------------------------------------------------------
# Project model
# --------------------------------------------------------------------------------------

class Project:
    def __init__(self, root: Path, expo_config: bool = False, deep: bool = False, extra_excludes: Iterable[str] = ()):
        self.root = root.resolve()
        self.deep = deep
        self.notes: List[str] = []
        self.extra_excludes = set(extra_excludes)
        self.files: List[Path] = self._walk()
        self._text_cache: Dict[Path, str] = {}

        self.pkg = load_json(self.root / "package.json") or {}
        self.deps: Dict[str, str] = dict(self.pkg.get("dependencies") or {})
        self.dev_deps: Dict[str, str] = dict(self.pkg.get("devDependencies") or {})
        self.pubspec_deps: Set[str] = self._read_pubspec()
        self.all_deps: Set[str] = set(self.deps) | self.pubspec_deps

        self.has_node_modules = (self.root / "node_modules").is_dir()
        self.is_flutter = (self.root / "pubspec.yaml").is_file()
        self.is_expo = "expo" in self.deps
        self.is_rn = "react-native" in self.deps or self.is_expo
        self.ios_dir = self.root / "ios"
        self.android_dir = self.root / "android"
        self.has_ios_native = self.ios_dir.is_dir() or any(p.suffix == ".pbxproj" for p in self.files)
        self.has_android_native = self.android_dir.is_dir() or any(p.name == "AndroidManifest.xml" for p in self.files)

        self.expo: dict = {}
        self.expo_dynamic = False
        self.expo_evaluated = False
        self.expo_introspected: dict = {}
        self._load_expo(expo_config)

        self.expo_sdk = self._expo_sdk_version()
        self.rn_version = self._rn_version()

        self.plists = [(p, d) for p in self.files if p.name == "Info.plist" and self._is_app_plist(p)
                       for d in [load_plist(p)] if d is not None]
        self.privacy_manifests = [(p, d) for p in self.files if p.name == "PrivacyInfo.xcprivacy"
                                  for d in [load_plist(p)] if d is not None]
        self.entitlements = [(p, d) for p in self.files if p.suffix == ".entitlements"
                             for d in [load_plist(p)] if d is not None]
        self.manifests = [(p, t) for p in self.files if p.name == "AndroidManifest.xml" and self._is_main_manifest(p)
                          for t in [self._parse_xml(p)] if t is not None]
        self.gradle_files = {p: self.text(p) for p in self.files
                             if p.name in ("build.gradle", "build.gradle.kts", "gradle.properties", "libs.versions.toml")}

        self.platforms: Set[str] = set()
        if self.is_expo or self.has_ios_native or self.is_flutter:
            self.platforms.add("ios")
        if self.is_expo or self.has_android_native or self.is_flutter:
            self.platforms.add("android")
        if not self.platforms and self.is_rn:
            self.platforms = {"ios", "android"}

    # ---------------- file system ----------------
    def _walk(self) -> List[Path]:
        out: List[Path] = []
        for dirpath, dirnames, filenames in os.walk(self.root):
            d = Path(dirpath)
            dirnames[:] = [n for n in dirnames if n not in EXCLUDE_DIRS and n not in self.extra_excludes
                           and not n.endswith(".xcassets") and not n.startswith(".")
                           or n in (".github",)]
            for fn in filenames:
                if any(fnmatch.fnmatch(fn, pat) for pat in EXCLUDE_FILE_PATTERNS):
                    continue
                out.append(d / fn)
                if len(out) >= MAX_FILES:
                    self.notes.append(f"File limit ({MAX_FILES}) reached; scan is partial.")
                    return out
        return out

    def text(self, p: Path) -> str:
        if p in self._text_cache:
            return self._text_cache[p]
        try:
            if p.stat().st_size > MAX_FILE_BYTES:
                t = ""
            else:
                t = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            t = ""
        self._text_cache[p] = t
        return t

    def files_with_ext(self, exts: Set[str]) -> List[Path]:
        return [p for p in self.files if p.suffix in exts]

    def grep(self, pattern: re.Pattern, exts: Set[str], limit: int = MAX_EVIDENCE,
             files: Optional[List[Path]] = None) -> List[str]:
        hits: List[str] = []
        for p in files if files is not None else self.files_with_ext(exts):
            t = self.text(p)
            if not t or not pattern.search(t):
                continue
            for i, line in enumerate(t.splitlines(), 1):
                if pattern.search(line):
                    hits.append(f"{rel(self.root, p)}:{i}: {line.strip()[:140]}")
                    if len(hits) >= limit:
                        return hits
        return hits

    def any_match(self, pattern: re.Pattern, exts: Set[str]) -> bool:
        return any(pattern.search(self.text(p)) for p in self.files_with_ext(exts))

    def _is_app_plist(self, p: Path) -> bool:
        parts = set(p.relative_to(self.root).parts)
        if parts & {"Pods", "Tests", "UITests"} or any(x.endswith(("Tests", "UITests")) for x in parts):
            return False
        return True

    def _is_main_manifest(self, p: Path) -> bool:
        parts = p.relative_to(self.root).parts
        return not any(x.startswith("debug") or x in ("androidTest", "test", "testDebug") for x in parts)

    @staticmethod
    def _parse_xml(p: Path) -> Optional[ET.Element]:
        try:
            return ET.parse(p).getroot()
        except Exception:
            return None

    def _read_pubspec(self) -> Set[str]:
        p = self.root / "pubspec.yaml"
        if not p.is_file():
            return set()
        deps: Set[str] = set()
        section = None
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            if re.match(r"^(dependencies|dev_dependencies|dependency_overrides):", line):
                section = line.split(":")[0]
                continue
            if re.match(r"^\S", line):
                section = None
            m = re.match(r"^  ([A-Za-z0-9_]+):", line)
            if m and section == "dependencies":
                deps.add(m.group(1))
        return deps

    # ---------------- Expo ----------------
    def _load_expo(self, evaluate: bool) -> None:
        app_json = load_json(self.root / "app.json")
        if isinstance(app_json, dict):
            self.expo = app_json.get("expo", app_json) if isinstance(app_json.get("expo", app_json), dict) else {}
        dyn = [n for n in ("app.config.js", "app.config.ts", "app.config.mjs", "app.config.cjs") if (self.root / n).is_file()]
        if dyn:
            self.expo_dynamic = True
            for n in dyn:
                self.files_dynamic_config = self.root / n
        if not self.is_expo:
            return
        if evaluate or (self.expo_dynamic and evaluate):
            self._evaluate_expo_config()
        elif self.expo_dynamic:
            self.notes.append("Dynamic Expo config (app.config.*) was read statically. Re-run with --expo-config "
                              "(and the brand's env vars) for exact results.")
            self._static_parse_dynamic_config()

    def _evaluate_expo_config(self) -> None:
        if not (self.root / "node_modules" / "expo").is_dir():
            self.notes.append("--expo-config needs node_modules (run npm/yarn install first); fell back to static parsing.")
            self._static_parse_dynamic_config()
            return
        for kind in ("introspect", "public"):
            try:
                res = subprocess.run(["npx", "--no-install", "expo", "config", "--json", "--type", kind],
                                     cwd=self.root, capture_output=True, text=True, timeout=240)
            except Exception as exc:  # npx missing, timeout...
                self.notes.append(f"Could not run `expo config --type {kind}`: {exc}")
                continue
            if res.returncode == 0:
                try:
                    data = json.loads(res.stdout[res.stdout.find("{"):])
                except Exception:
                    continue
                self.expo = data.get("expo", data)
                self.expo_evaluated = True
                if kind == "introspect":
                    self.expo_introspected = self.expo
                self.notes.append(f"Expo config evaluated with `expo config --type {kind}`.")
                return
        self.notes.append("`expo config` failed; fell back to static parsing of app.config.*")
        self._static_parse_dynamic_config()

    def _static_parse_dynamic_config(self) -> None:
        """Best effort: harvest string literals we care about from app.config.* so obvious issues still surface."""
        cfg = getattr(self, "files_dynamic_config", None)
        if not cfg:
            return
        src = self.text(cfg)
        self.dynamic_config_text = src
        ios = self.expo.setdefault("ios", {}) if isinstance(self.expo, dict) else {}
        info = ios.setdefault("infoPlist", {})
        for m in re.finditer(r"(NS\w+UsageDescription|NFCReaderUsageDescription)\s*:\s*(['\"`])(.*?)\2", src, re.S):
            info.setdefault(m.group(1), m.group(3))
        if re.search(r"usesNonExemptEncryption\s*:\s*false", src):
            ios.setdefault("config", {})["usesNonExemptEncryption"] = False
        if "privacyManifests" in src:
            ios.setdefault("privacyManifests", {"_from_dynamic_config": True,
                                                "NSPrivacyAccessedAPITypes": [
                                                    {"NSPrivacyAccessedAPIType": c} for c in
                                                    re.findall(r"NSPrivacyAccessedAPICategory\w+", src)]})
        android = self.expo.setdefault("android", {})
        perms = re.findall(r"['\"]((?:android\.permission\.)?[A-Z_]{4,})['\"]", src)
        block = re.search(r"blockedPermissions\s*:\s*\[(.*?)\]", src, re.S)
        blocked = set(re.findall(r"['\"]([\w.]+)['\"]", block.group(1))) if block else set()
        if blocked:
            android.setdefault("blockedPermissions", sorted(blocked))
        allowed = re.search(r"\bpermissions\s*:\s*\[(.*?)\]", src, re.S)
        if allowed:
            android.setdefault("permissions", re.findall(r"['\"]([\w.]+)['\"]", allowed.group(1)))
        tsdk = re.search(r"targetSdkVersion\s*:\s*(\d+)", src)
        if tsdk:
            self.expo.setdefault("_static_targetSdk", int(tsdk.group(1)))
        if not self.expo.get("name"):
            nm = re.search(r"\bname\s*:\s*(['\"`])(.*?)\1", src)
            if nm:
                self.expo["name"] = nm.group(2)
        _ = perms

    def expo_plugins(self) -> Dict[str, object]:
        out: Dict[str, object] = {}
        for entry in (self.expo.get("plugins") or []) if isinstance(self.expo, dict) else []:
            if isinstance(entry, str):
                out[entry] = {}
            elif isinstance(entry, list) and entry and isinstance(entry[0], str):
                out[entry[0]] = entry[1] if len(entry) > 1 else {}
        if getattr(self, "dynamic_config_text", None):
            for m in re.finditer(r"['\"]((?:@[\w-]+/)?[\w.-]+)['\"]", self.dynamic_config_text):
                name = m.group(1)
                if name in self.deps or name.startswith("expo-"):
                    out.setdefault(name, {})
        return out

    def _expo_sdk_version(self) -> Optional[Tuple[int, ...]]:
        if not self.is_expo:
            return None
        p = self.root / "node_modules" / "expo" / "package.json"
        if p.is_file():
            v = (load_json(p) or {}).get("version")
            if v:
                return parse_version(v)
        return parse_version(self.deps.get("expo"))

    def _rn_version(self) -> Optional[Tuple[int, ...]]:
        p = self.root / "node_modules" / "react-native" / "package.json"
        if p.is_file():
            v = (load_json(p) or {}).get("version")
            if v:
                return parse_version(v)
        return parse_version(self.deps.get("react-native"))

    # ---------------- effective iOS config ----------------
    def ios_info(self) -> Dict[str, PlistEntry]:
        info: Dict[str, PlistEntry] = {}
        for p, d in self.plists:
            for k, v in d.items():
                info.setdefault(k, PlistEntry(v, rel(self.root, p)))
        if self.is_expo:
            ios = self.expo.get("ios") or {}
            for k, v in (ios.get("infoPlist") or {}).items():
                info.setdefault(k, PlistEntry(v, "app config: ios.infoPlist"))
            if not self.has_ios_native:
                plugins = self.expo_plugins()
                for dep, keys in IOS_PERMISSION_DEPS.items():
                    if dep not in self.deps:
                        continue
                    opts = plugins.get(dep) if isinstance(plugins.get(dep), dict) else {}
                    for key, opt in keys:
                        if key in info:
                            continue
                        if opt and opt in opts:
                            if opts[opt] is False:
                                continue
                            info[key] = PlistEntry(opts[opt], f"app config: plugin {dep}.{opt}")
                        elif opt:
                            info[key] = PlistEntry(EXPO_PLUGIN_DEFAULT, f"Expo default from {dep} (no {opt} set)")
                loc = plugins.get("expo-location")
                if isinstance(loc, dict) and loc.get("isIosBackgroundLocationEnabled"):
                    modes = info.get("UIBackgroundModes")
                    lst = list(modes.value) if modes and isinstance(modes.value, list) else []
                    if "location" not in lst:
                        lst.append("location")
                    info["UIBackgroundModes"] = PlistEntry(lst, "app config: expo-location isIosBackgroundLocationEnabled")
                    if "NSLocationAlwaysAndWhenInUseUsageDescription" not in info:
                        v = loc.get("locationAlwaysAndWhenInUsePermission", EXPO_PLUGIN_DEFAULT)
                        info["NSLocationAlwaysAndWhenInUseUsageDescription"] = PlistEntry(v, "expo-location plugin")
        return info

    def declared_privacy_categories(self) -> Dict[str, str]:
        out: Dict[str, str] = {}
        for p, d in self.privacy_manifests:
            for item in d.get("NSPrivacyAccessedAPITypes") or []:
                if isinstance(item, dict) and item.get("NSPrivacyAccessedAPIType"):
                    out.setdefault(item["NSPrivacyAccessedAPIType"], rel(self.root, p))
        pm = (self.expo.get("ios") or {}).get("privacyManifests") if self.is_expo else None
        if isinstance(pm, dict):
            for item in pm.get("NSPrivacyAccessedAPITypes") or []:
                if isinstance(item, dict) and item.get("NSPrivacyAccessedAPIType"):
                    out.setdefault(item["NSPrivacyAccessedAPIType"], "app config: ios.privacyManifests")
        return out

    def app_privacy_manifest_present(self) -> bool:
        for p, _ in self.privacy_manifests:
            parts = p.relative_to(self.root).parts
            if parts and parts[0] == "ios":
                return True
        if self.is_expo and isinstance((self.expo.get("ios") or {}).get("privacyManifests"), dict):
            return True
        return bool(self.privacy_manifests) and not self.is_rn

    # ---------------- effective Android config ----------------
    def android_permissions(self) -> Dict[str, str]:
        perms: Dict[str, str] = {}
        removed: Set[str] = set()

        def norm(n: str) -> str:
            return n if "." in n else f"android.permission.{n}"

        for p, root in self.manifests:
            for el in root.iter():
                if el.tag in ("uses-permission", "uses-permission-sdk-23"):
                    name = el.get(f"{ANDROID_NS}name")
                    if not name:
                        continue
                    if el.get(f"{TOOLS_NS}node") == "remove":
                        removed.add(name)
                        continue
                    perms.setdefault(name, rel(self.root, p))
        if self.is_expo:
            android = self.expo.get("android") or {}
            for n in android.get("permissions") or []:
                perms.setdefault(norm(n), "app config: android.permissions")
            for n in android.get("blockedPermissions") or []:
                removed.add(norm(n))
            man = android.get("manifest") if isinstance(android.get("manifest"), dict) else None
            if man:  # from --type introspect
                for up in (man.get("manifest") or {}).get("uses-permission") or []:
                    name = (up.get("$") or {}).get("android:name")
                    if name and (up.get("$") or {}).get("tools:node") != "remove":
                        perms.setdefault(name, "expo config --type introspect")
        if not self.has_android_native:
            # library manifests are merged at build time
            if self.has_node_modules:
                for dep in self.deps:
                    mp = self.root / "node_modules" / dep / "android" / "src" / "main" / "AndroidManifest.xml"
                    if mp.is_file():
                        r = self._parse_xml(mp)
                        if r is None:
                            continue
                        for el in r.iter("uses-permission"):
                            name = el.get(f"{ANDROID_NS}name")
                            if name:
                                perms.setdefault(name, f"merged from {dep}")
            else:
                for dep, implied in EXPO_ANDROID_IMPLIED.items():
                    if dep in self.deps:
                        for n in implied:
                            perms.setdefault(n, f"implied by {dep} (estimate — install deps or use --expo-config)")
            plugins = self.expo_plugins()
            loc = plugins.get("expo-location")
            if isinstance(loc, dict) and loc.get("isAndroidBackgroundLocationEnabled"):
                perms.setdefault("android.permission.ACCESS_BACKGROUND_LOCATION", "expo-location isAndroidBackgroundLocationEnabled")
            if isinstance(loc, dict) and loc.get("isAndroidForegroundServiceEnabled"):
                perms.setdefault("android.permission.FOREGROUND_SERVICE", "expo-location isAndroidForegroundServiceEnabled")
                perms.setdefault("android.permission.FOREGROUND_SERVICE_LOCATION", "expo-location isAndroidForegroundServiceEnabled")
        for r_ in removed:
            perms.pop(r_, None)
        return perms

    def target_sdk(self) -> Tuple[Optional[int], str]:
        props: Dict[str, str] = {}
        for p, t in self.gradle_files.items():
            if p.name == "gradle.properties":
                for m in re.finditer(r"^\s*([\w.]+)\s*=\s*(\S+)", t, re.M):
                    props[m.group(1)] = m.group(2)
        if "android.targetSdkVersion" in props and props["android.targetSdkVersion"].isdigit():
            return int(props["android.targetSdkVersion"]), "gradle.properties android.targetSdkVersion"
        found: List[Tuple[int, str]] = []
        uses_flutter = False
        for p, t in self.gradle_files.items():
            if p.suffix not in (".gradle", ".kts"):
                continue
            if "flutter.targetSdkVersion" in t:
                uses_flutter = True
            for m in re.finditer(
                    r"targetSdk(?:Version)?\s*(?:=|\s)\s*(?:Integer\.parseInt\(findProperty\(['\"]android\.targetSdkVersion['\"]\)\s*\?:\s*['\"](\d+)['\"]\)|(\d+))",
                    t):
                v = m.group(1) or m.group(2)
                found.append((int(v), rel(self.root, p)))
        if found:
            v, src = min(found)
            return v, src
        if uses_flutter:
            return None, "flutter.targetSdkVersion (set by the Flutter SDK; check `flutter --version`)"
        if self.is_expo:
            bp = self.expo_plugins().get("expo-build-properties")
            if isinstance(bp, dict) and isinstance(bp.get("android"), dict) and bp["android"].get("targetSdkVersion"):
                return int(bp["android"]["targetSdkVersion"]), "expo-build-properties android.targetSdkVersion"
            if self.expo.get("_static_targetSdk"):
                return int(self.expo["_static_targetSdk"]), "app.config targetSdkVersion"
            if self.expo_sdk:
                major = self.expo_sdk[0]
                if major >= 54:
                    return 36, f"Expo SDK {major} default"
                return 35, f"Expo SDK {major} default (35 or lower)"
        return None, "not found"


# --------------------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------------------

class Scanner:
    def __init__(self, project: Project, rules: dict, platforms: Set[str]):
        self.p = project
        self.rules = {r["id"]: r for r in rules["rules"]}
        self.th = rules.get("thresholds", {})
        self.platforms = platforms
        self.findings: List[Finding] = []
        self.features: Set[str] = set()
        self.declarations: List[Tuple[str, str]] = []

    def add(self, rule_id: str, evidence: Iterable[str] = (), note: str = "", severity: Optional[str] = None) -> None:
        rule = self.rules.get(rule_id)
        if not rule:
            raise KeyError(rule_id)
        if not set(rule["platforms"]) & self.platforms:
            return
        self.findings.append(Finding(rule_id, list(evidence)[:MAX_EVIDENCE], note, severity))

    def deps_hit(self, names: Set[str]) -> List[str]:
        return sorted(self.p.all_deps & names)

    def run(self) -> None:
        if "ios" in self.platforms:
            self.check_ios_permissions()
            self.check_ios_privacy_manifest()
            self.check_ios_tracking()
            self.check_ios_misc()
            self.check_ios_toolchain()
            self.check_sign_in_with_apple()
        if "android" in self.platforms:
            self.check_android_sdk()
            self.check_android_manifest()
            self.check_android_permissions()
            self.check_android_build()
        self.check_expo()
        self.check_payments()
        self.check_account()
        self.check_ai()
        self.check_secrets()
        self.check_content()
        self.check_ugc()
        self.check_white_label()
        self.check_accessibility()
        self.collect_declarations()

    # ---------------- iOS ----------------
    def check_ios_permissions(self) -> None:
        info = self.p.ios_info()
        needed: Dict[str, List[str]] = {}
        for dep, keys in IOS_PERMISSION_DEPS.items():
            if dep in self.p.all_deps:
                for key, _ in keys:
                    if key == "NSMicrophoneUsageDescription" and dep in ("expo-camera", "expo-image-picker"):
                        continue  # optional; only when recording — checked by generic-string pass if present
                    needed.setdefault(key, []).append(dep)
        native_signals = {
            "NSCameraUsageDescription": re.compile(r"\bAVCaptureDevice\b|UIImagePickerController\.SourceType\.camera"),
            "NSLocationWhenInUseUsageDescription": re.compile(r"requestWhenInUseAuthorization"),
            "NSLocationAlwaysAndWhenInUseUsageDescription": re.compile(r"requestAlwaysAuthorization"),
            "NSContactsUsageDescription": re.compile(r"\bCNContactStore\b"),
            "NSUserTrackingUsageDescription": re.compile(r"requestTrackingAuthorization"),
            "NSFaceIDUsageDescription": re.compile(r"\bLAContext\b"),
            "NSHealthShareUsageDescription": re.compile(r"\bHKHealthStore\b"),
            "NSBluetoothAlwaysUsageDescription": re.compile(r"\bCBCentralManager\b"),
            "NSMotionUsageDescription": re.compile(r"\bCMMotionActivityManager\b|\bCMPedometer\b"),
        }
        native_files = self.p.files_with_ext(NATIVE_IOS_EXT)
        for key, pat in native_signals.items():
            hits = self.p.grep(pat, NATIVE_IOS_EXT, limit=1, files=native_files)
            if hits:
                needed.setdefault(key, []).append(hits[0])
        for key, why in needed.items():
            if key not in info:
                self.add("IOS-PERM-001", [f"{key} missing — needed by {', '.join(why[:3])}"])
        # wording quality
        for key, entry in info.items():
            if not (key.endswith("UsageDescription") or key == "NFCReaderUsageDescription"):
                continue
            val = entry.value if isinstance(entry.value, str) else ""
            if entry.value == EXPO_PLUGIN_DEFAULT:
                self.add("IOS-PERM-002", [f"{key} ← {entry.source}"],
                         note="Expo writes a generic 'Allow $(PRODUCT_NAME) to …' text when the plugin option is not set.")
            elif not val.strip() or RE_GENERIC_PURPOSE.search(val) or len(val.strip()) < 25:
                self.add("IOS-PERM-002", [f"{key} = \"{val[:90]}\" ({entry.source})"])
        # background modes
        modes_entry = info.get("UIBackgroundModes")
        modes = modes_entry.value if modes_entry and isinstance(modes_entry.value, list) else []
        if "audio" in modes and not self.deps_hit(AUDIO_SDKS):
            self.add("IOS-PERM-003", [f"UIBackgroundModes contains 'audio' ({modes_entry.source}) but no audio playback library found"])
        if "voip" in modes and not self.deps_hit(VOIP_SDKS):
            self.add("IOS-PERM-003", [f"UIBackgroundModes contains 'voip' ({modes_entry.source}) but no calling/VoIP library found"])
        if "bluetooth-central" in modes and not self.deps_hit(BLE_SDKS):
            self.add("IOS-PERM-003", [f"UIBackgroundModes contains 'bluetooth-central' ({modes_entry.source}) but no BLE library found"])
        if "location" in modes:
            self.features.add("background-location")
            ev = [f"UIBackgroundModes contains 'location' ({modes_entry.source})"]
            if "NSLocationAlwaysAndWhenInUseUsageDescription" not in info:
                self.add("IOS-PERM-001", ["NSLocationAlwaysAndWhenInUseUsageDescription missing — background location mode is on"])
            self.add("AND-PERM-005", ev, note="iOS: reviewers must be able to see the background-location feature.")
        if "NSLocationAlwaysAndWhenInUseUsageDescription" in info:
            self.features.add("background-location")
        for key in info:
            if key.startswith("NSLocation"):
                self.features.add("location")
            if key.startswith("NSHealth"):
                self.features.add("health")

    def check_ios_privacy_manifest(self) -> None:
        declared = self.p.declared_privacy_categories()
        native_files = [f for f in self.p.files_with_ext(NATIVE_IOS_EXT)
                        if f.relative_to(self.p.root).parts[:1] == ("ios",) or not self.p.is_rn]
        missing: Dict[str, List[str]] = {}
        for cat, pat in REQUIRED_REASON_APIS.items():
            if cat in declared:
                continue
            hits = self.p.grep(pat, NATIVE_IOS_EXT, limit=2, files=native_files)
            if hits:
                missing.setdefault(cat, []).extend(hits)
        if self.p.deep and self.p.has_node_modules:
            for dep in sorted(self.p.deps):
                ios_dir = self.p.root / "node_modules" / dep / "ios"
                if not ios_dir.is_dir():
                    continue
                files = [Path(dp) / f for dp, _, fs in os.walk(ios_dir) for f in fs if Path(f).suffix in NATIVE_IOS_EXT]
                has_own = any(Path(dp, f).name == "PrivacyInfo.xcprivacy" for dp, _, fs in os.walk(self.p.root / "node_modules" / dep) for f in fs)
                if has_own:
                    continue
                for cat, pat in REQUIRED_REASON_APIS.items():
                    if cat in declared:
                        continue
                    for f in files[:400]:
                        try:
                            t = f.read_text(encoding="utf-8", errors="replace") if f.stat().st_size < MAX_FILE_BYTES else ""
                        except Exception:
                            t = ""
                        if pat.search(t):
                            missing.setdefault(cat, []).append(f"node_modules/{dep} (no own PrivacyInfo.xcprivacy): {f.name}")
                            break
        if missing:
            self.add("IOS-PRIV-001", [f"{cat.replace('NSPrivacyAccessedAPICategory', '')} not declared — {ev[0]}"
                                      for cat, ev in missing.items()])
        rn_core_manifest = False
        podspec = self.p.root / "node_modules" / "react-native" / "React-Core.podspec"
        if podspec.is_file() and "PrivacyInfo" in podspec.read_text(encoding="utf-8", errors="replace"):
            rn_core_manifest = True
        if self.p.is_rn and not self.p.app_privacy_manifest_present() and rn_core_manifest:
            self.p.notes.append("React Native core (React-Core.podspec) ships its own privacy manifest; an app-level one is only "
                                "needed for your own native code or SDKs without one (use --deep to check dependencies).")
        elif self.p.is_rn and not self.p.app_privacy_manifest_present():
            if self.p.has_ios_native:
                self.add("IOS-PRIV-002", ["no PrivacyInfo.xcprivacy under ios/ and no expo.ios.privacyManifests"])
            else:
                self.add("IOS-PRIV-002", ["expo.ios.privacyManifests not set"], severity="medium",
                         note="Managed Expo: after `npx expo prebuild`, confirm ios/<App>/PrivacyInfo.xcprivacy covers "
                              "UserDefaults, FileTimestamp, SystemBootTime and DiskSpace, or declare them in app config.")
        for p, d in self.p.privacy_manifests:
            if d.get("NSPrivacyTracking") is True and not d.get("NSPrivacyTrackingDomains"):
                self.add("IOS-PRIV-004", [rel(self.p.root, p)])

    def check_ios_tracking(self) -> None:
        trackers = self.deps_hit(TRACKING_SDKS)
        if not trackers:
            return
        self.features.add("tracking")
        info = self.p.ios_info()
        has_att = bool(self.deps_hit(ATT_SDKS)) or self.p.any_match(re.compile(r"requestTrackingAuthorization|requestTrackingPermissions"), CODE_EXT)
        if "NSUserTrackingUsageDescription" not in info or not has_att:
            ev = [f"tracking/ads SDKs: {', '.join(trackers)}"]
            if "NSUserTrackingUsageDescription" not in info:
                ev.append("NSUserTrackingUsageDescription missing")
            if not has_att:
                ev.append("no ATT request found (expo-tracking-transparency / requestTrackingAuthorization)")
            self.add("IOS-PRIV-003", ev)

    def check_ios_misc(self) -> None:
        info = self.p.ios_info()
        ats = info.get("NSAppTransportSecurity")
        if ats and isinstance(ats.value, dict) and ats.value.get("NSAllowsArbitraryLoads") is True:
            raw = load_json(self.p.root / "app.json") or {}
            user_set = "NSAppTransportSecurity" in (((raw.get("expo", raw) or {}).get("ios") or {}).get("infoPlist") or {}) \
                or "NSAppTransportSecurity" in (getattr(self.p, "dynamic_config_text", "") or "")
            if self.p.expo_evaluated and not user_set:
                self.add("IOS-ATS-001", [f"NSAllowsArbitraryLoads = true ({ats.source})"], severity="low",
                         note="Comes from the Expo prebuild template, not your config. To tighten, set "
                              "ios.infoPlist.NSAppTransportSecurity = { NSAllowsArbitraryLoads: false } and keep only dev exceptions.")
            else:
                self.add("IOS-ATS-001", [f"NSAllowsArbitraryLoads = true ({ats.source})"])
        has_enc = "ITSAppUsesNonExemptEncryption" in info or (
            self.p.is_expo and "usesNonExemptEncryption" in ((self.p.expo.get("ios") or {}).get("config") or {}))
        if not has_enc and (self.p.plists or self.p.is_expo):
            self.add("IOS-ENC-001", ["ITSAppUsesNonExemptEncryption not set"])
        # HealthKit
        ent_health = [rel(self.p.root, p) for p, d in self.p.entitlements if d.get("com.apple.developer.healthkit")]
        health_deps = self.deps_hit(HEALTH_IOS_SDKS)
        plugin_health = [n for n in self.p.expo_plugins() if "health" in n.lower() and "connect" not in n.lower()]
        if ent_health or health_deps or plugin_health:
            self.features.add("health")
            missing = [k for k in ("NSHealthShareUsageDescription",) if k not in info]
            if missing:
                self.add("IOS-HEALTH-001", [f"{k} missing" for k in missing] + ent_health + health_deps)
            if "NSHealthUpdateUsageDescription" not in info:
                self.add("IOS-HEALTH-001", ["NSHealthUpdateUsageDescription missing (required if the app writes workouts/samples)"],
                         severity="medium")

    def check_ios_toolchain(self) -> None:
        min_x = int(self.th.get("apple_min_xcode_major", 26))
        eas = load_json(self.p.root / "eas.json")
        if isinstance(eas, dict):
            for prof, cfg in (eas.get("build") or {}).items():
                image = ((cfg or {}).get("ios") or {}).get("image") if isinstance(cfg, dict) else None
                if isinstance(image, str):
                    m = re.search(r"xcode-(\d+)", image)
                    if m and int(m.group(1)) < min_x:
                        self.add("IOS-SDK-001", [f"eas.json build.{prof}.ios.image = {image}"])
        ci_files = [f for f in self.p.files if (".github" in f.parts and f.suffix in (".yml", ".yaml"))
                    or f.name in ("bitrise.yml", "codemagic.yaml", "Fastfile", ".gitlab-ci.yml", "azure-pipelines.yml")]
        pat = re.compile(r"(xcode[-_]version\s*:\s*['\"]?|xcode\s*:\s*['\"]?|xcodes select\s+['\"]?|Xcode_|Xcode-)(\d{2})(?:\.\d+)?")
        for f in ci_files:
            for i, line in enumerate(self.p.text(f).splitlines(), 1):
                m = pat.search(line)
                if m and int(m.group(2)) < min_x:
                    self.add("IOS-SDK-001", [f"{rel(self.p.root, f)}:{i}: {line.strip()[:120]}"])

    def check_sign_in_with_apple(self) -> None:
        social = self.deps_hit(SOCIAL_LOGIN_SDKS)
        social_code = self.p.grep(re.compile(r"GoogleAuthProvider|FacebookAuthProvider|Google\.useAuthRequest|Facebook\.useAuthRequest|"
                                             r"provider:\s*['\"](google|facebook)['\"]"), JS_EXT | {".dart", ".swift"}, limit=2)
        if not social and not social_code:
            return
        apple = self.deps_hit(APPLE_LOGIN_SDKS) or self.p.any_match(
            re.compile(r"ASAuthorizationAppleIDProvider|AppleAuthentication\.|provider:\s*['\"]apple['\"]|apple\.com['\"]\)|appleAuth\b"),
            CODE_EXT)
        if not apple:
            self.add("IOS-AUTH-001", [f"social login: {', '.join(social) or 'code'}"] + social_code)

    # ---------------- Android ----------------
    def check_android_sdk(self) -> None:
        minimum = int(self.th.get("android_min_target_sdk", 36))
        v, src = self.p.target_sdk()
        if v is not None and v < minimum:
            self.add("AND-SDK-001", [f"targetSdk {v} ({src}) < {minimum}"])
        elif v is None and (self.p.has_android_native or self.p.is_flutter):
            self.notes_append(f"targetSdk could not be resolved ({src}).")
        rn = self.p.rn_version
        need = parse_version(self.th.get("react_native_min_16kb", "0.77"))
        if self.p.is_rn and rn and need and rn[:2] < need[:2]:
            self.add("AND-SDK-002", [f"react-native {'.'.join(map(str, rn))} < {'.'.join(map(str, need))}"])

    def notes_append(self, s: str) -> None:
        self.p.notes.append(s)

    def check_android_manifest(self) -> None:
        for p, root in self.p.manifests:
            app = root.find("application")
            r = rel(self.p.root, p)
            if app is not None:
                if app.get(f"{ANDROID_NS}debuggable") == "true":
                    self.add("AND-MAN-001", [r])
                if app.get(f"{ANDROID_NS}usesCleartextTraffic") == "true":
                    self.add("AND-MAN-002", [f"{r}: usesCleartextTraffic=\"true\""])
                if app.get(f"{ANDROID_NS}allowBackup") == "true" and not (
                        app.get(f"{ANDROID_NS}fullBackupContent") or app.get(f"{ANDROID_NS}dataExtractionRules")):
                    self.add("AND-MAN-004", [r])
                for tag in ("activity", "activity-alias", "service", "receiver"):
                    for comp in app.findall(tag):
                        if comp.find("intent-filter") is not None and comp.get(f"{ANDROID_NS}exported") is None:
                            self.add("AND-MAN-003", [f"{r}: <{tag} {comp.get(f'{ANDROID_NS}name')}>"])
        if self.p.is_expo and not self.p.has_android_native:
            if (self.p.expo.get("android") or {}).get("usesCleartextTraffic") is True:
                self.add("AND-MAN-002", ["app config: android.usesCleartextTraffic = true"])

    def check_android_permissions(self) -> None:
        perms = self.p.android_permissions()
        short = {n.rsplit(".", 1)[-1]: (n, src) for n, src in perms.items()}

        sms = sorted(set(short) & SMS_CALL_PERMS)
        if sms:
            self.add("AND-PERM-001", [f"{n} ({short[n][1]})" for n in sms])
        for n, (sev, alt) in RESTRICTED_PERMS.items():
            if n in short:
                self.add("AND-PERM-002", [f"{n} ({short[n][1]}) — {alt}"], severity=sev)
        media = [n for n in ("READ_MEDIA_IMAGES", "READ_MEDIA_VIDEO") if n in short]
        if media:
            self.add("AND-PERM-003", [f"{n} ({short[n][1]})" for n in media])
        if "READ_CONTACTS" in short:
            self.add("AND-PERM-004", [f"READ_CONTACTS ({short['READ_CONTACTS'][1]})"])
        if "ACCESS_BACKGROUND_LOCATION" in short:
            self.features.add("background-location")
            self.add("AND-PERM-005", [f"ACCESS_BACKGROUND_LOCATION ({short['ACCESS_BACKGROUND_LOCATION'][1]})"])
        if any(n in short for n in ("ACCESS_FINE_LOCATION", "ACCESS_COARSE_LOCATION")):
            self.features.add("location")
        if "AD_ID" in short:
            self.add("AND-PERM-006", [f"com.google.android.gms.permission.AD_ID ({short['AD_ID'][1]})"])
        # legacy storage without maxSdkVersion (only visible in native manifests)
        for p, root in self.p.manifests:
            for el in root.iter("uses-permission"):
                name = el.get(f"{ANDROID_NS}name") or ""
                if name.endswith(("READ_EXTERNAL_STORAGE", "WRITE_EXTERNAL_STORAGE")) and not el.get(f"{ANDROID_NS}maxSdkVersion") \
                        and el.get(f"{TOOLS_NS}node") != "remove":
                    self.add("AND-PERM-007", [f"{rel(self.p.root, p)}: {name}"])
        # foreground services
        if "FOREGROUND_SERVICE" in short:
            typed = [n for n in short if n.startswith("FOREGROUND_SERVICE_")]
            if not typed:
                self.add("AND-FGS-001", [f"FOREGROUND_SERVICE ({short['FOREGROUND_SERVICE'][1]}) without FOREGROUND_SERVICE_<TYPE>"])
            else:
                self.add("AND-FGS-001", [f"types: {', '.join(typed)}"], severity="medium",
                         note="Typed permission found; the Play Console foreground-service declaration (with video) is still required.")
            self.features.add("foreground-service")
        # Health Connect
        hc = sorted(n for n in perms if n.startswith("android.permission.health."))
        if hc:
            self.features.add("health")
            has_rationale = False
            has_alias = False
            for _, root in self.p.manifests:
                for el in root.iter():
                    if el.tag == "action":
                        a = el.get(f"{ANDROID_NS}name") or ""
                        if a == "androidx.health.ACTION_SHOW_PERMISSIONS_RATIONALE":
                            has_rationale = True
                        if a == "android.intent.action.VIEW_PERMISSION_USAGE":
                            has_alias = True
            plugin_ok = bool(set(self.p.expo_plugins()) & HEALTH_ANDROID_PLUGINS)
            if not (has_rationale and has_alias) and not plugin_ok:
                ev = [f"{len(hc)} Health Connect permissions, e.g. {hc[0]}"]
                if not has_rationale:
                    ev.append("no activity handling androidx.health.ACTION_SHOW_PERMISSIONS_RATIONALE")
                if not has_alias:
                    ev.append("no activity-alias for android.intent.action.VIEW_PERMISSION_USAGE (Android 14+)")
                self.add("AND-HC-001", ev)
            elif plugin_ok and not self.p.has_android_native:
                self.add("AND-HC-001", [f"{len(hc)} Health Connect permissions; config plugin present"], severity="info",
                         note="Plugin should add the rationale activity — verify after prebuild and fill the Health apps declaration.")

    def check_android_build(self) -> None:
        # Play Billing
        min_major = int(self.th.get("play_billing_min_major", 8))
        texts = dict(self.p.gradle_files)
        if self.p.has_node_modules:
            for dep in ("react-native-iap", "expo-iap", "react-native-purchases", "react-native-adapty"):
                for name in ("build.gradle", "build.gradle.kts", "gradle.properties"):
                    f = self.p.root / "node_modules" / dep / "android" / name
                    if f.is_file():
                        texts[f] = f.read_text(encoding="utf-8", errors="replace")
        for f, t in texts.items():
            for m in re.finditer(r"com\.android\.billingclient:billing(?:-ktx)?:(\d+)|playBillingSdkVersion['\"]?\s*[=:]\s*['\"]?(\d+)", t):
                major = int(m.group(1) or m.group(2))
                if major < min_major:
                    self.add("AND-BILL-001", [f"{rel(self.p.root, f)}: billing {major}.x < {min_major}"])
        # debug signing
        for f, t in self.p.gradle_files.items():
            if f.name not in ("build.gradle", "build.gradle.kts"):
                continue
            bt = re.search(r"buildTypes\s*\{(.*)", t, re.S)
            if not bt:
                continue
            rel_block = re.search(r"release\s*\{([^{}]*)\}", bt.group(1))
            if rel_block and re.search(r"signingConfig\s*=?\s*signingConfigs\.(debug|getByName\(['\"]debug['\"]\))", rel_block.group(1)):
                eas = (self.p.root / "eas.json").is_file() or self.p.is_expo
                self.add("AND-SIGN-001", [f"{rel(self.p.root, f)}: release uses signingConfigs.debug"],
                         severity="low" if eas else None,
                         note="Expo/EAS project — EAS Build injects the upload key, so this only matters for local "
                              "release builds (./gradlew bundleRelease)." if eas else "")
        # SafetyNet
        sn = self.p.grep(re.compile(r"safetynet|SafetyNet\.getClient"), CODE_EXT | {".gradle", ".kts"}, limit=3)
        sn_deps = [d for d in self.p.all_deps if "safetynet" in d.lower()]
        if sn or sn_deps:
            self.add("AND-INT-001", sn_deps + sn)

    # ---------------- cross-platform ----------------
    def check_expo(self) -> None:
        if not self.p.is_expo or not self.p.expo_sdk:
            return
        need = int(self.th.get("expo_min_sdk", 54))
        if self.p.expo_sdk[0] < need:
            self.add("X-EXPO-001", [f"expo {'.'.join(map(str, self.p.expo_sdk))} < {need}"])

    def check_payments(self) -> None:
        pay = self.deps_hit(PAYMENT_SDKS)
        pay_links = self.p.grep(RE_PAY_LINKS, CODE_EXT, limit=3)
        iap = self.deps_hit(IAP_SDKS) or self.p.grep(RE_IAP_NATIVE, NATIVE_IOS_EXT | {".kt", ".java"}, limit=1)
        if iap:
            self.features.add("iap")
        if (pay or pay_links) and not iap:
            self.features.add("external-payments")
            self.add("IOS-IAP-001", [f"payment SDKs: {', '.join(pay)}" if pay else "checkout links"] + pay_links)
        if iap:
            if not self.p.any_match(RE_RESTORE, CODE_EXT):
                self.add("IOS-IAP-002", [f"IAP: {', '.join(iap) if isinstance(iap, list) else iap}", "no restorePurchases/getAvailablePurchases call or 'Restore purchases' text found"])
            if not self.p.any_match(RE_TERMS, TEXT_EXT):
                self.add("IOS-IAP-003", ["no Terms of Use / EULA reference found in app sources"])

    def check_account(self) -> None:
        ui = CODE_EXT | {".json", ".strings", ".arb"}
        signup = self.p.grep(RE_SIGNUP, ui, limit=3)
        login = self.p.grep(RE_LOGIN, CODE_EXT, limit=2)
        if login or signup:
            self.features.add("login")
            self.add("X-REVIEW-001", (login or signup)[:2])
        if signup:
            self.features.add("signup")
            if not self.p.any_match(RE_DELETE, ui):
                self.add("X-ACCT-001", signup + ["no 'delete account' flow or API call found"])
        if not self.p.any_match(RE_PRIVACY, TEXT_EXT):
            self.add("X-PRIV-001", ["no privacy-policy link/text found in app sources"])

    def check_ai(self) -> None:
        ai_deps = self.deps_hit(AI_SDKS)
        ai_calls = self.p.grep(AI_ENDPOINTS, CODE_EXT | {".json"}, limit=3)
        if not ai_deps and not ai_calls:
            return
        self.features.add("ai")
        ev = ([f"AI SDKs: {', '.join(ai_deps)}"] if ai_deps else []) + ai_calls
        if self.p.any_match(RE_AI_CONSENT, TEXT_EXT):
            self.add("X-AI-001", ev, severity="medium",
                     note="Consent-related text found — verify it appears before the first request and names the provider.")
        else:
            self.add("X-AI-001", ev + ["no AI consent/disclosure text found"])

    def check_secrets(self) -> None:
        hits: List[str] = []
        scan = [f for f in self.p.files if f.suffix in TEXT_EXT | {".plist", ".properties", ".env"} or f.name.startswith(".env")]
        for f in scan:
            if f.name.endswith((".example", ".sample", ".template")) or f.name == "package-lock.json" or f.name == "yarn.lock":
                continue
            t = self.p.text(f)
            if not t:
                continue
            for label, pat in SECRET_PATTERNS:
                m = pat.search(t)
                if m:
                    line = t.count("\n", 0, m.start()) + 1
                    hits.append(f"{rel(self.p.root, f)}:{line}: {label} ({m.group(0)[:8]}…)")
            for m in JWT_RE.finditer(t):
                try:
                    payload = m.group(1) + "=" * (-len(m.group(1)) % 4)
                    body = base64.urlsafe_b64decode(payload).decode("utf-8", "replace")
                except Exception:
                    continue
                if '"service_role"' in body:
                    line = t.count("\n", 0, m.start()) + 1
                    hits.append(f"{rel(self.p.root, f)}:{line}: Supabase service_role JWT (full database access)")
        env_files = [f for f in self.p.root.glob(".env*") if f.is_file() and not f.name.endswith((".example", ".sample"))]
        eas = load_json(self.p.root / "eas.json") or {}
        for f in env_files:
            for i, line in enumerate(self.p.text(f).splitlines(), 1):
                m = re.match(r"\s*([A-Za-z_][\w]*)\s*=", line)
                if m and PUBLIC_SECRET_NAME.match(m.group(1)):
                    hits.append(f"{f.name}:{i}: {m.group(1)} is inlined into the JS bundle")
        for prof, cfg in (eas.get("build") or {}).items():
            for k in ((cfg or {}).get("env") or {}) if isinstance(cfg, dict) else {}:
                if PUBLIC_SECRET_NAME.match(k):
                    hits.append(f"eas.json build.{prof}.env.{k} is inlined into the JS bundle")
        if hits:
            self.add("X-SEC-001", hits)
        http = self.p.grep(RE_HTTP, CODE_EXT, limit=5)
        if http:
            self.add("X-SEC-002", http)

    def check_content(self) -> None:
        ui_ext = CODE_EXT | {".json", ".strings", ".arb", ".xml"}
        ph = [h for h in self.p.grep(RE_PLACEHOLDER, ui_ext, limit=10) if "node_modules" not in h][:MAX_EVIDENCE]
        if ph:
            self.add("X-META-001", ph)
        if "ios" in self.platforms and (self.p.is_rn or self.p.is_flutter):
            shared = [f for f in self.p.files_with_ext(JS_EXT | {".dart", ".json"})
                      if not re.search(r"\.android\.(js|jsx|ts|tsx)$", f.name)
                      and not f.name.endswith(("package.json", "app.json", "eas.json", "tsconfig.json"))
                      and "android" not in f.relative_to(self.p.root).parts]
            hits = self.p.grep(RE_OTHER_PLATFORM, set(), limit=5, files=shared)
            hits = [h for h in hits if not re.search(r"Platform\.OS|Platform\.select|import |require\(", h)]
            if hits:
                self.add("X-META-002", hits)
        name = (self.p.expo.get("name") if self.p.is_expo else None) or ""
        names = [name] if name else []
        for _, d in self.p.plists:
            dn = d.get("CFBundleDisplayName") or ""
            if isinstance(dn, str) and dn and not dn.startswith("$("):
                names.append(dn)
        bad = [n for n in names if re.search(r"(?i)\b(test|beta|demo|debug|staging|dev)\b", n)]
        if bad:
            self.add("X-META-003", [f"app name: {n}" for n in bad])

    def check_ugc(self) -> None:
        sdk = self.deps_hit(UGC_SDKS)
        code = self.p.grep(RE_UGC_CODE, CODE_EXT, limit=2)
        if not sdk and not code:
            return
        self.features.add("ugc")
        if not self.p.any_match(RE_REPORT, CODE_EXT | {".json", ".strings", ".arb"}):
            self.add("X-UGC-001", ([f"UGC SDKs: {', '.join(sdk)}"] if sdk else []) + code + ["no report/block action found"])

    def check_white_label(self) -> None:
        ev: List[str] = []
        txt = getattr(self.p, "dynamic_config_text", "") or ""
        if not txt and self.p.expo_dynamic:
            cfg = getattr(self.p, "files_dynamic_config", None)
            txt = self.p.text(cfg) if cfg else ""
        m = RE_WL_ENV.search(txt)
        if m:
            ev.append(f"app.config uses {m.group(0)}")
        brand_dirs = [d for d in ("brands", "clients", "tenants", "white-label", "whitelabel", "flavors") if (self.p.root / d).is_dir()]
        ev += [f"{d}/ directory" for d in brand_dirs]
        for f, t in self.p.gradle_files.items():
            if re.search(r"productFlavors\s*\{", t):
                n = len(re.findall(r"^\s+\w+\s*\{\s*$", t.split("productFlavors", 1)[1].split("\n}", 1)[0], re.M))
                if n >= 3:
                    ev.append(f"{rel(self.p.root, f)}: {n} productFlavors")
        if ev:
            self.features.add("white-label")
            self.add("X-WL-001", ev)

    def check_accessibility(self) -> None:
        js = self.p.files_with_ext({".js", ".jsx", ".tsx"})
        nofs = self.p.grep(re.compile(r"allowFontScaling\s*=\s*\{\s*false\s*\}"), set(), limit=4, files=js)
        if nofs:
            self.add("X-A11Y-001", nofs)
        total = unlabeled = 0
        examples: List[str] = []
        opener = re.compile(r"<(Pressable|TouchableOpacity|TouchableHighlight|TouchableWithoutFeedback|IconButton)\b")
        for f in js:
            t = self.p.text(f)
            for m in opener.finditer(t):
                attrs = _jsx_attrs(t, m.end())
                total += 1
                if not re.search(r"accessibilityLabel|aria-label|accessible=\{false\}", attrs):
                    unlabeled += 1
                    if len(examples) < 3:
                        examples.append(f"{rel(self.p.root, f)}:{t.count(chr(10), 0, m.start()) + 1}: <{m.group(1)}>")
        if total >= 5 and unlabeled / total > 0.5:
            self.add("X-A11Y-002", [f"{unlabeled} of {total} touchables have no accessibilityLabel"] + examples)

    def collect_declarations(self) -> None:
        for dep in sorted(self.p.all_deps):
            if dep in SDK_DECLARATIONS:
                self.declarations.append((dep, SDK_DECLARATIONS[dep]))
        for dep in self.deps_hit(AI_SDKS):
            self.declarations.append((dep, "User content / any personal data sent in prompts — shared with the AI provider"))


def _jsx_attrs(text: str, start: int, max_len: int = 1500) -> str:
    """Return the attribute text of a JSX opening tag starting at `start`, honouring {...} nesting."""
    depth = 0
    i = start
    end = min(len(text), start + max_len)
    quote = None
    while i < end:
        c = text[i]
        if quote:
            if c == quote and text[i - 1] != "\\":
                quote = None
        elif c in "\"'`":
            quote = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        elif c == ">" and depth <= 0:
            return text[start:i]
        i += 1
    return text[start:end]


# --------------------------------------------------------------------------------------
# Manual checklist (things a static scan cannot see)
# --------------------------------------------------------------------------------------

MANUAL_ALWAYS = [
    "Demo account works, never expires, has realistic data, and is entered in App Review Information / Play App access.",
    "Backend, CMS and third-party services are up and production-configured during review (no staging URLs).",
    "App Privacy (Apple) and Data safety (Play) answers match what the app and every SDK actually collect — see 'Declaration hints'.",
    "Privacy policy URL in the listing is public, loads, and matches the in-app link.",
    "Screenshots show the real current UI (no other-platform devices, no fake features); name, subtitle and keywords have no competitor names.",
    "Age rating questionnaires answered (Apple: new 13+/16+/18+ questions and descriptors; Play: IARC).",
    "Support URL / contact email work; EU trader status provided if distributed in the EU (DSA).",
    "Version and build number / versionCode incremented; release notes written.",
]
MANUAL_BY_FEATURE = {
    "login": ["Login-gated content is reachable with the demo account; if login uses SMS/OTP, give reviewers a bypass number or code."],
    "signup": ["Account deletion deletes the data (not just deactivates), works with the demo account, and Play has the web deletion URL."],
    "iap": ["IAP products/subscriptions are 'Ready to Submit' and attached to this version; paywall shows price, period, trial terms, Restore, Terms and Privacy links.",
            "Sandbox / license-tester purchase tested end to end, including restore on a fresh install."],
    "external-payments": ["Confirm every item sold outside IAP is a physical good or real-world service (e.g. in-person classes); explain it in the review notes."],
    "health": ["Health data not used for ads/marketing or stored in iCloud; medical disclaimers shown; Play Health apps declaration filled per data type."],
    "ai": ["AI consent screen appears before the first request and names the provider; AI output can be reported; privacy policy lists AI providers.",
           "If your backend calls an AI provider on the user's behalf, the same disclosure applies even though the app has no AI SDK."],
    "ugc": ["Report and block work and are visible; moderation process and response time documented; EULA accepted at sign-up."],
    "background-location": ["Prominent disclosure screen before the system prompt; Play location declaration with demo video; iOS review notes explain the background use."],
    "foreground-service": ["Play Console foreground-service declaration filled for each type, with a video of the user-visible task."],
    "tracking": ["ATT prompt appears before any tracking SDK starts; App Privacy marks the data as 'used to track you'."],
    "white-label": ["Each brand is submitted from the client's own developer account (Apple 4.2.6) with its own name, icon, screenshots and description.",
                    "Review notes explain whose business the app serves and how to see brand-specific content with the demo account."],
    "location": ["Location purpose strings explain the feature; app works (degraded) if location is denied."],
}


# --------------------------------------------------------------------------------------
# Reporting
# --------------------------------------------------------------------------------------

def load_ignores(root: Path, cli: List[str]) -> Set[str]:
    out = set(cli)
    f = root / ".preflightignore"
    if f.is_file():
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            if line:
                out.add(line.split()[0])
    return out


def build_report(project: Project, scanner: Scanner, rules: dict, ignores: Set[str], min_sev: str) -> dict:
    rules_by_id = {r["id"]: r for r in rules["rules"]}
    items = []
    merged: Dict[Tuple[str, str], dict] = {}
    for f in scanner.findings:
        if f.rule_id in ignores:
            continue
        r = rules_by_id[f.rule_id]
        sev = f.severity or r["severity"]
        if SEV_ORDER[sev] > SEV_ORDER[min_sev]:
            continue
        key = (f.rule_id, sev)
        if key in merged:
            merged[key]["evidence"] += [e for e in f.evidence if e not in merged[key]["evidence"]]
            if f.note and f.note not in merged[key]["notes"]:
                merged[key]["notes"].append(f.note)
            continue
        merged[key] = {
            "id": f.rule_id, "severity": sev, "title": r["title"], "platforms": r["platforms"],
            "category": r["category"], "refs": r["refs"], "why": r["why"], "fix": r["fix"],
            "evidence": list(f.evidence), "notes": [f.note] if f.note else [],
        }
    items = sorted(merged.values(), key=lambda x: (SEV_ORDER[x["severity"]], x["id"]))
    for it in items:
        it["evidence"] = it["evidence"][:MAX_EVIDENCE * 2]
    counts = {s: sum(1 for i in items if i["severity"] == s) for s in SEV_ORDER}
    verdict = "BLOCKED" if counts["critical"] else ("REVIEW" if counts["high"] else "CLEAR")
    manual = list(MANUAL_ALWAYS)
    for feat in sorted(scanner.features):
        manual += MANUAL_BY_FEATURE.get(feat, [])
    stack = "Expo" if project.is_expo else ("React Native" if project.is_rn else ("Flutter" if project.is_flutter else "Native"))
    if project.is_expo and not (project.has_ios_native or project.has_android_native):
        stack += " (managed — no ios/ or android/ folders; native results are estimates)"
    elif project.is_expo:
        stack += " (prebuilt — ios/ and/or android/ present)"
    return {
        "tool": "app-store-preflight", "version": __version__, "rules_as_of": rules.get("as_of"),
        "project": str(project.root), "stack": stack,
        "expo_sdk": ".".join(map(str, project.expo_sdk)) if project.expo_sdk else None,
        "react_native": ".".join(map(str, project.rn_version)) if project.rn_version else None,
        "platforms": sorted(scanner.platforms), "verdict": verdict, "counts": counts,
        "findings": items, "features": sorted(scanner.features),
        "declaration_hints": [{"sdk": a, "declare": b} for a, b in scanner.declarations],
        "manual_checks": manual, "notes": project.notes, "ignored": sorted(ignores),
    }


def render_text(rep: dict) -> str:
    L = []
    L.append(f"app-store-preflight {rep['version']} (rules as of {rep['rules_as_of']})")
    L.append(f"Project: {rep['project']}")
    L.append(f"Stack: {rep['stack']}" + (f" | Expo SDK {rep['expo_sdk']}" if rep["expo_sdk"] else "")
             + (f" | RN {rep['react_native']}" if rep["react_native"] else "") + f" | Platforms: {', '.join(rep['platforms'])}")
    c = rep["counts"]
    L.append(f"Findings: {c['critical']} critical, {c['high']} high, {c['medium']} medium, {c['low']} low, {c['info']} info")
    L.append("")
    for it in rep["findings"]:
        L.append(f"[{it['severity'].upper()}] {it['id']} — {it['title']}  ({'/'.join(it['platforms'])})")
        for e in it["evidence"]:
            L.append(f"    • {e}")
        for n in it["notes"]:
            L.append(f"    note: {n}")
        L.append(f"    why: {it['why']}")
        L.append(f"    fix: {it['fix']}")
        L.append(f"    ref: {'; '.join(it['refs'])}")
        L.append("")
    if rep["declaration_hints"]:
        L.append("Declaration hints (App Privacy / Data safety):")
        for d in rep["declaration_hints"]:
            L.append(f"    • {d['sdk']}: {d['declare']}")
        L.append("")
    L.append("Manual checks (not visible to a code scan):")
    for m in rep["manual_checks"]:
        L.append(f"    [ ] {m}")
    if rep["notes"]:
        L.append("")
        L.append("Scan notes:")
        for n in rep["notes"]:
            L.append(f"    - {n}")
    L.append("")
    L.append(f"{rep['verdict']}.")
    return "\n".join(L)


def render_md(rep: dict) -> str:
    c = rep["counts"]
    L = [f"# Pre-submission report — {rep['verdict']}", "",
         f"- **Project:** `{rep['project']}`", f"- **Stack:** {rep['stack']}",
         f"- **Expo SDK:** {rep['expo_sdk'] or '—'} · **React Native:** {rep['react_native'] or '—'}",
         f"- **Platforms:** {', '.join(rep['platforms'])} · **Rules as of:** {rep['rules_as_of']}",
         f"- **Findings:** {c['critical']} critical · {c['high']} high · {c['medium']} medium · {c['low']} low · {c['info']} info", ""]
    if rep["findings"]:
        L += ["## Fix plan", "", "| # | Severity | Rule | Issue | Platforms |", "|---|---|---|---|---|"]
        for i, it in enumerate(rep["findings"], 1):
            L.append(f"| {i} | {it['severity']} | {it['id']} | {it['title']} | {'/'.join(it['platforms'])} |")
        L.append("")
        L.append("## Details")
        for i, it in enumerate(rep["findings"], 1):
            L += ["", f"### {i}. [{it['severity'].upper()}] {it['id']} — {it['title']}", ""]
            for e in it["evidence"]:
                L.append(f"- `{e}`")
            for n in it["notes"]:
                L.append(f"- _Note:_ {n}")
            L += ["", f"**Why:** {it['why']}", "", f"**Fix:** {it['fix']}", "", f"**Reference:** {'; '.join(it['refs'])}"]
    if rep["declaration_hints"]:
        L += ["", "## Declaration hints (App Privacy / Data safety)", "", "| SDK | What to declare |", "|---|---|"]
        for d in rep["declaration_hints"]:
            L.append(f"| `{d['sdk']}` | {d['declare']} |")
    L += ["", "## Manual checks", ""] + [f"- [ ] {m}" for m in rep["manual_checks"]]
    if rep["notes"]:
        L += ["", "## Scan notes", ""] + [f"- {n}" for n in rep["notes"]]
    L += ["", f"**Verdict: {rep['verdict']}**", ""]
    return "\n".join(L)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Static App Store / Google Play pre-submission compliance scan.")
    ap.add_argument("path", nargs="?", default=".", help="project root (folder with package.json, pubspec.yaml, ios/ or android/)")
    ap.add_argument("--platform", choices=["ios", "android", "both"], default="both")
    ap.add_argument("--format", choices=["text", "md", "json"], default="text")
    ap.add_argument("--output", "-o", help="write the report to this file as well")
    ap.add_argument("--rules", default=str(DEFAULT_RULES), help="rules.json to use")
    ap.add_argument("--min-severity", choices=list(SEV_ORDER), default="info")
    ap.add_argument("--ignore", action="append", default=[], help="rule id to ignore (repeatable; also reads .preflightignore)")
    ap.add_argument("--exclude-dir", action="append", default=[], help="extra directory name to skip")
    ap.add_argument("--expo-config", action="store_true", help="evaluate the Expo config with `npx expo config` (needs node_modules)")
    ap.add_argument("--deep", action="store_true", help="also scan native iOS code of direct dependencies for required-reason APIs")
    ap.add_argument("--strict", action="store_true", help="exit 1 when there are high findings")
    ap.add_argument("--version", action="version", version=__version__)
    a = ap.parse_args(argv)

    root = Path(a.path).expanduser()
    if not root.is_dir():
        print(f"error: {root} is not a directory", file=sys.stderr)
        return 3
    rules = load_json(Path(a.rules))
    if not rules:
        print(f"error: cannot read rules file {a.rules}", file=sys.stderr)
        return 3

    project = Project(root, expo_config=a.expo_config, deep=a.deep, extra_excludes=a.exclude_dir)
    if not (project.is_rn or project.is_flutter or project.has_ios_native or project.has_android_native):
        print("NOT CHECKED. No mobile project found (no package.json with react-native/expo, pubspec.yaml, ios/ or android/).")
        return 3
    platforms = set(project.platforms) if a.platform == "both" else {a.platform} & project.platforms
    if not platforms:
        print(f"NOT CHECKED. Platform '{a.platform}' not present in this project.")
        return 3
    scanner = Scanner(project, rules, platforms)
    scanner.run()
    rep = build_report(project, scanner, rules, load_ignores(project.root, a.ignore), a.min_severity)

    out = json.dumps(rep, indent=2, ensure_ascii=False) if a.format == "json" else (
        render_md(rep) if a.format == "md" else render_text(rep))
    print(out)
    if a.output:
        Path(a.output).write_text(out + "\n", encoding="utf-8")
    if rep["verdict"] == "BLOCKED":
        return 2
    if rep["verdict"] == "REVIEW" and a.strict:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
