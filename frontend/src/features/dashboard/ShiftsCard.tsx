import { Fragment, useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Card, CalendarIcon, ChevronRightIcon } from "../../components";
import { TAP_SPRING } from "../../constants";
import { useShiftSchedule } from "../../hooks/useShifts";
import { toDateKey } from "./binDates";
import { plainLabel, shiftStatus, timeRange12, weekRows } from "./shiftDisplay";
import ShiftIcon from "./ShiftIcon";
import ShiftRotaModal from "./ShiftRotaModal";

// Re-renders every minute so the status line changes when a shift starts or ends
function useNow(intervalMs = 60 * 1000): Date {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), intervalMs);
    return () => clearInterval(timer);
  }, [intervalMs]);
  return now;
}

export default function ShiftsCard() {
  const { data, isLoading, refetch } = useShiftSchedule();
  const now = useNow();
  const [rotaOpen, setRotaOpen] = useState(false);
  // A new key each time the rota opens, so it starts again on this month and today
  const [rotaKey, setRotaKey] = useState(0);

  // After midnight the list would still start with yesterday, so fetch the new week straight away
  const todayKey = toDateKey(now);
  const firstDay = data?.days[0]?.date;
  useEffect(() => {
    if (firstDay && firstDay !== todayKey) void refetch();
  }, [firstDay, todayKey, refetch]);

  // Hidden unless a shift calendar link is set up
  if (isLoading || !data?.enabled) return null;

  const title = data.title ?? "Shifts";
  const status = data.error ? null : shiftStatus(data, now);
  const rows = data.error ? [] : weekRows(data.days);

  return (
    <Card title={`🗓️ ${title}`}>
      {!status ? (
        <p className="text-sm text-text-muted">
          Couldn't load the shift calendar. Trying again shortly.
        </p>
      ) : (
        <>
          <div
            className={`flex items-center gap-3 rounded-xl px-3 py-3 ${
              status.atWork ? "bg-primary/10" : "bg-background"
            }`}
          >
            <span className="shrink-0">
              <ShiftIcon kind={status.icon} size={26} />
            </span>
            <p className="text-lg leading-snug">
              <span className={`font-semibold ${status.atWork ? "text-primary" : "text-text"}`}>
                {status.lead}
              </span>
              {status.detail && <span className="text-text-muted"> · {status.detail}</span>}
            </p>
          </div>

          {/* No column gap, so the dividers between rows run the full width; cells pad instead.
              Phones get three columns with the times under the label; wider screens get a times column. */}
          <div className="grid grid-cols-[auto_auto_1fr] sm:grid-cols-[auto_auto_1fr_auto] items-stretch mt-2">
            {rows.map((row, index) => {
              const cell = `flex items-center py-2.5 ${index > 0 ? "border-t border-divider" : ""}`;
              const times = row.shift ? timeRange12(row.shift) : "";
              return (
                <Fragment key={row.key}>
                  <span className={`${cell} pr-4 text-base text-text whitespace-nowrap`}>{row.dateLabel}</span>
                  <span className={`${cell} pr-3`}>
                    <ShiftIcon kind={row.shift?.kind ?? "off"} />
                  </span>
                  <span className={`${cell} flex-col !items-start justify-center sm:pr-3`}>
                    <span className={`text-base ${row.shift ? "font-semibold text-text" : "text-text-faint"}`}>
                      {row.shift ? plainLabel(row.shift) : "Off"}
                    </span>
                    {times && <span className="sm:hidden text-sm text-text-muted">{times}</span>}
                  </span>
                  <span className={`${cell} hidden sm:flex justify-end text-base text-text-muted whitespace-nowrap`}>
                    {times}
                  </span>
                </Fragment>
              );
            })}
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
            onClick={() => {
              setRotaKey((key) => key + 1);
              setRotaOpen(true);
            }}
            className="mt-3 w-full min-h-[44px] flex items-center gap-2.5 rounded-xl border border-border bg-surface-dim px-3 py-1.5 text-left"
          >
            <CalendarIcon size={18} className="text-primary shrink-0" />
            <span className="flex-1 text-sm font-semibold text-text">See full rota</span>
            <ChevronRightIcon size={18} className="text-text-faint shrink-0" />
          </motion.button>
        </>
      )}

      <ShiftRotaModal key={rotaKey} open={rotaOpen} onClose={() => setRotaOpen(false)} title={title} />
    </Card>
  );
}
