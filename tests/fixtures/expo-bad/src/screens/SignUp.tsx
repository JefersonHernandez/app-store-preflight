import { Pressable, Text } from 'react-native';
import OpenAI from 'openai';
export default function SignUp() {
  const go = () => fetch('http://api.example.com/v1/register');
  return (<>
    <Text allowFontScaling={false}>Create an account</Text>
    <Text>Lorem ipsum dolor sit amet</Text>
    <Text>Also available on Google Play for Android phones</Text>
    <Pressable onPress={() => go()}><Icon /></Pressable>
    <Pressable onPress={() => go()}><Icon /></Pressable>
    <Pressable onPress={() => go()}><Icon /></Pressable>
    <Pressable onPress={() => go()}><Icon /></Pressable>
    <Pressable onPress={() => go()} accessibilityLabel="Close"><Icon /></Pressable>
    <Pressable onPress={() => go()}><Icon /></Pressable>
  </>);
}
