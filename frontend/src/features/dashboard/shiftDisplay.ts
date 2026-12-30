import type { Shift, ShiftKind, ShiftSchedule } from "../../types";
import { parseLocalDate } from "./binDates";

// Chip colours per kind of shift, from the theme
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
  early: "Early",
  day: "Day",
  late: "Late",
  night: "Night",
  leave: "Leave",
  other: "Other",
};

export const KIND_ORDER: ShiftKind[] = ["early", "day", "late", "night", "leave", "other"];

function toMinutes(time: string): number {
  const [hours = 0, minutes = 0] = time.split(":").map(Number);
  return hours * 60 + minutes;
}

function compactTime(time: string, isEnd: boolean): string {
  const [hours = 0, minutes = 0] = time.split(":").map(Number);
  // A shift ending at midnight reads as 24, as on most rotas
  const hour = isEnd && hours === 0 && minutes === 0 ? 24 : hours;
  return minutes === 0 ? String(hour) : `${hour}:${String(minutes).padStart(2, "0")}`;
}

// Short times for the week strip: "8–16", "22–8:30", "16–24"
export function compactTimes(shift: Shift): string {
  if (shift.all_day || !shift.start_time || !shift.end_time) return "All day";
  return `${compactTime(shift.start_time, false)}–${compactTime(shift.end_time, true)}`;
}

// Full times for details: "08:00–16:00" or "22:00 → 08:30 next day"
export function fullTimes(shift: Shift): string {
  if (shift.all_day || !shift.start_time || !shift.end_time) return "All day";
  if (shift.ends_next_day) return `${shift.start_time} → ${shift.end_time} next day`;
  return `${shift.start_time}–${shift.end_time}`;
}

export function weekdayShort(date: string): string {
  return parseLocalDate(date).toLocaleDateString("en-GB", { weekday: "short" });
}

export interface ShiftStatus {
  lead: string;
  detail: string;
  atWork: boolean;
}

/**
 * One-line summary for the card, worked out from the device clock so it changes on time,
 * e.g. "At work now · Late 1 shift until 20:00" or "Off today · next shift Thu at 10:00".
 */
export function shiftStatus(schedule: ShiftSchedule, now: Date): ShiftStatus {
  const nowMinutes = now.getHours() * 60 + now.getMinutes();

  // A night shift from yesterday that hasn't finished yet
  const ongoing = schedule.ongoing;
  if (ongoing?.end_time && nowMinutes < toMinutes(ongoing.end_time)) {
    return { lead: "At work now", detail: `${ongoing.title} until ${ongoing.end_time}`, atWork: true };
  }

  const today = schedule.days[0]?.shifts ?? [];
  for (const shift of today) {
    if (shift.kind === "leave") {
      return { lead: "On leave today", detail: shift.title, atWork: false };
    }
    if (shift.all_day || !shift.start_time || !shift.end_time) {
      return { lead: "Today", detail: shift.title, atWork: false };
    }
    const start = toMinutes(shift.start_time);
    let end = toMinutes(shift.end_time);
    if (shift.ends_next_day || end === 0) end += 24 * 60; // runs past midnight
    if (nowMinutes < start) {
      return {
        lead: "Working today",
        detail: `${shift.title}, ${shift.start_time}–${shift.end_time}`,
        atWork: false,
      };
    }
    if (nowMinutes < end) {
      return { lead: "At work now", detail: `${shift.title} until ${shift.end_time}`, atWork: true };
    }
  }

  const lead = today.length > 0 ? "Finished for today" : "Off today";
  for (let index = 1; index < schedule.days.length; index++) {
    const day = schedule.days[index];
    const next = day?.shifts[0];
    if (!day || !next) continue;
    const when = index === 1 ? "tomorrow" : weekdayShort(day.date);
    let detail = `next shift ${when} at ${next.start_time}`;
    if (next.kind === "leave") detail = `on leave ${when}`;
    else if (next.all_day || !next.start_time) detail = `next: ${next.title} ${when}`;
    return { lead, detail, atWork: false };
  }
  return { lead, detail: "no more shifts this week", atWork: false };
}
