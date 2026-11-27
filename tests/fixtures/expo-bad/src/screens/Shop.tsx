import { Linking } from 'react-native';
export const buy = () => Linking.openURL('https://buy.stripe.com/test_123');
export const login = () => signInWithGoogle();
export async function ask(q) { return fetch('https://api.openai.com/v1/chat/completions', { body: q }); }
