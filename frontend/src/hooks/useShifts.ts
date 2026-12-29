import { useQuery } from "@tanstack/react-query";
import { fetchShiftSchedule } from "../api/shifts";

export const SHIFTS_KEY = ["shifts"];

export function useShiftSchedule() {
  return useQuery({
    queryKey: SHIFTS_KEY,
    // Wrapped so React Query's context argument isn't taken as the refresh flag
    queryFn: () => fetchShiftSchedule(),
    // The server fetches the calendar every hour. Re-reading its copy every 15 minutes
    // keeps "Today" and a running night shift current on a screen that stays open all day.
    staleTime: 5 * 60 * 1000,
    refetchInterval: 15 * 60 * 1000,
  });
}
