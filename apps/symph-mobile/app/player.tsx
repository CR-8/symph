import { View, Text, StyleSheet, TouchableOpacity } from "react-native";
import { Stack, useRouter } from "expo-router";
import { colors, typography, spacing, borderRadius } from "../src/theme";

export default function PlayerScreen() {
  const router = useRouter();

  return (
    <View style={styles.container}>
      <Stack.Screen options={{ headerShown: true, headerTitle: "Now Playing", headerStyle: { backgroundColor: colors.bg }, headerTintColor: colors.text }} />

      <View style={styles.artwork}>
        <Text style={styles.artworkText}>♫</Text>
      </View>

      <Text style={styles.title}>No track playing</Text>
      <Text style={styles.artist}>Select a track to start playback</Text>

      <View style={styles.controls}>
        <TouchableOpacity style={styles.controlButton}>
          <Text style={styles.controlText}>⏮</Text>
        </TouchableOpacity>
        <TouchableOpacity style={[styles.controlButton, styles.playButton]}>
          <Text style={styles.playText}>▶</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.controlButton}>
          <Text style={styles.controlText}>⏭</Text>
        </TouchableOpacity>
      </View>

      <TouchableOpacity style={styles.closeButton} onPress={() => router.back()}>
        <Text style={styles.closeText}>Close</Text>
      </TouchableOpacity>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: colors.bg,
    alignItems: "center",
    justifyContent: "center",
    padding: spacing.xl,
  },
  artwork: {
    width: 280,
    height: 280,
    borderRadius: borderRadius.lg,
    backgroundColor: colors.bgElevated,
    justifyContent: "center",
    alignItems: "center",
    marginBottom: spacing.xl,
  },
  artworkText: {
    fontSize: 80,
    color: colors.textMuted,
  },
  title: {
    ...typography.h2,
    color: colors.text,
    textAlign: "center",
  },
  artist: {
    ...typography.body,
    color: colors.textSecondary,
    textAlign: "center",
    marginTop: spacing.xs,
  },
  controls: {
    flexDirection: "row",
    alignItems: "center",
    marginTop: spacing.xl,
    gap: spacing.lg,
  },
  controlButton: {
    width: 56,
    height: 56,
    borderRadius: 28,
    backgroundColor: colors.bgCard,
    justifyContent: "center",
    alignItems: "center",
  },
  playButton: {
    width: 72,
    height: 72,
    borderRadius: 36,
    backgroundColor: colors.primary,
  },
  controlText: {
    fontSize: 24,
    color: colors.text,
  },
  playText: {
    fontSize: 28,
    color: colors.white,
  },
  closeButton: {
    marginTop: spacing.xxl,
    paddingVertical: spacing.sm,
    paddingHorizontal: spacing.lg,
  },
  closeText: {
    ...typography.body,
    color: colors.textSecondary,
  },
});
