import { TouchableOpacity, View, Text, StyleSheet } from "react-native";
import { colors, typography, spacing, borderRadius } from "../theme";
import type { Album } from "../types/media";

interface AlbumCardProps {
  album: Album;
  onPress: (album: Album) => void;
}

export function AlbumCard({ album, onPress }: AlbumCardProps) {
  return (
    <TouchableOpacity
      style={styles.container}
      onPress={() => onPress(album)}
      activeOpacity={0.7}
    >
      <View style={styles.artwork}>
        <Text style={styles.artworkText}>
          {album.name.charAt(0)}
        </Text>
      </View>
      <Text style={styles.title} numberOfLines={1}>
        {album.name}
      </Text>
      <Text style={styles.artist} numberOfLines={1}>
        {album.artist}
      </Text>
      <Text style={styles.meta}>
        {album.track_count} tracks
        {album.year ? ` · ${album.year}` : ""}
      </Text>
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  container: {
    width: 160,
    marginRight: spacing.md,
  },
  artwork: {
    width: 160,
    height: 160,
    borderRadius: borderRadius.md,
    backgroundColor: colors.bgElevated,
    justifyContent: "center",
    alignItems: "center",
    marginBottom: spacing.sm,
  },
  artworkText: {
    ...typography.h1,
    color: colors.textMuted,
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
  meta: {
    ...typography.caption,
    color: colors.textMuted,
    marginTop: 2,
  },
});
