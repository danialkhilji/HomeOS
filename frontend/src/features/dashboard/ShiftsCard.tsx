import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Card, CalendarIcon, ChevronRightIcon } from "../../components";
import { TAP_SPRING } from "../../constants";
import { useShiftSchedule } from "../../hooks/useShifts";
import { parseLocalDate } from "./binDates";
import { compactTimes, shiftStatus, weekdayShort } from "./shiftDisplay";
import ShiftChip from "./ShiftChip";
import ShiftRotaModal from "./ShiftRotaModal";
import type { ShiftDay } from "../../types";

// Re-renders every minute so the status line changes when a shift starts or ends
function useNow(intervalMs = 60 * 1000): Date {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), intervalMs);
    return () => clearInterval(timer);
  }, [intervalMs]);
  return now;
}

function DayColumn({ day, isToday }: { day: ShiftDay; isToday: boolean }) {
  const [first, ...others] = day.shifts;
  return (
    <div
      className={`flex flex-col items-center gap-1 px-0.5 py-1.5 rounded-xl ${isToday ? "bg-primary/10" : ""}`}
    >
      <span
        className={`text-xs font-semibold tracking-wide ${isToday ? "text-primary" : "text-text-muted"}`}
      >
        {weekdayShort(day.date).toUpperCase()}
      </span>
      <span className={`text-sm ${isToday ? "font-semibold text-primary" : "text-text"}`}>
        {parseLocalDate(day.date).getDate()}
      </span>
      <div className="h-6 flex items-center">
        {first ? <ShiftChip shift={first} /> : <span className="text-xs text-text-faint">Off</span>}
      </div>
      <span className="h-4 text-[11px] text-text-muted whitespace-nowrap">
        {first ? compactTimes(first) : ""}
        {others.length > 0 ? ` +${others.length}` : ""}
      </span>
    </div>
  );
}

export default function ShiftsCard() {
  const { data, isLoading } = useShiftSchedule();
  const now = useNow();
  const [rotaOpen, setRotaOpen] = useState(false);

  // Hidden unless a shift calendar link is set up
  if (isLoading || !data?.enabled) return null;

  const title = data.title ?? "Shifts";
  const status = data.error ? null : shiftStatus(data, now);

  return (
    <Card title={`🗓️ ${title}`}>
      {data.error || !status ? (
        <p className="text-sm text-text-muted">
          Couldn't load the shift calendar. Trying again shortly.
        </p>
      ) : (
        <>
          <div
            className={`rounded-xl px-3 py-2.5 text-base ${
              status.atWork ? "bg-primary/10" : "border border-border bg-surface-dim"
            }`}
          >
            <span className={`font-semibold ${status.atWork ? "text-primary" : "text-text"}`}>
              {status.lead}
            </span>
            <span className="text-text-muted"> · {status.detail}</span>
          </div>

          <div className="grid grid-cols-7 gap-1 mt-3">
            {data.days.map((day, index) => (
              <DayColumn key={day.date} day={day} isToday={index === 0} />
            ))}
          </div>

          {data.stale && (
            <p className="text-xs text-text-faint mt-2">
              Couldn't update just now, so this is the last saved copy.
            </p>
          )}

          <motion.button
            type="button"
            whileTap={{ scale: 0.98 }}
            transition={TAP_SPRING}
            onClick={() => setRotaOpen(true)}
            className="mt-3 w-full min-h-[44px] flex items-center gap-2.5 rounded-xl border border-border bg-surface-dim px-3 py-1.5 text-left"
          >
            <CalendarIcon size={18} className="text-primary shrink-0" />
            <p className="flex-1 min-w-0 truncate text-sm text-text-muted">
              <span className="font-semibold text-text">Full rota</span> · every published shift
            </p>
            <ChevronRightIcon size={18} className="text-text-faint shrink-0" />
          </motion.button>
        </>
      )}

      <ShiftRotaModal open={rotaOpen} onClose={() => setRotaOpen(false)} title={title} />
    </Card>
  );
}
