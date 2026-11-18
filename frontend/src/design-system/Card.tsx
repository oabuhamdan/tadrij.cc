/** Cards from the design system board (`Main.dc.html`, "Cards"): a surface with a border. */
import type { ReactNode } from "react";
import { Link } from "react-router";
import styles from "./Card.module.css";

interface CardProps {
  /** "card" 22px (most cards) or "card-lg" 26px (path cards). */
  radius?: "card" | "card-lg";
  /** Lifts 4px with a shadow on hover (off under reduced motion). A linked card always lifts. */
  interactive?: boolean;
  /** Makes the whole card one link; its text content is the link's accessible name. */
  to?: string;
  /** A shorter accessible name for a linked card whose content is long. */
  label?: string;
  className?: string;
  children: ReactNode;
}

/** A card; with `to`, the whole card is a single link (no nested interactive elements). */
export function Card({ radius = "card", interactive, to, label, className, children }: CardProps) {
  const classes = [
    styles.card,
    radius === "card-lg" ? styles.large : undefined,
    interactive || to !== undefined ? styles.lift : undefined,
    className,
  ]
    .filter(Boolean)
    .join(" ");
  if (to !== undefined) {
    return (
      <Link to={to} className={`${classes} ${styles.link}`} aria-label={label}>
        {children}
      </Link>
    );
  }
  return <div className={classes}>{children}</div>;
}
