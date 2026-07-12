export interface MediaItem {
  id: string;
  title: string;
  artist?: string;
  album?: string;
  album_artist?: string;
  genre?: string;
  duration?: number;
  bitrate?: number;
  sample_rate?: number;
  track_number?: number;
  disc_number?: number;
  year?: number;
  mime_type: string;
  size: number;
  file_path: string;
  checksum: string;
  library_id: string;
  created_at: string;
  updated_at: string;
}

export interface Album {
  id: string;
  name: string;
  artist: string;
  year?: number;
  genre?: string;
  artwork_path?: string;
  track_count: number;
  duration?: number;
}

export interface Artist {
  id: string;
  name: string;
  album_count: number;
  track_count: number;
  genre?: string;
}

export interface Playlist {
  id: string;
  name: string;
  description?: string;
  is_public: boolean;
  track_count: number;
  duration?: number;
  created_at: string;
}

export interface Library {
  id: string;
  name: string;
  path: string;
  type: string;
  item_count: number;
  last_scanned_at?: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}
