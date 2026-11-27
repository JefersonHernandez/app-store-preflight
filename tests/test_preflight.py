"""Run with:  python3 -m unittest discover -s tests -v   (from the repo root)"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "app-store-preflight"
SCRIPT = SKILL / "scripts" / "preflight.py"
FIX = ROOT / "tests" / "fixtures"


def scan(path, *args):
    res = subprocess.run([sys.executable, str(SCRIPT), str(path), "--format", "json", *args],
                         capture_output=True, text=True)
    rep = json.loads(res.stdout) if res.stdout.strip().startswith("{") else None
    return res.returncode, rep, res


def ids(rep, severity=None):
    return {f["id"] for f in rep["findings"] if severity is None or f["severity"] == severity}


class RulesFile(unittest.TestCase):
    def test_rules_are_valid_and_unique(self):
        rules = json.loads((SKILL / "rules" / "rules.json").read_text())
        seen = set()
        for r in rules["rules"]:
            for k in ("id", "platforms", "severity", "category", "title", "refs", "why", "fix"):
                self.assertIn(k, r, f"{r.get('id')} missing {k}")
            self.assertNotIn(r["id"], seen)
            seen.add(r["id"])
            self.assertIn(r["severity"], {"critical", "high", "medium", "low", "info"})

    def test_every_rule_used_by_scanner_exists(self):
        import re
        rules = {r["id"] for r in json.loads((SKILL / "rules" / "rules.json").read_text())["rules"]}
        used = set(re.findall(r'self\.add\("([A-Z0-9-]+)"', SCRIPT.read_text()))
        self.assertTrue(used <= rules, used - rules)


class ExpoBad(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code, cls.rep, _ = scan(FIX / "expo-bad")

    def test_blocked(self):
        self.assertEqual(self.code, 2)
        self.assertEqual(self.rep["verdict"], "BLOCKED")

    def test_expected_findings(self):
        expected = {"X-EXPO-001", "AND-SDK-001", "IOS-SDK-001", "X-SEC-001", "AND-PERM-001", "AND-PERM-003",
                    "AND-PERM-004", "AND-PERM-005", "IOS-AUTH-001", "IOS-IAP-001", "IOS-PERM-002", "IOS-PRIV-003",
                    "X-ACCT-001", "X-AI-001", "X-UGC-001", "X-META-001", "X-META-002", "X-META-003", "X-SEC-002",
                    "X-A11Y-001", "X-A11Y-002", "X-REVIEW-001"}
        self.assertTrue(expected <= ids(self.rep), expected - ids(self.rep))

    def test_expo_public_secret_flagged(self):
        sec = next(f for f in self.rep["findings"] if f["id"] == "X-SEC-001")
        self.assertTrue(any("EXPO_PUBLIC_OPENAI_API_KEY" in e for e in sec["evidence"]))

    def test_declaration_hints(self):
        sdks = {d["sdk"] for d in self.rep["declaration_hints"]}
        self.assertIn("react-native-google-mobile-ads", sdks)
        self.assertIn("openai", sdks)


class ExpoGood(unittest.TestCase):
    def test_clear(self):
        code, rep, _ = scan(FIX / "expo-good")
        self.assertEqual(code, 0)
        self.assertEqual(rep["verdict"], "CLEAR")
        self.assertFalse(ids(rep, "critical") | ids(rep, "high"))
        self.assertNotIn("IOS-AUTH-001", ids(rep))
        self.assertNotIn("X-ACCT-001", ids(rep))
        self.assertNotIn("IOS-IAP-002", ids(rep))


class BareRN(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code, cls.rep, _ = scan(FIX / "rn-bare-bad")

    def test_expected_findings(self):
        expected = {"AND-BILL-001", "AND-HC-001", "AND-MAN-001", "AND-PERM-001", "AND-SDK-001", "IOS-PRIV-001",
                    "AND-FGS-001", "AND-MAN-003", "AND-SDK-002", "AND-SIGN-001", "IOS-IAP-002", "IOS-PERM-002",
                    "IOS-PRIV-002", "AND-MAN-002", "AND-PERM-006", "AND-PERM-007", "IOS-ATS-001", "IOS-PERM-003"}
        self.assertTrue(expected <= ids(self.rep), expected - ids(self.rep))

    def test_debug_manifest_is_ignored(self):
        cleartext = next(f for f in self.rep["findings"] if f["id"] == "AND-MAN-002")
        self.assertFalse(any("src/debug" in e for e in cleartext["evidence"]))

    def test_platform_filter(self):
        _, rep, _ = scan(FIX / "rn-bare-bad", "--platform", "ios")
        self.assertFalse(any(i.startswith("AND-") and i != "AND-PERM-005" for i in ids(rep)))


class Flutter(unittest.TestCase):
    def test_missing_purpose_strings(self):
        code, rep, _ = scan(FIX / "flutter-min")
        self.assertEqual(code, 2)
        self.assertIn("IOS-PERM-001", ids(rep))
        self.assertIn("IOS-AUTH-001", ids(rep))


class WhiteLabel(unittest.TestCase):
    def test_detected_and_static_config_read(self):
        _, rep, _ = scan(FIX / "expo-whitelabel")
        self.assertIn("X-WL-001", ids(rep))
        self.assertNotIn("AND-SDK-001", ids(rep))
        self.assertNotIn("IOS-PERM-002", ids(rep))
        self.assertTrue(any("statically" in n for n in rep["notes"]))


class Options(unittest.TestCase):
    def test_ignore_file_and_flag(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(FIX / "expo-bad", tmp / "app")
            (tmp / "app" / ".preflightignore").write_text("X-EXPO-001  # upgrading next sprint\n")
            _, rep, _ = scan(tmp / "app", "--ignore", "AND-SDK-001")
            self.assertNotIn("X-EXPO-001", ids(rep))
            self.assertNotIn("AND-SDK-001", ids(rep))
        finally:
            shutil.rmtree(tmp)

    def test_markdown_output_file(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            out = tmp / "r.md"
            subprocess.run([sys.executable, str(SCRIPT), str(FIX / "rn-bare-bad"), "--format", "md", "-o", str(out)],
                           capture_output=True, text=True)
            md = out.read_text()
            self.assertIn("# Pre-submission report — BLOCKED", md)
            self.assertIn("| # | Severity | Rule |", md)
        finally:
            shutil.rmtree(tmp)

    def test_not_a_project(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            res = subprocess.run([sys.executable, str(SCRIPT), str(tmp)], capture_output=True, text=True)
            self.assertEqual(res.returncode, 3)
            self.assertIn("NOT CHECKED", res.stdout)
        finally:
            shutil.rmtree(tmp)

    def test_deep_scans_dependency_native_code(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            app = tmp / "app"
            (app / "ios" / "App").mkdir(parents=True)
            (app / "ios" / "App" / "PrivacyInfo.xcprivacy").write_bytes(
                b'<?xml version="1.0"?><plist version="1.0"><dict><key>NSPrivacyAccessedAPITypes</key><array>'
                b'<dict><key>NSPrivacyAccessedAPIType</key><string>NSPrivacyAccessedAPICategoryUserDefaults</string></dict>'
                b'</array></dict></plist>')
            (app / "package.json").write_text('{"dependencies":{"react-native":"0.81.0","some-lib":"1.0.0"}}')
            lib = app / "node_modules" / "some-lib" / "ios"
            lib.mkdir(parents=True)
            (lib / "Disk.m").write_text("NSDictionary *a = [fm attributesOfFileSystemForPath:p error:nil][NSFileSystemFreeSize];")
            _, shallow, _ = scan(app)
            _, deep, _ = scan(app, "--deep")
            self.assertNotIn("IOS-PRIV-001", ids(shallow))
            self.assertIn("IOS-PRIV-001", ids(deep))
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
