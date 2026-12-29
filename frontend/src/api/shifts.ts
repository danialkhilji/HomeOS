import apiClient from "./client";
import type { ShiftSchedule } from "../types";

export async function fetchShiftSchedule(): Promise<ShiftSchedule> {
  const response = await apiClient.get<ShiftSchedule>("/shifts");
  return response.data;
}
