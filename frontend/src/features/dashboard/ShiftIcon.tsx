import { HomeIcon } from "../../components";
import { MoonIcon, RisingSunIcon, SunIcon, SunsetIcon } from "./skyIcons";
import type { ShiftKind } from "../../types";

const LEAVE = "#55A85C";
const OTHER = "#B9783E";

function SuitcaseIcon({ size }: { size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <path d="M9 7V5.5A1.5 1.5 0 0 1 10.5 4h3A1.5 1.5 0 0 1 15 5.5V7" stroke={LEAVE} strokeWidth={2} />
      <rect x="3.5" y="7" width="17" height="12.5" rx="2.5" fill={LEAVE} />
      <line x1="3.5" y1="12" x2="20.5" y2="12" stroke="#FFF8ED" strokeWidth={1.5} />
    </svg>
  );
}

function ClipboardIcon({ size }: { size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={OTHER} strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
      <rect x="5" y="4.5" width="14" height="16.5" rx="2" />
      <rect x="9" y="3" width="6" height="3.5" rx="1" fill="#FFF8ED" />
      <line x1="8.5" y1="11" x2="15.5" y2="11" />
      <line x1="8.5" y1="15" x2="13.5" y2="15" />
    </svg>
  );
}

// Morning, day, evening and night use the prayer bar's sun and moon icons; a house means off
export default function ShiftIcon({ kind, size = 22 }: { kind: ShiftKind | "off"; size?: number }) {
  switch (kind) {
    case "early":
      return <RisingSunIcon size={size} />;
    case "day":
      return <SunIcon size={size} />;
    case "late":
      return <SunsetIcon size={size} />;
    case "night":
      return <MoonIcon size={size} />;
    case "leave":
      return <SuitcaseIcon size={size} />;
    case "other":
      return <ClipboardIcon size={size} />;
    default:
      return <HomeIcon size={size} className="text-text-faint" />;
  }
}
