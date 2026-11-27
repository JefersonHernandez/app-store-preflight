import * as RNIap from 'react-native-iap';
export const buy = (sku) => RNIap.requestPurchase({ sku });
export const terms = 'https://example.com/privacy';
