import type { Shift, ShiftDay, ShiftKind, ShiftSchedule } from "../../types";
import { formatShortDate, parseLocalDate } from "./binDates";

// Chip colours per kind of shift, from the theme (used in the full rota calendar)
export const KIND_STYLES: Record<ShiftKind, string> = {
  early: "bg-warning text-white",
  day: "bg-primary-light text-text",
  late: "bg-primary text-white",
  night: "bg-nav text-white",
  leave: "bg-success text-white",
  // Outlined rather than filled, so it doesn't look like the pale "day" chips
  other: "bg-surface text-text-muted ring-1 ring-inset ring-text-faint",
};

export const KIND_LABELS: Record<ShiftKind, string> = {
  early: "Morning",
  day: "Day",
  late: "Evening",
  night: "Night",
  leave: "Leave",
  other: "Other",
};

export const KIND_ORDER: ShiftKind[] = ["early", "day", "late", "night", "leave", "other"];

const PLAIN_LABELS: Record<Exclude<ShiftKind, "other">, string> = {
  early: "Morning shift",
  day: "Day shift",
  late: "Evening shift",
  night: "Night shift",
  leave: "Leave",
};

// Plain words instead of rota codes; other shifts keep their own name without filler,
// e.g. "SPA 2 shift" -> "SPA"
export function plainLabel(shift: Shift): string {
  if (shift.kind !== "other") return PLAIN_LABELS[shift.kind];
  const words = shift.title.split(/\s+/).filter((word) => word && !/^(shift|duty|\d+)$/i.test(word));
  return words.join(" ") || "Shift";
}

function toMinutes(time: string): number {
  const [hours = 0, minutes = 0] = time.split(":").map(Number);
  return hours * 60 + minutes;
}

// 12-hour times like the prayer times: "10am", "8:30am", "4pm", "midnight"
export function time12(time: string, isEnd = false): string {
  const [hours = 0, minutes = 0] = time.split(":").map(Number);
  if (hours === 0 && minutes === 0) return isEnd ? "midnight" : "12am";
  const suffix = hours < 12 ? "am" : "pm";
  const hour = hours % 12 || 12;
  return minutes === 0 ? `${hour}${suffix}` : `${hour}:${String(minutes).padStart(2, "0")}${suffix}`;
}

// "10am – 6pm", "4pm – midnight", "10pm – 8:30am"
export function timeRange12(shift: Shift): string {
  if (shift.all_day || !shift.start_time || !shift.end_time) return "All day";
  return `${time12(shift.start_time)} – ${time12(shift.end_time, true)}`;
}

export function weekdayShort(date: string): string {
  return parseLocalDate(date).toLocaleDateString("en-GB", { weekday: "short" });
}

export interface WeekRow {
  key: string;
  // Empty on the second shift of the same day
  dateLabel: string;
  // null for a day off
  shift: Shift | null;
}

// The days after today as list rows: one row per day, even when several days off are in a row
export function weekRows(days: ShiftDay[]): WeekRow[] {
  const rows: WeekRow[] = [];
  for (const day of days.slice(1)) {
    if (day.shifts.length === 0) {
      rows.push({ key: day.date, dateLabel: formatShortDate(day.date), shift: null });
      continue;
    }
    day.shifts.forEach((shift, index) => {
      rows.push({
        key: `${day.date}-${index}`,
        dateLabel: index === 0 ? formatShortDate(day.date) : "",
        shift,
      });
    });
  }
  return rows;
}

export interface ShiftStatus {
  // Kind of shift for the icon, or "off" for the house
  icon: ShiftKind | "off";
  lead: string;
  detail: string;
  atWork: boolean;
}

/**
 * Today in one friendly line, worked out from the device clock so it changes on time, e.g.
 * "At work · home around 8pm", "Working tonight from 10pm", "Home today · next shift tomorrow at 10am".
 */
export function shiftStatus(schedule: ShiftSchedule, now: Date): ShiftStatus {
  const nowMinutes = now.getHours() * 60 + now.getMinutes();

  // A night shift from yesterday that hasn't finished yet
  const ongoing = schedule.ongoing;
  if (ongoing?.end_time && nowMinutes < toMinutes(ongoing.end_time)) {
    return { icon: ongoing.kind, lead: "At work", detail: `home around ${time12(ongoing.end_time, true)}`, atWork: true };
  }

  const today = schedule.days[0]?.shifts ?? [];
  // Timed shifts come first, so an all-day entry such as "On call" doesn't hide a shift that's on now
  for (const shift of today) {
    if (shift.kind === "leave" || shift.all_day || !shift.start_time || !shift.end_time) continue;
    const start = toMinutes(shift.start_time);
    let end = toMinutes(shift.end_time);
    if (shift.ends_next_day || end === 0) end += 24 * 60; // runs past midnight
    if (nowMinutes < start) {
      const tonight = shift.kind === "night" || start >= 17 * 60;
      return tonight
        ? { icon: shift.kind, lead: "Working tonight", detail: `from ${time12(shift.start_time)}`, atWork: false }
        : { icon: shift.kind, lead: "Working today", detail: timeRange12(shift), atWork: false };
    }
    if (nowMinutes < end) {
      return { icon: shift.kind, lead: "At work", detail: `home around ${time12(shift.end_time, true)}`, atWork: true };
    }
  }

  if (today.some((shift) => shift.kind === "leave")) {
    return { icon: "leave", lead: "On leave today", detail: "", atWork: false };
  }
  const allDay = today.find((shift) => shift.all_day || !shift.start_time || !shift.end_time);
  if (allDay) {
    return { icon: allDay.kind, lead: "Today", detail: plainLabel(allDay), atWork: false };
  }

  const lead = today.length > 0 ? "Home now" : "Home today";
  for (let index = 1; index < schedule.days.length; index++) {
    const day = schedule.days[index];
    const next = day?.shifts[0];
    if (!day || !next) continue;
    const when = index === 1 ? "tomorrow" : weekdayShort(day.date);
    let detail = `next shift ${when} at ${time12(next.start_time ?? "")}`;
    if (next.kind === "leave") detail = `on leave ${when}`;
    else if (next.all_day || !next.start_time) detail = `${plainLabel(next)} ${when}`;
    return { icon: "off", lead, detail, atWork: false };
  }
  return { icon: "off", lead, detail: "no shifts this week", atWork: false };
}
