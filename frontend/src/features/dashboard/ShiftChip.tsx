import { KIND_STYLES } from "./shiftDisplay";
import type { Shift } from "../../types";

// Coloured label for a shift, e.g. "L1" for "Late 1 shift"
export default function ShiftChip({ shift, small = false }: { shift: Shift; small?: boolean }) {
  return (
    <span
      title={shift.title}
      className={`inline-flex items-center justify-center rounded-md font-semibold ${
        small ? "px-1 text-[10px] leading-4" : "min-w-8 h-6 px-1.5 text-xs"
      } ${KIND_STYLES[shift.kind]}`}
    >
      {shift.short}
    </span>
  );
}
