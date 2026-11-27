import * as AppleAuthentication from 'expo-apple-authentication';
export const signUpCopy = 'Create an account';
export const loginWithGoogle = () => GoogleSignin.signIn();
export const loginWithApple = () => AppleAuthentication.signInAsync();
export const aiConsentCopy = 'Your workout notes are sent to Anthropic (Claude) to generate your plan. We ask for your consent before sharing any data with this third-party AI.';
