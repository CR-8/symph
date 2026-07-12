import { useEffect, useState } from "react";
import { View, FlatList, Text, StyleSheet, ActivityIndicator } from "react-native";
import { colors, typography, spacing } from "../../src/theme";
import { TrackCard } from "../../src/components/TrackCard";
import { AlbumCard } from "../../src/components/AlbumCard";
import { EmptyState } from "../../src/components/EmptyState";
import { mediaApi, albumsApi } from "../../src/api/endpoints";
import type { MediaItem, Album } from "../../src/types/media";

export default function HomeScreen() {
  const [recentTracks, setRecentTracks] = useState<MediaItem[]>([]);
  const [recentAlbums, setRecentAlbums] = useState<Album[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadData();
  }, []);

  async function loadData() {
    try {
      const [tracksRes, albumsRes] = await Promise.all([
        mediaApi.list({ page: 1, page_size: 10, sort: "updated_at", order: "desc" }),
        albumsApi.list(),
      ]);
      setRecentTracks(tracksRes.items);
      setRecentAlbums(albumsRes.items.slice(0, 10));
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  if (loading) {
    return (
      <View style={styles.centered}>
        <ActivityIndicator size="large" color={colors.primary} />
      </View>
    );
  }

  if (error) {
    return <EmptyState title="Could not connect" subtitle={error} />;
  }

  return (
    <FlatList
      style={styles.container}
      contentContainerStyle={styles.content}
      data={recentTracks}
      keyExtractor={(item) => item.id}
      ListHeaderComponent={
        <>
          <Text style={styles.sectionTitle}>Recent Albums</Text>
          <FlatList
            horizontal
            data={recentAlbums}
            keyExtractor={(item) => item.id}
            renderItem={({ item }) => (
              <AlbumCard album={item} onPress={() => {}} />
            )}
            showsHorizontalScrollIndicator={false}
            contentContainerStyle={styles.albumsRow}
          />
          <Text style={styles.sectionTitle}>Recently Added</Text>
        </>
      }
      renderItem={({ item, index }) => (
        <TrackCard track={item} index={index} onPress={() => {}} />
      )}
      ListEmptyComponent={<EmptyState title="No tracks yet" subtitle="Add a library to get started" />}
    />
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: colors.bg,
  },
  content: {
    padding: spacing.md,
  },
  centered: {
    flex: 1,
    justifyContent: "center",
    alignItems: "center",
    backgroundColor: colors.bg,
  },
  sectionTitle: {
    ...typography.h3,
    color: colors.text,
    marginBottom: spacing.sm,
    marginTop: spacing.md,
  },
  albumsRow: {
    paddingBottom: spacing.md,
  },
});
