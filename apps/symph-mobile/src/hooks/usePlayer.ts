import { useState, useCallback, useRef } from "react";
import type { MediaItem } from "../types/media";

export type PlayerState = "idle" | "loading" | "playing" | "paused" | "error";

export function usePlayer() {
  const [currentTrack, setCurrentTrack] = useState<MediaItem | null>(null);
  const [queue, setQueue] = useState<MediaItem[]>([]);
  const [state, setState] = useState<PlayerState>("idle");
  const [position, setPosition] = useState(0);
  const [duration, setDuration] = useState(0);
  const queueIndexRef = useRef(0);

  const play = useCallback(async (track: MediaItem) => {
    setCurrentTrack(track);
    setState("loading");
    try {
      setState("playing");
    } catch {
      setState("error");
    }
  }, []);

  const pause = useCallback(() => {
    setState("paused");
  }, []);

  const resume = useCallback(() => {
    setState("playing");
  }, []);

  const stop = useCallback(() => {
    setCurrentTrack(null);
    setState("idle");
    setPosition(0);
  }, []);

  const seekTo = useCallback((time: number) => {
    setPosition(time);
  }, []);

  const playQueue = useCallback((tracks: MediaItem[], startIndex = 0) => {
    setQueue(tracks);
    queueIndexRef.current = startIndex;
    if (tracks[startIndex]) {
      play(tracks[startIndex]);
    }
  }, [play]);

  const next = useCallback(() => {
    const nextIndex = queueIndexRef.current + 1;
    if (queue[nextIndex]) {
      queueIndexRef.current = nextIndex;
      play(queue[nextIndex]);
    }
  }, [queue, play]);

  const previous = useCallback(() => {
    const prevIndex = queueIndexRef.current - 1;
    if (prevIndex >= 0 && queue[prevIndex]) {
      queueIndexRef.current = prevIndex;
      play(queue[prevIndex]);
    }
  }, [queue, play]);

  const addToQueue = useCallback((track: MediaItem) => {
    setQueue(prev => [...prev, track]);
  }, []);

  const removeFromQueue = useCallback((index: number) => {
    setQueue(prev => prev.filter((_, i) => i !== index));
  }, []);

  const clearQueue = useCallback(() => {
    setQueue([]);
    queueIndexRef.current = 0;
  }, []);

  return {
    currentTrack,
    queue,
    state,
    position,
    duration,
    play,
    pause,
    resume,
    stop,
    seekTo,
    playQueue,
    next,
    previous,
    addToQueue,
    removeFromQueue,
    clearQueue,
  };
}
