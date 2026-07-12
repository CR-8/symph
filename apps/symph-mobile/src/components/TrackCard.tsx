import { TouchableOpacity, View, Text, StyleSheet } from "react-native";
import { colors, typography, spacing, borderRadius } from "../theme";
import type { MediaItem } from "../types/media";

interface TrackCardProps {
  track: MediaItem;
  onPress: (track: MediaItem) => void;
  index?: number;
}

export function TrackCard({ track, onPress, index }: TrackCardProps) {
  const minutes = track.duration ? Math.floor(track.duration / 60) : 0;
  const seconds = track.duration ? Math.floor(track.duration % 60) : 0;

  return (
    <TouchableOpacity
      style={styles.container}
      onPress={() => onPress(track)}
      activeOpacity={0.7}
    >
      <View style={styles.left}>
        {index !== undefined && (
          <Text style={styles.index}>{index + 1}</Text>
        )}
        <View style={styles.info}>
          <Text style={styles.title} numberOfLines={1}>
            {track.title}
          </Text>
          <Text style={styles.artist} numberOfLines={1}>
            {track.artist || "Unknown Artist"}
          </Text>
        </View>
      </View>
      <Text style={styles.duration}>
        {minutes}:{seconds.toString().padStart(2, "0")}
      </Text>
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingVertical: spacing.sm,
    paddingHorizontal: spacing.md,
    backgroundColor: colors.bgCard,
    borderRadius: borderRadius.md,
    marginBottom: spacing.xs,
  },
  left: {
    flexDirection: "row",
    alignItems: "center",
    flex: 1,
  },
  index: {
    ...typography.bodySmall,
    color: colors.textMuted,
    width: 24,
    textAlign: "center",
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
    marginTop: 2,
  },
  duration: {
    ...typography.bodySmall,
    color: colors.textMuted,
    marginLeft: spacing.sm,
  },
});
