import { useCallback, useEffect, useRef, useState } from "react";
import { motion } from "framer-motion";
import { INPUT_STYLE, TAP_SPRING } from "../../constants";
import { Card } from "../../components";
import {
  usePrayerTimes,
  usePrayerSettings,
  useCalculationMethods,
  useUpdatePrayerSettings,
} from "../../hooks/usePrayerTimes";
import type { PrayerSettings } from "../../types";

type OffsetKey = "fajr_offset" | "dhuhr_offset" | "asr_offset" | "maghrib_offset" | "isha_offset";

const OFFSETS: { key: OffsetKey; name: string }[] = [
  { key: "fajr_offset", name: "Fajr" },
  { key: "dhuhr_offset", name: "Dhuhr" },
  { key: "asr_offset", name: "Asr" },
  { key: "maghrib_offset", name: "Maghrib" },
  { key: "isha_offset", name: "Isha" },
];

const SCHOOLS: { value: PrayerSettings["school"]; label: string }[] = [
  { value: 0, label: "Standard" },
  { value: 1, label: "Hanafi" },
];

// Same limit as the backend
const MAX_OFFSET = 60;
// Wait for a pause in stepper taps before saving, so +24 is one request instead of 24
const SAVE_DELAY_MS = 600;

function formatOffset(minutes: number): string {
  if (minutes > 0) return `+${minutes}`;
  if (minutes < 0) return `−${-minutes}`;
  return "0";
}

interface StepButtonProps {
  label: string;
  disabled: boolean;
  onStep: () => void;
  children: React.ReactNode;
}

// Holding a stepper button repeats the step: after a short pause, then every HOLD_REPEAT_MS
const HOLD_DELAY_MS = 400;
const HOLD_REPEAT_MS = 100;

function StepButton({ label, disabled, onStep, children }: StepButtonProps) {
  // The latest onStep, so each repeat steps from the value just shown
  const onStepRef = useRef(onStep);
  useEffect(() => {
    onStepRef.current = onStep;
  });

  const delayTimer = useRef<number | undefined>(undefined);
  const repeatTimer = useRef<number | undefined>(undefined);
  // Set once a hold has repeated, so the click that ends it doesn't add one more step
  const repeated = useRef(false);

  const stop = useCallback(() => {
    window.clearTimeout(delayTimer.current);
    window.clearInterval(repeatTimer.current);
    delayTimer.current = undefined;
    repeatTimer.current = undefined;
  }, []);

  // Stop at the limit, and when the card goes away mid-hold
  useEffect(() => {
    if (disabled) stop();
  }, [disabled, stop]);
  useEffect(() => stop, [stop]);

  const start = (e: React.PointerEvent) => {
    if (e.button !== 0) return;
    stop();
    repeated.current = false;
    delayTimer.current = window.setTimeout(() => {
      repeatTimer.current = window.setInterval(() => {
        repeated.current = true;
        onStepRef.current();
      }, HOLD_REPEAT_MS);
    }, HOLD_DELAY_MS);
  };

  const click = () => {
    if (repeated.current) {
      repeated.current = false;
      return;
    }
    onStepRef.current();
  };

  return (
    <motion.button
      type="button"
      whileTap={{ scale: 0.9 }}
      transition={TAP_SPRING}
      onClick={click}
      onPointerDown={start}
      onPointerUp={stop}
      onPointerLeave={() => {
        // No click follows once the pointer leaves, so don't hold back the next one
        stop();
        repeated.current = false;
      }}
      onPointerCancel={stop}
      onContextMenu={(e) => e.preventDefault()}
      disabled={disabled}
      aria-label={label}
      className="w-12 h-12 rounded-xl border border-border text-xl text-text select-none disabled:opacity-40"
    >
      {children}
    </motion.button>
  );
}

export default function PrayerSettingsCard() {
  const { data: saved } = usePrayerSettings();
  const { data: methods = [] } = useCalculationMethods();
  const { data: prayerTimes } = usePrayerTimes();
  const { mutate: saveSettings, isError } = useUpdatePrayerSettings();

  // Local copy so taps show instantly while saves are batched
  const [draft, setDraft] = useState<PrayerSettings | null>(null);
  const pending = useRef<PrayerSettings | null>(null);
  const timer = useRef<number | undefined>(undefined);

  const flush = useCallback(() => {
    window.clearTimeout(timer.current);
    if (pending.current === null) return;
    saveSettings(pending.current, { onError: () => setDraft(null) });
    pending.current = null;
  }, [saveSettings]);

  // Save anything still waiting when leaving the page
  useEffect(() => flush, [flush]);

  const settings = draft ?? saved;
  if (!settings) return null;

  const change = (update: Partial<PrayerSettings>, delay = 0) => {
    const next = { ...settings, ...update };
    setDraft(next);
    pending.current = next;
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(flush, delay);
  };

  const setOffset = (key: OffsetKey, value: number) => {
    const update: Partial<PrayerSettings> = {};
    update[key] = Math.max(-MAX_OFFSET, Math.min(MAX_OFFSET, value));
    change(update, SAVE_DELAY_MS);
  };

  return (
    <Card title="Prayer Times">
      <div className="space-y-5">
        <div>
          <label htmlFor="prayer-method" className="block text-sm font-medium mb-2 text-text-muted">
            Calculation method
          </label>
          <select
            id="prayer-method"
            value={settings.method ?? ""}
            onChange={(e) => change({ method: e.target.value === "" ? null : Number(e.target.value) })}
            className={INPUT_STYLE}
          >
            <option value="">Auto (nearest authority)</option>
            {methods.map((method) => (
              <option key={method.id} value={method.id}>{method.name}</option>
            ))}
          </select>
          {settings.method === null && prayerTimes?.method_name && (
            <p className="text-sm text-text-muted mt-2">Using {prayerTimes.method_name}</p>
          )}
        </div>

        <div>
          <span className="block text-sm font-medium mb-2 text-text-muted">Asr calculation</span>
          <div className="flex gap-2">
            {SCHOOLS.map(({ value, label }) => {
              const selected = settings.school === value;
              return (
                <motion.button
                  key={value}
                  type="button"
                  whileTap={{ scale: 0.95 }}
                  transition={TAP_SPRING}
                  onClick={() => change({ school: value })}
                  aria-pressed={selected}
                  className={`flex-1 min-h-[48px] rounded-xl border text-base transition-colors ${
                    selected
                      ? "border-primary bg-primary text-white font-semibold"
                      : "border-border text-text-muted"
                  }`}
                >
                  {label}
                </motion.button>
              );
            })}
          </div>
          <p className="text-sm text-text-muted mt-2">
            Hanafi gives a later Asr time. Standard is used by Shafi, Maliki and Hanbali.
          </p>
        </div>

        <div>
          <span className="block text-sm font-medium mb-2 text-text-muted">Adjust times (minutes)</span>
          <div className="space-y-2">
            {OFFSETS.map(({ key, name }) => {
              const value = settings[key];
              return (
                <div key={key} className="flex items-center justify-between">
                  <span className="text-lg">{name}</span>
                  <div className="flex items-center gap-2">
                    <StepButton
                      label={`${name} one minute earlier`}
                      disabled={value <= -MAX_OFFSET}
                      onStep={() => setOffset(key, value - 1)}
                    >
                      −
                    </StepButton>
                    <span className="w-12 text-center text-lg tabular-nums">{formatOffset(value)}</span>
                    <StepButton
                      label={`${name} one minute later`}
                      disabled={value >= MAX_OFFSET}
                      onStep={() => setOffset(key, value + 1)}
                    >
                      +
                    </StepButton>
                  </div>
                </div>
              );
            })}
          </div>
          <p className="text-sm text-text-muted mt-2">
            Use these to match your local mosque's timetable.
          </p>
        </div>

        {isError && (
          <p className="text-sm text-danger">Couldn't save prayer settings. Please try again.</p>
        )}
      </div>
    </Card>
  );
}
