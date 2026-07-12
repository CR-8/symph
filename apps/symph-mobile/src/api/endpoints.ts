import { api } from "./client";
import type { MediaItem, Album, Artist, Playlist, Library, PaginatedResponse } from "../types/media";
import type { User, AuthTokens, AuthRegisterRequest, AuthLoginRequest } from "../types/auth";

export const mediaApi = {
  list: (params?: { page?: number; page_size?: number; sort?: string; order?: string }) =>
    api.get<PaginatedResponse<MediaItem>>(`/items?${new URLSearchParams(params as Record<string, string>)}`),

  get: (id: string) => api.get<MediaItem>(`/items/${id}`),

  streamUrl: (id: string, format?: string) => {
    const params = format ? `?format=${format}` : "";
    return `/items/${id}/stream${params}`;
  },

  downloadUrl: (id: string) => `/items/${id}/download`,
};

export const albumsApi = {
  list: () => api.get<PaginatedResponse<Album>>("/albums"),
  get: (id: string) => api.get<Album>(`/albums/${id}`),
  tracks: (id: string) => api.get<MediaItem[]>(`/albums/${id}/tracks`),
};

export const artistsApi = {
  list: () => api.get<PaginatedResponse<Artist>>("/artists"),
  get: (id: string) => api.get<Artist>(`/artists/${id}`),
  albums: (id: string) => api.get<Album[]>(`/artists/${id}/albums`),
};

export const playlistsApi = {
  list: () => api.get<PaginatedResponse<Playlist>>("/playlists", true),
  get: (id: string) => api.get<Playlist>(`/playlists/${id}`, true),
  create: (data: { name: string; description?: string; is_public?: boolean }) =>
    api.post<Playlist>("/playlists", data, true),
  delete: (id: string) => api.delete(`/playlists/${id}`, true),
  addTrack: (playlistId: string, itemId: string) =>
    api.post(`/playlists/${playlistId}/items`, { item_id: itemId }, true),
  removeTrack: (playlistId: string, itemId: string) =>
    api.delete(`/playlists/${playlistId}/items/${itemId}`, true),
};

export const librariesApi = {
  list: () => api.get<Library[]>("/libraries"),
  get: (id: string) => api.get<Library>(`/libraries/${id}`),
  scan: (id: string) => api.post<{ status: string }>(`/libraries/${id}/scan`, undefined, true),
};

export const searchApi = {
  query: (q: string, type?: string) =>
    api.get<PaginatedResponse<MediaItem>>(`/search/query?q=${encodeURIComponent(q)}${type ? `&type=${type}` : ""}`),
  autocomplete: (q: string) =>
    api.get<string[]>(`/search/autocomplete?q=${encodeURIComponent(q)}`),
};

export const favoritesApi = {
  list: () => api.get<MediaItem[]>("/favorites", true),
  toggle: (itemId: string) => api.post<{ is_favorite: boolean }>(`/favorites/${itemId}`, undefined, true),
};

export const ratingsApi = {
  get: (itemId: string) => api.get<{ rating: number | null }>(`/ratings/${itemId}`, true),
  set: (itemId: string, rating: number) =>
    api.put<{ rating: number }>(`/ratings/${itemId}`, { rating }, true),
};

export const authApi = {
  register: (data: AuthRegisterRequest) =>
    api.post<{ user: User } & AuthTokens>("/auth/register", data),

  login: (data: AuthLoginRequest) =>
    api.post<{ user: User } & AuthTokens>("/auth/login", data),

  me: () => api.get<User>("/auth/me", true),

  updateMe: (data: Partial<AuthRegisterRequest>) =>
    api.put<User>("/auth/me", data, true),

  deleteMe: () => api.delete<void>("/auth/me", true),
};
