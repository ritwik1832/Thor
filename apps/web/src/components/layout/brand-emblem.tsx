import { cn } from "@/lib/utils";

/**
 * Original geometric civic-beacon emblem for THOR SOLUTIONS.
 * Depicts an angular shield ring (360° governance) enclosing a voice-wave pulse.
 * Contains no copyrighted logos or character artwork.
 */
export function BrandEmblem({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 40 40"
      fill="none"
      aria-hidden="true"
      className={cn("h-10 w-10 shrink-0", className)}
    >
      <defs>
        <linearGradient id="pv-ring" x1="0" y1="0" x2="40" y2="40" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#38bdf8" />
          <stop offset="55%" stopColor="#0284c7" />
          <stop offset="100%" stopColor="#f5c451" />
        </linearGradient>
      </defs>
      <polygon
        points="20,2 35,10 35,30 20,38 5,30 5,10"
        fill="#0b1832"
        stroke="url(#pv-ring)"
        strokeWidth="2.2"
      />
      <polygon
        points="20,7 30,13 30,27 20,33 10,27 10,13"
        fill="none"
        stroke="#38bdf8"
        strokeOpacity="0.35"
        strokeWidth="1"
      />
      {/* Stylized voice-signal spark inside the civic hexagon */}
      <path
        d="M12.5 20h2.5l2-5 3 10 2.5-7 2 2h3"
        stroke="#f5c451"
        strokeWidth="2.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
