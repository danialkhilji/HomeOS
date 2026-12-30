import apiClient from "./client";
import type { ShiftRota, ShiftSchedule } from "../types";

// refresh=true asks the server to fetch the calendar again now (used by pull-to-refresh)
export async function fetchShiftSchedule(refresh = false): Promise<ShiftSchedule> {
  const response = await apiClient.get<ShiftSchedule>("/shifts", {
    params: refresh ? { refresh: true } : undefined,
  });
  return response.data;
}

export async function fetchShiftRota(): Promise<ShiftRota> {
  const response = await apiClient.get<ShiftRota>("/shifts/rota");
  return response.data;
}
