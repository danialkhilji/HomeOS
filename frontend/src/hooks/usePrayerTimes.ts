import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  fetchPrayerTimes,
  fetchPrayerSettings,
  updatePrayerSettings,
  fetchCalculationMethods,
} from "../api/prayer";
import type { PrayerSettings } from "../types";

const PRAYER_TIMES_KEY = ["prayer-times"];
const PRAYER_SETTINGS_KEY = ["prayer-settings"];

export function usePrayerTimes() {
  return useQuery({
    queryKey: PRAYER_TIMES_KEY,
    queryFn: fetchPrayerTimes,
    staleTime: 60 * 60 * 1000,
  });
}

export function usePrayerSettings() {
  return useQuery({
    queryKey: PRAYER_SETTINGS_KEY,
    queryFn: fetchPrayerSettings,
  });
}

export function useCalculationMethods() {
  return useQuery({
    queryKey: ["prayer-methods"],
    queryFn: fetchCalculationMethods,
    staleTime: Infinity,
  });
}

export function useUpdatePrayerSettings() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: PrayerSettings) => updatePrayerSettings(data),
    onSuccess: (saved) => {
      queryClient.setQueryData(PRAYER_SETTINGS_KEY, saved);
      // The backend refetches on save, so this picks up the new times straight away
      queryClient.invalidateQueries({ queryKey: PRAYER_TIMES_KEY });
    },
  });
}
