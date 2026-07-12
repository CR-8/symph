import { useEffect, useState } from "react";
import { View, FlatList, Text, StyleSheet, ActivityIndicator, TouchableOpacity } from "react-native";
import { useRouter } from "expo-router";
import { colors, typography, spacing, borderRadius } from "../../src/theme";
import { EmptyState } from "../../src/components/EmptyState";
import { librariesApi } from "../../src/api/endpoints";
import type { Library } from "../../src/types/media";

export default function LibraryScreen() {
  const [libraries, setLibraries] = useState<Library[]>([]);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    loadLibraries();
  }, []);

  async function loadLibraries() {
    try {
      const libs = await librariesApi.list();
      setLibraries(libs);
    } catch {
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

  return (
    <FlatList
      style={styles.container}
      contentContainerStyle={styles.content}
      data={libraries}
      keyExtractor={(item) => item.id}
      renderItem={({ item }) => (
        <TouchableOpacity
          style={styles.libraryCard}
          activeOpacity={0.7}
          onPress={() => {}}
        >
          <View style={styles.libraryIcon}>
            <Text style={styles.libraryIconText}>
              {item.type.charAt(0).toUpperCase()}
            </Text>
          </View>
          <View style={styles.libraryInfo}>
            <Text style={styles.libraryName}>{item.name}</Text>
            <Text style={styles.libraryMeta}>
              {item.item_count ?? 0} items · {item.path}
            </Text>
          </View>
        </TouchableOpacity>
      )}
      ListEmptyComponent={
        <EmptyState
          title="No libraries"
          subtitle="Add a library in the server settings"
        />
      }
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
  libraryCard: {
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: colors.bgCard,
    borderRadius: borderRadius.md,
    padding: spacing.md,
    marginBottom: spacing.sm,
  },
  libraryIcon: {
    width: 48,
    height: 48,
    borderRadius: borderRadius.sm,
    backgroundColor: colors.bgElevated,
    justifyContent: "center",
    alignItems: "center",
  },
  libraryIconText: {
    ...typography.h2,
    color: colors.primary,
  },
  libraryInfo: {
    flex: 1,
    marginLeft: spacing.md,
  },
  libraryName: {
    ...typography.body,
    color: colors.text,
    fontWeight: "600",
  },
  libraryMeta: {
    ...typography.caption,
    color: colors.textSecondary,
    marginTop: 2,
  },
});
