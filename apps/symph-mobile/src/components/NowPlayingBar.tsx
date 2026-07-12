import { TouchableOpacity, View, Text, StyleSheet } from "react-native";
import { colors, typography, spacing, borderRadius } from "../theme";
import type { MediaItem } from "../types/media";
import type { PlayerState } from "../hooks/usePlayer";

interface NowPlayingBarProps {
  track: MediaItem | null;
  state: PlayerState;
  onPress: () => void;
  onPlayPause: () => void;
}

export function NowPlayingBar({ track, state, onPress, onPlayPause }: NowPlayingBarProps) {
  if (!track) return null;

  return (
    <TouchableOpacity style={styles.container} onPress={onPress} activeOpacity={0.9}>
      <View style={styles.artwork}>
        <Text style={styles.artworkText}>{track.title.charAt(0)}</Text>
      </View>
      <View style={styles.info}>
        <Text style={styles.title} numberOfLines={1}>{track.title}</Text>
        <Text style={styles.artist} numberOfLines={1}>{track.artist || "Unknown"}</Text>
      </View>
      <TouchableOpacity onPress={onPlayPause} style={styles.playButton}>
        <Text style={styles.playIcon}>
          {state === "playing" ? "⏸" : "▶"}
        </Text>
      </TouchableOpacity>
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: colors.bgElevated,
    borderRadius: borderRadius.md,
    padding: spacing.sm,
    marginHorizontal: spacing.md,
    marginBottom: spacing.sm,
  },
  artwork: {
    width: 40,
    height: 40,
    borderRadius: borderRadius.sm,
    backgroundColor: colors.primaryDark,
    justifyContent: "center",
    alignItems: "center",
  },
  artworkText: {
    ...typography.body,
    color: colors.white,
    fontWeight: "700",
  },
  info: {
    flex: 1,
    marginLeft: spacing.sm,
  },
  title: {
    ...typography.body,
    color: colors.text,
  },
  artist: {
    ...typography.bodySmall,
    color: colors.textSecondary,
  },
  playButton: {
    width: 40,
    height: 40,
    justifyContent: "center",
    alignItems: "center",
  },
  playIcon: {
    fontSize: 20,
    color: colors.text,
  },
});
