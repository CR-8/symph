import { useState, useCallback, useRef } from "react";
import { View, FlatList, TextInput, Text, StyleSheet, ActivityIndicator } from "react-native";
import { colors, typography, spacing, borderRadius } from "../../src/theme";
import { TrackCard } from "../../src/components/TrackCard";
import { EmptyState } from "../../src/components/EmptyState";
import { searchApi } from "../../src/api/endpoints";
import type { MediaItem } from "../../src/types/media";

export default function SearchScreen() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<MediaItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);
  const debounceRef = useRef<ReturnType<typeof setTimeout>>();

  const handleSearch = useCallback((text: string) => {
    setQuery(text);
    if (debounceRef.current) clearTimeout(debounceRef.current);

    if (text.length < 2) {
      setResults([]);
      setHasSearched(false);
      return;
    }

    debounceRef.current = setTimeout(async () => {
      setLoading(true);
      setHasSearched(true);
      try {
        const res = await searchApi.query(text);
        setResults(res.items);
      } catch {
        setResults([]);
      } finally {
        setLoading(false);
      }
    }, 300);
  }, []);

  return (
    <View style={styles.container}>
      <TextInput
        style={styles.searchInput}
        placeholder="Search tracks, albums, artists..."
        placeholderTextColor={colors.textMuted}
        value={query}
        onChangeText={handleSearch}
        autoCapitalize="none"
        autoCorrect={false}
      />
      {loading && (
        <ActivityIndicator size="small" color={colors.primary} style={styles.loader} />
      )}
      <FlatList
        data={results}
        keyExtractor={(item) => item.id}
        renderItem={({ item, index }) => (
          <TrackCard track={item} index={index} onPress={() => {}} />
        )}
        contentContainerStyle={styles.results}
        ListEmptyComponent={
          hasSearched ? (
            <EmptyState title="No results" subtitle={`No matches for "${query}"`} />
          ) : null
        }
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: colors.bg,
  },
  searchInput: {
    ...typography.body,
    color: colors.text,
    backgroundColor: colors.bgCard,
    borderRadius: borderRadius.md,
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.sm + 2,
    margin: spacing.md,
    borderWidth: 1,
    borderColor: colors.border,
  },
  loader: {
    marginBottom: spacing.sm,
  },
  results: {
    paddingHorizontal: spacing.md,
    paddingBottom: spacing.xl,
  },
});
