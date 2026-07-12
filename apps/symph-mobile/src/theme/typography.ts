import { TextStyle } from "react-native";

export const typography: Record<string, TextStyle> = {
  h1: { fontSize: 32, fontWeight: "700", letterSpacing: -0.5 },
  h2: { fontSize: 24, fontWeight: "700", letterSpacing: -0.3 },
  h3: { fontSize: 20, fontWeight: "600", letterSpacing: -0.2 },
  body: { fontSize: 16, fontWeight: "400" },
  bodySmall: { fontSize: 14, fontWeight: "400" },
  caption: { fontSize: 12, fontWeight: "400" },
  label: { fontSize: 14, fontWeight: "500", letterSpacing: 0.5, textTransform: "uppercase" },
  button: { fontSize: 16, fontWeight: "600" },
};
