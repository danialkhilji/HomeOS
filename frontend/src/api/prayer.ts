import apiClient from "./client";
import type { CalculationMethod, PrayerSettings, PrayerTimes } from "../types";

export async function fetchPrayerTimes(): Promise<PrayerTimes> {
  const response = await apiClient.get<PrayerTimes>("/prayer-times");
  return response.data;
}

export async function fetchPrayerSettings(): Promise<PrayerSettings> {
  const response = await apiClient.get<PrayerSettings>("/prayer-times/settings");
  return response.data;
}

export async function updatePrayerSettings(data: PrayerSettings): Promise<PrayerSettings> {
  const response = await apiClient.put<PrayerSettings>("/prayer-times/settings", data);
  return response.data;
}

export async function fetchCalculationMethods(): Promise<CalculationMethod[]> {
  const response = await apiClient.get<CalculationMethod[]>("/prayer-times/methods");
  return response.data;
}
