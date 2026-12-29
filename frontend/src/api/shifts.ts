import apiClient from "./client";
import type { ShiftSchedule } from "../types";

// refresh=true asks the server to fetch the calendar again now (used by pull-to-refresh)
export async function fetchShiftSchedule(refresh = false): Promise<ShiftSchedule> {
  const response = await apiClient.get<ShiftSchedule>("/shifts", {
    params: refresh ? { refresh: true } : undefined,
  });
  return response.data;
}
