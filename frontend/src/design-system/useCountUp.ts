/**
 * The number a stat tile shows while it counts up once from 0 after the first render (design
 * note `n_motion`); the final value at once under `prefers-reduced-motion: reduce`. Animation
 * frames, not the app clock: this is motion, not time of day.
 */
import { useEffect, useState } from "react";
import { COUNT_UP_MS, countUpValue } from "./countUp";

function prefersReducedMotion(): boolean {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

/** `target` once the count-up has run (or straight away under reduced motion). */
export function useCountUp(target: number, durationMs: number = COUNT_UP_MS): number {
  const [progress, setProgress] = useState(() => (prefersReducedMotion() ? 1 : 0));
  useEffect(() => {
    if (progress >= 1) return;
    let frame = 0;
    let started: number | null = null;
    const tick = (timestamp: number) => {
      started ??= timestamp;
      const next = Math.min(1, (timestamp - started) / durationMs);
      setProgress(next);
      if (next < 1) frame = window.requestAnimationFrame(tick);
    };
    frame = window.requestAnimationFrame(tick);
    return () => {
      window.cancelAnimationFrame(frame);
    };
    // Runs once on mount: the count-up never restarts, a later target shows at once.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  return countUpValue(target, progress);
}
