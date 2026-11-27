const brand = require(`./brands/${process.env.APP_VARIANT}.json`);
module.exports = {
  expo: {
    name: brand.name,
    ios: { bundleIdentifier: brand.bundleId, config: { usesNonExemptEncryption: false },
      infoPlist: { NSLocationWhenInUseUsageDescription: "Shows the gyms near you on the map and the distance to your next class." } },
    android: { blockedPermissions: ["android.permission.ACCESS_BACKGROUND_LOCATION"] },
    plugins: [["expo-build-properties", { android: { targetSdkVersion: 36 } }]],
  },
};
