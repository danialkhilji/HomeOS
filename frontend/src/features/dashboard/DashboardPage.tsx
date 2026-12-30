import { useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useState } from "react";
import { PullToRefresh } from "../../components";
import WeatherCard from "./WeatherCard";
import CalendarWidget from "../calendar/CalendarWidget";
import CalendarModal from "../calendar/CalendarModal";
import PrayerTimesBar from "./PrayerTimesBar";
import ShiftsCard from "./ShiftsCard";
import { SHIFTS_KEY, SHIFT_ROTA_KEY } from "../../hooks/useShifts";
import { fetchShiftSchedule } from "../../api/shifts";
import BinCollectionCard from "./BinCollectionCard";
import TasksCard from "./TasksCard";
import ShoppingCard from "./ShoppingCard";
import NotesCard from "./NotesCard";
import BirthdayCard from "../calendar/BirthdayCard";

export default function DashboardPage() {
  const queryClient = useQueryClient();
  const [calendarOpen, setCalendarOpen] = useState(false);

  useEffect(() => {
    const interval = setInterval(() => {
      queryClient.invalidateQueries({ queryKey: ["tasks"] });
      queryClient.invalidateQueries({ queryKey: ["shopping"] });
      queryClient.invalidateQueries({ queryKey: ["notes"] });
      queryClient.invalidateQueries({ queryKey: ["birthdays"] });
      queryClient.invalidateQueries({ queryKey: ["bins"] });
    }, 5 * 60 * 1000);
    return () => clearInterval(interval);
  }, [queryClient]);

  const handleRefresh = useCallback(async () => {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ["weather"] }),
      queryClient.invalidateQueries({ queryKey: ["prayer-times"] }),
      queryClient.invalidateQueries({ queryKey: ["tasks"] }),
      queryClient.invalidateQueries({ queryKey: ["shopping"] }),
      queryClient.invalidateQueries({ queryKey: ["notes"] }),
      queryClient.invalidateQueries({ queryKey: ["birthdays"] }),
      queryClient.invalidateQueries({ queryKey: ["bins"] }),
      // Fetches the shift calendar again instead of re-reading the server's copy,
      // then marks the full rota as out of date so the popup reloads it
      queryClient
        .fetchQuery({ queryKey: SHIFTS_KEY, queryFn: () => fetchShiftSchedule(true), staleTime: 0 })
        .then(() => queryClient.invalidateQueries({ queryKey: SHIFT_ROTA_KEY }))
        .catch(() => undefined),
    ]);
  }, [queryClient]);

  return (
    <PullToRefresh onRefresh={handleRefresh}>
      <div className="space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <WeatherCard />
          <CalendarWidget onExpand={() => setCalendarOpen(true)} />
        </div>
        <PrayerTimesBar />
        <ShiftsCard />
        <BinCollectionCard />
        <BirthdayCard />
        <TasksCard />
        <ShoppingCard />
        <NotesCard />
      </div>

      <CalendarModal
        open={calendarOpen}
        onClose={() => setCalendarOpen(false)}
      />
    </PullToRefresh>
  );
}
