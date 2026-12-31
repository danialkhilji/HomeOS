export interface Member {
  id: number;
  name: string;
  colour: string;
  avatar_url: string | null;
  created_at: string;
}

export interface MemberSummary {
  id: number;
  name: string;
  colour: string;
  avatar_url: string | null;
}

export interface Task {
  id: number;
  title: string;
  assigned_to: number | null;
  is_completed: boolean;
  completed_at: string | null;
  reminder_at: string | null;
  recurrence: string;
  created_at: string;
  member: MemberSummary | null;
}

export interface Store {
  id: number;
  name: string;
  colour: string;
  created_at: string;
}

export interface StoreSummary {
  id: number;
  name: string;
  colour: string;
}

export interface ShoppingItem {
  id: number;
  name: string;
  is_purchased: boolean;
  purchased_at: string | null;
  store_id: number | null;
  created_at: string;
  store: StoreSummary | null;
}

export interface QuickAddItem {
  id: number;
  name: string;
  emoji: string;
  sort_order: number;
}

export interface Note {
  id: number;
  content: string;
  author_id: number | null;
  created_at: string;
  author: MemberSummary | null;
}

export interface Birthday {
  id: number;
  name: string;
  month: number;
  day: number;
  created_at: string;
}

export interface UpcomingBirthday {
  id: number;
  name: string;
  month: number;
  day: number;
  days_until: number;
}

export interface CalendarDateResponse {
  date: string;
  tasks: Task[];
  birthdays: Birthday[];
}

export interface Weather {
  temperature: number;
  condition: string;
  icon: string;
  wind_speed: number;
  feels_like: number;
  rain_chance: number;
  temp_high: number;
  temp_low: number;
  is_day: boolean;
}

export interface PrayerTime {
  name: string;
  time: string;
}

export interface PrayerTimes {
  prayers: PrayerTime[];
  current_prayer: string | null;
  hijri_date: string | null;
  method_name: string | null;
}

export interface PrayerSettings {
  // null = Auto, the nearest calculation authority for the location
  method: number | null;
  // 0 = Standard (Shafi, Maliki, Hanbali), 1 = Hanafi
  school: 0 | 1;
  fajr_offset: number;
  dhuhr_offset: number;
  asr_offset: number;
  maghrib_offset: number;
  isha_offset: number;
}

export interface CalculationMethod {
  id: number;
  name: string;
}

export type BinIconType = "general" | "garden" | "recycling" | "paper" | "food";

export type BinScheduleType = "weekly" | "week_a" | "week_b";

export interface Bin {
  id: number;
  name: string;
  colour: string;
  icon: BinIconType;
  schedule: BinScheduleType;
  put_out_date: string | null;
  created_at: string;
}

export interface BinSummary {
  id: number;
  name: string;
  colour: string;
  icon: BinIconType;
  schedule: BinScheduleType;
  put_out: boolean;
}

export interface BinSettings {
  collection_weekday: number;
  week_a_date: string;
}

export interface BinCollection {
  date: string;
  days_until: number;
  week_label: "A" | "B";
  bins: BinSummary[];
}

export interface BinScheduleResponse {
  alternating: boolean;
  collections: BinCollection[];
}

// Worked out from the shift name on the server, for colours
export type ShiftKind = "early" | "day" | "late" | "night" | "leave" | "other";

export interface Shift {
  title: string;
  // Local times as HH:MM; null for all-day entries
  start_time: string | null;
  end_time: string | null;
  all_day: boolean;
  ends_next_day: boolean;
  kind: ShiftKind;
  // Up to 4 characters for chips, e.g. "Late 1 shift" -> "L1"
  short: string;
}

export interface ShiftDay {
  date: string;
  shifts: Shift[];
}

export interface ShiftSchedule {
  enabled: boolean;
  title: string | null;
  // Today first, then the following days
  days: ShiftDay[];
  // A shift that started before today and is still running
  ongoing: Shift | null;
  updated_at: string | null;
  stale: boolean;
  error: boolean;
}

export interface ShiftRota {
  enabled: boolean;
  title: string | null;
  // First day covered (start of this month) and last day with a published shift
  start: string | null;
  end: string | null;
  // Only days that have shifts, in date order
  days: ShiftDay[];
  // The Saturday of the next weekend with no shifts
  next_weekend_off: string | null;
  next_leave: string | null;
  updated_at: string | null;
  stale: boolean;
  error: boolean;
}
