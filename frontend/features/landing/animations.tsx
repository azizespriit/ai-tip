"use client";

import {
  useEffect,
  useRef,
  useState,
  type ReactNode,
  type CSSProperties,
} from "react";
import {
  motion,
  useInView,
  useScroll,
  useTransform,
  type Variant,
} from "motion/react";

/* ──────────────────────────────────────────────────────────────
   ScrollReveal — animates on viewport entry and replays when the
   element re-enters view (scroll down and scroll up).
   ────────────────────────────────────────────────────────────── */

type Direction = "up" | "down" | "left" | "right" | "none";
type Preset = "fade" | "slide" | "scale" | "blur";

interface ScrollRevealProps {
  children: ReactNode;
  direction?: Direction;
  preset?: Preset;
  delay?: number;
  duration?: number;
  distance?: number;
  className?: string;
  style?: CSSProperties;
  once?: boolean;
  threshold?: number;
  stagger?: number;
  index?: number;
}

function getHiddenState(
  preset: Preset,
  direction: Direction,
  distance: number
): Record<string, number | string> {
  const base: Record<string, number | string> = { opacity: 0 };

  if (preset === "blur") {
    base.filter = "blur(8px)";
  }
  if (preset === "scale") {
    base.scale = 0.92;
  }
  if (direction === "up") base.y = distance;
  if (direction === "down") base.y = -distance;
  if (direction === "left") base.x = -distance;
  if (direction === "right") base.x = distance;

  return base;
}

function getVisibleState(preset: Preset): Record<string, number | string> {
  const base: Record<string, number | string> = { opacity: 1 };
  if (preset === "blur") base.filter = "blur(0px)";
  if (preset === "scale") base.scale = 1;
  base.x = 0;
  base.y = 0;
  return base;
}

export function ScrollReveal({
  children,
  direction = "up",
  preset = "fade",
  delay = 0,
  duration = 0.6,
  distance = 40,
  className,
  style,
  once = false,
  threshold = 0.15,
  stagger = 0,
  index = 0,
}: ScrollRevealProps) {
  const ref = useRef<HTMLDivElement>(null);
  const isInView = useInView(ref, { once, amount: threshold });

  const hidden = getHiddenState(preset, direction, distance);
  const visible = getVisibleState(preset);

  const totalDelay = delay + stagger * index;

  return (
    <motion.div
      ref={ref}
      initial={hidden}
      animate={isInView ? visible : hidden}
      transition={{
        duration,
        delay: totalDelay,
        ease: [0.22, 1, 0.36, 1],
      }}
      className={className}
      style={style}
    >
      {children}
    </motion.div>
  );
}

/* ──────────────────────────────────────────────────────────────
   StaggerContainer — reveals children with stagger delays and
   replays when scrolling back.
   ────────────────────────────────────────────────────────────── */

interface StaggerContainerProps {
  children: ReactNode;
  className?: string;
  stagger?: number;
  delay?: number;
  once?: boolean;
  threshold?: number;
}

export function StaggerContainer({
  children,
  className,
  stagger = 0.08,
  delay = 0,
  once = false,
  threshold = 0.1,
}: StaggerContainerProps) {
  const ref = useRef<HTMLDivElement>(null);
  const isInView = useInView(ref, { once, amount: threshold });

  return (
    <motion.div
      ref={ref}
      initial="hidden"
      animate={isInView ? "visible" : "hidden"}
      variants={{
        hidden: {},
        visible: {
          transition: {
            staggerChildren: stagger,
            delayChildren: delay,
          },
        },
      }}
      className={className}
    >
      {children}
    </motion.div>
  );
}

/* Child item for StaggerContainer */
interface StaggerItemProps {
  children: ReactNode;
  className?: string;
  direction?: Direction;
  distance?: number;
  duration?: number;
  preset?: Preset;
}

export function StaggerItem({
  children,
  className,
  direction = "up",
  distance = 30,
  duration = 0.5,
  preset = "fade",
}: StaggerItemProps) {
  const hidden = getHiddenState(preset, direction, distance) as Variant;
  const visible: Variant = {
    ...getVisibleState(preset),
    transition: { duration, ease: [0.22, 1, 0.36, 1] },
  };

  return (
    <motion.div variants={{ hidden, visible }} className={className}>
      {children}
    </motion.div>
  );
}

/* ──────────────────────────────────────────────────────────────
   Parallax — subtle parallax offset on scroll.
   ────────────────────────────────────────────────────────────── */

interface ParallaxProps {
  children: ReactNode;
  speed?: number;
  className?: string;
}

export function Parallax({ children, speed = 0.3, className }: ParallaxProps) {
  const ref = useRef<HTMLDivElement>(null);
  const { scrollYProgress } = useScroll({
    target: ref,
    offset: ["start end", "end start"],
  });
  const y = useTransform(scrollYProgress, [0, 1], [speed * 100, -speed * 100]);

  return (
    <motion.div ref={ref} style={{ y }} className={className}>
      {children}
    </motion.div>
  );
}

/* ──────────────────────────────────────────────────────────────
   CountUp — animates a number from 0 to value on scroll.
   ────────────────────────────────────────────────────────────── */

interface CountUpProps {
  value: number;
  prefix?: string;
  suffix?: string;
  duration?: number;
  className?: string;
}

export function CountUp({
  value,
  prefix = "",
  suffix = "",
  duration = 1.5,
  className,
}: CountUpProps) {
  const ref = useRef<HTMLSpanElement>(null);
  const isInView = useInView(ref, { once: true, amount: 0.5 });

  return (
    <span ref={ref} className={className}>
      {prefix}
      <motion.span
        initial={{ opacity: 0 }}
        animate={isInView ? { opacity: 1 } : { opacity: 0 }}
        transition={{ duration: 0.3 }}
      >
        {isInView ? (
          <AnimatedNumber value={value} duration={duration} />
        ) : (
          "0"
        )}
      </motion.span>
      {suffix}
    </span>
  );
}

function AnimatedNumber({
  value,
  duration,
}: {
  value: number;
  duration: number;
}) {
  const ref = useRef<HTMLSpanElement>(null);

  return (
    <motion.span
      ref={ref}
      initial={{ opacity: 1 }}
      animate={{ opacity: 1 }}
      onAnimationStart={() => {
        if (!ref.current) return;
        const start = performance.now();
        const step = (now: number) => {
          const progress = Math.min((now - start) / (duration * 1000), 1);
          const eased = 1 - Math.pow(1 - progress, 3);
          if (ref.current) {
            ref.current.textContent = String(Math.round(eased * value));
          }
          if (progress < 1) requestAnimationFrame(step);
        };
        requestAnimationFrame(step);
      }}
    >
      0
    </motion.span>
  );
}

/* ──────────────────────────────────────────────────────────────
   TextReveal — word-by-word or character reveal animation.
   ────────────────────────────────────────────────────────────── */

interface TextRevealProps {
  text: string;
  className?: string;
  delay?: number;
  stagger?: number;
  mode?: "word" | "char";
  as?: "h1" | "h2" | "h3" | "p" | "span";
}

export function TextReveal({
  text,
  className,
  delay = 0,
  stagger = 0.04,
  mode = "word",
  as: Tag = "span",
}: TextRevealProps) {
  const ref = useRef<HTMLElement>(null);
  const isInView = useInView(ref, { once: true, amount: 0.3 });

  const parts = mode === "word" ? text.split(" ") : text.split("");

  return (
    <Tag ref={ref as React.RefObject<HTMLElement>} className={className}>
      {parts.map((part, i) => (
        <motion.span
          key={i}
          initial={{ opacity: 0, y: 12, filter: "blur(4px)" }}
          animate={
            isInView
              ? { opacity: 1, y: 0, filter: "blur(0px)" }
              : { opacity: 0, y: 12, filter: "blur(4px)" }
          }
          transition={{
            duration: 0.4,
            delay: delay + i * stagger,
            ease: [0.22, 1, 0.36, 1],
          }}
          style={{ display: "inline-block", whiteSpace: "pre" }}
        >
          {mode === "word" ? (i < parts.length - 1 ? part + " " : part) : part}
        </motion.span>
      ))}
    </Tag>
  );
}

/* ──────────────────────────────────────────────────────────────
   GlowOrb — animated floating glow for background decoration.
   ────────────────────────────────────────────────────────────── */

interface GlowOrbProps {
  color?: string;
  size?: number;
  className?: string;
  delay?: number;
}

export function GlowOrb({
  color = "var(--primary)",
  size = 300,
  className,
  delay = 0,
}: GlowOrbProps) {
  return (
    <motion.div
      className={`absolute rounded-full pointer-events-none ${className ?? ""}`}
      style={{
        width: size,
        height: size,
        background: `radial-gradient(circle, ${color}20 0%, transparent 70%)`,
        filter: "blur(60px)",
      }}
      animate={{
        scale: [1, 1.15, 1],
        opacity: [0.4, 0.7, 0.4],
      }}
      transition={{
        duration: 6,
        delay,
        repeat: Infinity,
        ease: "easeInOut",
      }}
    />
  );
}

/* ──────────────────────────────────────────────────────────────
   TypewriterText — character-by-character typing animation with
   optional blinking cursor. Replays when re-entering viewport.
   ────────────────────────────────────────────────────────────── */

interface TypewriterTextProps {
  text: string;
  className?: string;
  speed?: number;
  startDelay?: number;
  once?: boolean;
  showCursor?: boolean;
}

export function TypewriterText({
  text,
  className,
  speed = 60,
  startDelay = 0,
  once = false,
  showCursor = true,
}: TypewriterTextProps) {
  const ref = useRef<HTMLSpanElement>(null);
  const isInView = useInView(ref, { once, amount: 0.45 });
  const [displayed, setDisplayed] = useState("");

  useEffect(() => {
    if (!isInView) {
      return;
    }

    const resetId = window.requestAnimationFrame(() => {
      setDisplayed("");
    });

    let intervalId: number | undefined;
    const timeoutId = window.setTimeout(() => {
      let index = 0;
      intervalId = window.setInterval(() => {
        index += 1;
        setDisplayed(text.slice(0, index));
        if (index >= text.length && intervalId !== undefined) {
          window.clearInterval(intervalId);
        }
      }, speed);
    }, startDelay);

    return () => {
      window.cancelAnimationFrame(resetId);
      window.clearTimeout(timeoutId);
      if (intervalId !== undefined) {
        window.clearInterval(intervalId);
      }
    };
  }, [isInView, speed, startDelay, text]);

  return (
    <span ref={ref} className={className}>
      {displayed}
      {showCursor && isInView ? (
        <motion.span
          aria-hidden="true"
          className="ml-1 inline-block"
          animate={{ opacity: [1, 0, 1] }}
          transition={{ duration: 0.9, repeat: Infinity, ease: "linear" }}
        >
          |
        </motion.span>
      ) : null}
    </span>
  );
}
