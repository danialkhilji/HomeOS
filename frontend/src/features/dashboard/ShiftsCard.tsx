import { Card } from "../../components";
import { useShiftSchedule } from "../../hooks/useShifts";
import { formatShortDate } from "./binDates";
import type { Shift } from "../../types";

function shiftTimes(shift: Shift): string {
  if (shift.all_day) return "All day";
  // Night shifts run past midnight, so show them as a span into the next day
  if (shift.ends_next_day) return `${shift.start_time} → ${shift.end_time}`;
  return `${shift.start_time}–${shift.end_time}`;
}

function dayLabel(index: number, date: string): string {
  if (index === 0) return "Today";
  if (index === 1) return "Tomorrow";
  return formatShortDate(date);
}

export default function ShiftsCard() {
  const { data, isLoading } = useShiftSchedule();

  // Hidden unless a shift calendar link is set up
  if (isLoading || !data?.enabled) return null;

  return (
    <Card title={`🗓️ ${data.title}`}>
      {data.error ? (
        <p className="text-sm text-text-muted">
          Couldn't load the shift calendar. Trying again shortly.
        </p>
      ) : (
        <div className="space-y-1">
          {data.days.map((day, index) => {
            const isToday = index === 0;
            const ongoing = isToday ? data.ongoing : null;
            const isOff = day.shifts.length === 0 && !ongoing;
            return (
              <div
                key={day.date}
                className={`flex items-start justify-between gap-3 px-2 py-1.5 rounded-xl ${
                  isToday ? "bg-primary/10" : ""
                }`}
              >
                <span
                  className={`text-base shrink-0 ${isToday ? "font-semibold text-primary" : "text-text"}`}
                >
                  {dayLabel(index, day.date)}
                </span>
                <div className="text-right">
                  {ongoing && (
                    <div className="text-base text-text">
                      {ongoing.title}{" "}
                      <span className="text-sm text-text-muted">until {ongoing.end_time}</span>
                    </div>
                  )}
                  {day.shifts.map((shift, shiftIndex) => (
                    <div key={shiftIndex} className="text-base text-text">
                      {shift.title} <span className="text-sm text-text-muted">{shiftTimes(shift)}</span>
                    </div>
                  ))}
                  {isOff && <span className="text-sm text-text-faint">Off</span>}
                </div>
              </div>
            );
          })}
        </div>
      )}
      {data.stale && !data.error && (
        <p className="text-xs text-text-faint mt-2">
          Couldn't update just now, so this is the last saved copy.
        </p>
      )}
    </Card>
  );
}
