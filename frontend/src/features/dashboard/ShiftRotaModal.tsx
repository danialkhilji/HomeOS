import { useMemo, useRef, useState } from "react";
import { motion } from "framer-motion";
import { Modal, LoadingSpinner, ChevronRightIcon } from "../../components";
import { TAP_SPRING } from "../../constants";
import { useShiftRota } from "../../hooks/useShifts";
import { DAYS, MONTHS, getDaysInMonth, getFirstDayOfMonth } from "../calendar/calendarUtils";
import { addDays, formatShortDate, parseLocalDate, toDateKey } from "./binDates";
import { KIND_LABELS, KIND_ORDER, KIND_STYLES, plainLabel, timeRange12 } from "./shiftDisplay";
import ShiftChip from "./ShiftChip";
import ShiftIcon from "./ShiftIcon";

interface ShiftRotaModalProps {
  open: boolean;
  onClose: () => void;
  title: string;
}

const SWIPE_DISTANCE = 50;

function monthNumber(year: number, month: number): number {
  return year * 12 + month;
}

function longDate(date: string): string {
  return parseLocalDate(date).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
}

export default function ShiftRotaModal({ open, onClose, title }: ShiftRotaModalProps) {
  const { data, isLoading } = useShiftRota(open);
  const today = new Date();
  const todayKey = toDateKey(today);
  const [view, setView] = useState({ year: today.getFullYear(), month: today.getMonth() });
  const [selected, setSelected] = useState(todayKey);
  const touchStartX = useRef<number | null>(null);

  const shiftsByDate = useMemo(
    () => new Map((data?.days ?? []).map((day) => [day.date, day.shifts])),
    [data],
  );
  const kindsInRota = useMemo(
    () => KIND_ORDER.filter((kind) => data?.days.some((day) => day.shifts.some((s) => s.kind === kind))),
    [data],
  );

  // Months can be browsed from this month to the last month with a published shift
  const firstMonth = data?.start ? parseLocalDate(data.start) : today;
  const lastMonth = data?.end ? parseLocalDate(data.end) : firstMonth;
  const viewNumber = monthNumber(view.year, view.month);
  const canGoBack = viewNumber > monthNumber(firstMonth.getFullYear(), firstMonth.getMonth());
  const canGoForward = viewNumber < monthNumber(lastMonth.getFullYear(), lastMonth.getMonth());

  function moveMonth(step: number) {
    if ((step < 0 && !canGoBack) || (step > 0 && !canGoForward)) return;
    setView(({ year, month }) => {
      const target = month + step;
      return { year: year + Math.floor(target / 12), month: ((target % 12) + 12) % 12 };
    });
  }

  const cells = useMemo(() => {
    const blanks: (number | null)[] = Array(getFirstDayOfMonth(view.year, view.month)).fill(null);
    const days = Array.from({ length: getDaysInMonth(view.year, view.month) }, (_, i) => i + 1);
    return [...blanks, ...days];
  }, [view]);

  const selectedShifts = shiftsByDate.get(selected) ?? [];
  const beyondRota = !data?.end || selected > data.end;

  return (
    <Modal open={open} onClose={onClose} title={`${title} · full rota`}>
      {isLoading || !data ? (
        <LoadingSpinner />
      ) : data.error ? (
        <p className="text-sm text-text-muted">Couldn't load the shift calendar. Trying again shortly.</p>
      ) : (
        <div className="space-y-4">
          {(data.next_weekend_off || data.next_leave) && (
            <div className="rounded-xl bg-primary/10 px-3 py-2.5 space-y-1 text-sm text-text">
              {data.next_weekend_off && (
                <p>
                  Next weekend off:{" "}
                  <span className="font-semibold">
                    {formatShortDate(data.next_weekend_off)} – {formatShortDate(toDateKey(addDays(parseLocalDate(data.next_weekend_off), 1)))}
                  </span>
                </p>
              )}
              {data.next_leave && (
                <p>
                  Next leave: <span className="font-semibold">{formatShortDate(data.next_leave)}</span>
                </p>
              )}
            </div>
          )}

          <div>
            <div className="flex items-center justify-between mb-2">
              <motion.button
                type="button"
                whileTap={{ scale: 0.9 }}
                transition={TAP_SPRING}
                onClick={() => moveMonth(-1)}
                disabled={!canGoBack}
                aria-label="Previous month"
                className="w-11 h-11 flex items-center justify-center rounded-xl text-text disabled:opacity-30"
              >
                <ChevronRightIcon size={20} className="rotate-180" />
              </motion.button>
              <h3 className="text-lg font-semibold text-text">
                {MONTHS[view.month]} {view.year}
              </h3>
              <motion.button
                type="button"
                whileTap={{ scale: 0.9 }}
                transition={TAP_SPRING}
                onClick={() => moveMonth(1)}
                disabled={!canGoForward}
                aria-label="Next month"
                className="w-11 h-11 flex items-center justify-center rounded-xl text-text disabled:opacity-30"
              >
                <ChevronRightIcon size={20} />
              </motion.button>
            </div>

            <div
              onTouchStart={(e) => {
                touchStartX.current = e.touches[0]?.clientX ?? null;
              }}
              onTouchEnd={(e) => {
                const endX = e.changedTouches[0]?.clientX;
                if (touchStartX.current !== null && endX !== undefined) {
                  const distance = endX - touchStartX.current;
                  if (Math.abs(distance) > SWIPE_DISTANCE) moveMonth(distance < 0 ? 1 : -1);
                }
                touchStartX.current = null;
              }}
            >
              <div className="grid grid-cols-7 gap-1 text-center">
                {DAYS.map((day) => (
                  <div key={day} className="text-sm font-semibold text-text-muted py-1">
                    {day}
                  </div>
                ))}
              </div>
              <div className="grid grid-cols-7 gap-1 text-center">
                {cells.map((day, index) => {
                  if (day === null) return <div key={`blank-${index}`} />;
                  const key = toDateKey(new Date(view.year, view.month, day));
                  const shifts = shiftsByDate.get(key) ?? [];
                  const isToday = key === todayKey;
                  const isSelected = key === selected;
                  return (
                    <button
                      key={key}
                      type="button"
                      onClick={() => setSelected(key)}
                      className={`flex flex-col items-center gap-0.5 py-1 min-h-[52px] rounded-xl ${
                        isSelected ? "ring-2 ring-primary bg-primary/10" : "active:bg-surface-dim"
                      } ${key < todayKey ? "opacity-50" : ""}`}
                    >
                      <span
                        className={`w-7 h-7 flex items-center justify-center rounded-full text-sm ${
                          isToday ? "bg-primary text-white font-bold" : "text-text"
                        }`}
                      >
                        {day}
                      </span>
                      {shifts[0] && <ShiftChip shift={shifts[0]} small />}
                    </button>
                  );
                })}
              </div>
            </div>

            {kindsInRota.length > 0 && (
              <div className="flex flex-wrap gap-x-3 gap-y-1.5 mt-3">
                {kindsInRota.map((kind) => (
                  <span key={kind} className="flex items-center gap-1.5 text-xs text-text-muted">
                    <span className={`w-3 h-3 rounded-sm ${KIND_STYLES[kind]}`} />
                    {KIND_LABELS[kind]}
                  </span>
                ))}
              </div>
            )}
          </div>

          <div className="pt-3 border-t border-border">
            <h4 className="text-sm font-semibold text-text-muted mb-2">{formatShortDate(selected)}</h4>
            {selectedShifts.length > 0 ? (
              <div className="space-y-3">
                {selectedShifts.map((shift, index) => (
                  <div key={index} className="flex items-center gap-3">
                    <span className="shrink-0">
                      <ShiftIcon kind={shift.kind} />
                    </span>
                    <div className="min-w-0">
                      <p className="text-base font-semibold text-text">{plainLabel(shift)}</p>
                      {/* The rota's own name, e.g. "Twilight 2 shift", for anyone who needs it */}
                      {plainLabel(shift) !== shift.title && (
                        <p className="text-xs text-text-muted">{shift.title}</p>
                      )}
                    </div>
                    <span className="ml-auto text-base text-text-muted whitespace-nowrap">
                      {timeRange12(shift)}
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <div className="flex items-center gap-3">
                <ShiftIcon kind="off" />
                <span className="text-base text-text-faint">{beyondRota ? "Not published yet" : "Off"}</span>
              </div>
            )}
          </div>

          {data.end && (
            <p className="text-xs text-text-faint">Rota published up to {longDate(data.end)}</p>
          )}
          {data.stale && (
            <p className="text-xs text-text-faint">Couldn't update just now, so this is the last saved copy.</p>
          )}
        </div>
      )}
    </Modal>
  );
}
