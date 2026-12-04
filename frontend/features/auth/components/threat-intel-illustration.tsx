"use client";

import { cn } from "@/lib/utils";

export function ThreatIntelIllustration({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 400 400"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={cn("h-full w-full", className)}
    >
      {/* Background grid pattern */}
      <defs>
        <pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse">
          <path
            d="M 20 0 L 0 0 0 20"
            fill="none"
            stroke="currentColor"
            strokeOpacity="0.05"
            strokeWidth="0.5"
          />
        </pattern>
        <linearGradient id="shieldGradient" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="var(--primary)" stopOpacity="0.9" />
          <stop offset="100%" stopColor="var(--primary)" stopOpacity="0.6" />
        </linearGradient>
        <linearGradient id="glowGradient" x1="50%" y1="0%" x2="50%" y2="100%">
          <stop offset="0%" stopColor="var(--primary)" stopOpacity="0.3" />
          <stop offset="100%" stopColor="var(--primary)" stopOpacity="0" />
        </linearGradient>
      </defs>

      <rect width="400" height="400" fill="url(#grid)" />

      {/* Outer glow ring */}
      <circle
        cx="200"
        cy="200"
        r="140"
        fill="none"
        stroke="url(#glowGradient)"
        strokeWidth="40"
        opacity="0.3"
      />

      {/* Circular orbit paths */}
      <circle
        cx="200"
        cy="200"
        r="120"
        fill="none"
        stroke="currentColor"
        strokeOpacity="0.1"
        strokeWidth="1"
        strokeDasharray="4 4"
      />
      <circle
        cx="200"
        cy="200"
        r="90"
        fill="none"
        stroke="currentColor"
        strokeOpacity="0.08"
        strokeWidth="1"
        strokeDasharray="4 4"
      />
      <circle
        cx="200"
        cy="200"
        r="60"
        fill="none"
        stroke="currentColor"
        strokeOpacity="0.06"
        strokeWidth="1"
      />

      {/* Orbiting threat indicators */}
      <g
        className="animate-[spin_20s_linear_infinite]"
        style={{ transformOrigin: "200px 200px" }}
      >
        <circle cx="200" cy="80" r="6" fill="var(--primary)" opacity="0.8" />
        <circle
          cx="320"
          cy="200"
          r="5"
          fill="var(--destructive)"
          opacity="0.6"
        />
        <circle cx="200" cy="320" r="4" fill="var(--chart-2)" opacity="0.7" />
        <circle cx="80" cy="200" r="5" fill="var(--primary)" opacity="0.5" />
      </g>

      {/* Central shield */}
      <g transform="translate(200, 200)">
        {/* Shield background glow */}
        <ellipse
          cx="0"
          cy="0"
          rx="55"
          ry="65"
          fill="var(--primary)"
          opacity="0.1"
        />

        {/* Shield shape */}
        <path
          d="M0 -50 L40 -35 L40 10 C40 35 20 55 0 65 C-20 55 -40 35 -40 10 L-40 -35 Z"
          fill="url(#shieldGradient)"
          stroke="var(--primary)"
          strokeWidth="2"
          strokeOpacity="0.8"
        />

        {/* Shield inner highlight */}
        <path
          d="M0 -40 L30 -28 L30 8 C30 28 15 45 0 52 C-15 45 -30 28 -30 8 L-30 -28 Z"
          fill="none"
          stroke="white"
          strokeWidth="1"
          strokeOpacity="0.3"
        />

        {/* Checkmark inside shield */}
        <path
          d="M-15 5 L-5 15 L18 -10"
          fill="none"
          stroke="white"
          strokeWidth="4"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </g>

      {/* Connection lines from threats to shield */}
      <g
        stroke="var(--primary)"
        strokeOpacity="0.15"
        strokeWidth="1"
        strokeDasharray="3 3"
      >
        <line x1="200" y1="90" x2="200" y2="150" />
        <line x1="310" y1="200" x2="250" y2="200" />
        <line x1="200" y1="310" x2="200" y2="265" />
        <line x1="90" y1="200" x2="150" y2="200" />
      </g>

      {/* Data flow particles */}
      <g fill="var(--primary)" opacity="0.4">
        <circle cx="200" cy="115" r="2">
          <animate
            attributeName="cy"
            values="115;140;115"
            dur="2s"
            repeatCount="indefinite"
          />
          <animate
            attributeName="opacity"
            values="0.6;0.2;0.6"
            dur="2s"
            repeatCount="indefinite"
          />
        </circle>
        <circle cx="280" cy="200" r="2">
          <animate
            attributeName="cx"
            values="280;255;280"
            dur="2.5s"
            repeatCount="indefinite"
          />
          <animate
            attributeName="opacity"
            values="0.5;0.2;0.5"
            dur="2.5s"
            repeatCount="indefinite"
          />
        </circle>
        <circle cx="200" cy="285" r="2">
          <animate
            attributeName="cy"
            values="285;260;285"
            dur="2.2s"
            repeatCount="indefinite"
          />
          <animate
            attributeName="opacity"
            values="0.4;0.1;0.4"
            dur="2.2s"
            repeatCount="indefinite"
          />
        </circle>
        <circle cx="120" cy="200" r="2">
          <animate
            attributeName="cx"
            values="120;145;120"
            dur="1.8s"
            repeatCount="indefinite"
          />
          <animate
            attributeName="opacity"
            values="0.5;0.2;0.5"
            dur="1.8s"
            repeatCount="indefinite"
          />
        </circle>
      </g>

      {/* Corner threat badges */}
      <g transform="translate(50, 50)">
        <rect
          x="0"
          y="0"
          width="40"
          height="20"
          rx="4"
          fill="var(--destructive)"
          opacity="0.1"
        />
        <text
          x="20"
          y="14"
          textAnchor="middle"
          fontSize="10"
          fill="var(--destructive)"
          opacity="0.6"
          fontFamily="var(--font-mono)"
        >
          CVE
        </text>
      </g>
      <g transform="translate(310, 50)">
        <rect
          x="0"
          y="0"
          width="40"
          height="20"
          rx="4"
          fill="var(--chart-2)"
          opacity="0.1"
        />
        <text
          x="20"
          y="14"
          textAnchor="middle"
          fontSize="10"
          fill="var(--chart-2)"
          opacity="0.6"
          fontFamily="var(--font-mono)"
        >
          IOC
        </text>
      </g>
      <g transform="translate(50, 330)">
        <rect
          x="0"
          y="0"
          width="50"
          height="20"
          rx="4"
          fill="var(--primary)"
          opacity="0.1"
        />
        <text
          x="25"
          y="14"
          textAnchor="middle"
          fontSize="10"
          fill="var(--primary)"
          opacity="0.6"
          fontFamily="var(--font-mono)"
        >
          MITRE
        </text>
      </g>
      <g transform="translate(300, 330)">
        <rect
          x="0"
          y="0"
          width="50"
          height="20"
          rx="4"
          fill="var(--chart-1)"
          opacity="0.1"
        />
        <text
          x="25"
          y="14"
          textAnchor="middle"
          fontSize="10"
          fill="var(--chart-1)"
          opacity="0.6"
          fontFamily="var(--font-mono)"
        >
          STIX
        </text>
      </g>

      {/* Hex pattern overlay for tech feel */}
      <g
        stroke="currentColor"
        strokeOpacity="0.03"
        strokeWidth="0.5"
        fill="none"
      >
        <polygon points="340,100 360,115 360,145 340,160 320,145 320,115" />
        <polygon points="60,240 80,255 80,285 60,300 40,285 40,255" />
      </g>
    </svg>
  );
}
