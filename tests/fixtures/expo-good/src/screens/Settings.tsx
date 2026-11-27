import { Pressable, Text, Linking } from 'react-native';
import Purchases from 'react-native-purchases';
export default function Settings() {
  return (<>
    <Pressable accessibilityLabel="Restore purchases" onPress={() => Purchases.restorePurchases()}><Text>Restore purchases</Text></Pressable>
    <Pressable accessibilityLabel="Delete account" onPress={() => deleteAccount()}><Text>Delete account</Text></Pressable>
    <Pressable accessibilityLabel="Privacy policy" onPress={() => Linking.openURL('https://sano.example/privacy')}><Text>Privacy Policy</Text></Pressable>
    <Pressable accessibilityLabel="Terms" onPress={() => Linking.openURL('https://sano.example/terms')}><Text>Terms of Use</Text></Pressable>
  </>);
}
