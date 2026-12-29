import { useQuery } from "@tanstack/react-query";
import { fetchShiftSchedule } from "../api/shifts";

export function useShiftSchedule() {
  return useQuery({
    queryKey: ["shifts"],
    queryFn: fetchShiftSchedule,
    // The server refreshes the calendar every 30 minutes; this keeps "today" and
    // a running night shift current on a screen that stays open all day
    staleTime: 5 * 60 * 1000,
    refetchInterval: 15 * 60 * 1000,
  });
}
