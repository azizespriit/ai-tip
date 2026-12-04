/**
 * Centralized Framer Motion animation variants.
 * Import: import { variants, transition, stagger } from "@/lib/motion"
 */

// ── Page-level transitions ────────────────────────────────────────────────

export const pageVariants = {
  initial: { opacity: 0, y: 12 },
  animate: { opacity: 1, y: 0 },
  exit: { opacity: 0, y: -8 },
};

export const pageTransition = {
  duration: 0.28,
  ease: [0.22, 1, 0.36, 1] as [number, number, number, number],
};

// ── Slide directions ──────────────────────────────────────────────────────

export const slideInLeft = {
  initial: { opacity: 0, x: -24 },
  animate: { opacity: 1, x: 0 },
  exit: { opacity: 0, x: -16 },
};

export const slideInRight = {
  initial: { opacity: 0, x: 24 },
  animate: { opacity: 1, x: 0 },
  exit: { opacity: 0, x: 16 },
};

export const slideInUp = {
  initial: { opacity: 0, y: 20 },
  animate: { opacity: 1, y: 0 },
  exit: { opacity: 0, y: -12 },
};

export const slideInDown = {
  initial: { opacity: 0, y: -20 },
  animate: { opacity: 1, y: 0 },
  exit: { opacity: 0, y: 12 },
};

// ── Fade ──────────────────────────────────────────────────────────────────

export const fadeIn = {
  initial: { opacity: 0 },
  animate: { opacity: 1 },
  exit: { opacity: 0 },
};

export const fadeInScale = {
  initial: { opacity: 0, scale: 0.96 },
  animate: { opacity: 1, scale: 1 },
  exit: { opacity: 0, scale: 0.96 },
};

// ── Cards / list items ────────────────────────────────────────────────────

export const cardVariants = {
  initial: { opacity: 0, y: 16, scale: 0.98 },
  animate: { opacity: 1, y: 0, scale: 1 },
  exit: { opacity: 0, y: -8, scale: 0.98 },
  hover: { y: -2, scale: 1.005, transition: { duration: 0.15 } },
};

export const listItemVariants = {
  initial: { opacity: 0, x: -12 },
  animate: { opacity: 1, x: 0 },
  exit: { opacity: 0, x: 8 },
};

export const tableRowVariants = {
  initial: { opacity: 0, y: 6 },
  animate: { opacity: 1, y: 0 },
  exit: { opacity: 0 },
};

// ── Stagger containers ────────────────────────────────────────────────────

export const staggerContainer = {
  animate: {
    transition: {
      staggerChildren: 0.06,
      delayChildren: 0.05,
    },
  },
};

export const staggerContainerFast = {
  animate: {
    transition: {
      staggerChildren: 0.04,
      delayChildren: 0.02,
    },
  },
};

export const staggerContainerSlow = {
  animate: {
    transition: {
      staggerChildren: 0.1,
      delayChildren: 0.1,
    },
  },
};

// ── Badge / chip pop-in ───────────────────────────────────────────────────

export const badgeVariants = {
  initial: { opacity: 0, scale: 0.7 },
  animate: { opacity: 1, scale: 1, transition: { type: "spring" as const, stiffness: 400, damping: 20 } },
  exit: { opacity: 0, scale: 0.7 },
};

// ── Panel slide ───────────────────────────────────────────────────────────

export const panelSlideRight = {
  initial: { opacity: 0, x: "100%" },
  animate: { opacity: 1, x: 0, transition: { type: "spring" as const, stiffness: 300, damping: 30 } },
  exit: { opacity: 0, x: "100%", transition: { duration: 0.2 } },
};

// ── Tab content ───────────────────────────────────────────────────────────

export const tabContentVariants = {
  initial: { opacity: 0, y: 8 },
  animate: { opacity: 1, y: 0 },
  exit: { opacity: 0, y: -4 },
};

// ── Number counter (for score gauges) ────────────────────────────────────

export const numberVariants = {
  initial: { opacity: 0, scale: 0.5 },
  animate: { opacity: 1, scale: 1, transition: { type: "spring" as const, stiffness: 350, damping: 25 } },
};

// ── Alert / banner ────────────────────────────────────────────────────────

export const alertVariants = {
  initial: { opacity: 0, height: 0, marginBottom: 0 },
  animate: { opacity: 1, height: "auto", marginBottom: 16, transition: { duration: 0.3 } },
  exit: { opacity: 0, height: 0, marginBottom: 0, transition: { duration: 0.2 } },
};

// ── Shared easing presets ─────────────────────────────────────────────────

export const spring = { type: "spring", stiffness: 300, damping: 28 } as const;
export const springFast = { type: "spring", stiffness: 500, damping: 30 } as const;
export const ease = { duration: 0.25, ease: [0.22, 1, 0.36, 1] } as const;
export const easeSlow = { duration: 0.4, ease: [0.22, 1, 0.36, 1] } as const;
