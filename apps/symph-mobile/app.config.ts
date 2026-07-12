import type { ExpoConfig } from "expo/config";

const config: ExpoConfig = {
  name: "Symph",
  slug: "symph",
  version: "0.10.0",
  orientation: "portrait",
  icon: "./assets/images/icon.png",
  scheme: "symph",
  userInterfaceStyle: "automatic",
  newArchEnabled: true,
  ios: {
    supportsTablet: true,
    bundleIdentifier: "com.symph.player",
  },
  android: {
    adaptiveIcon: {
      foregroundImage: "./assets/images/adaptive-icon.png",
      backgroundColor: "#0a0a0f",
    },
    package: "com.symph.player",
  },
  web: {
    bundler: "metro",
    output: "single",
    favicon: "./assets/images/favicon.png",
  },
  plugins: [
    "expo-router",
    "expo-secure-store",
    [
      "react-native-track-player",
      {
        "backgroundModes": ["audio", "fetch"],
      },
    ],
  ],
  experiments: {
    typedRoutes: true,
  },
};

export default config;
