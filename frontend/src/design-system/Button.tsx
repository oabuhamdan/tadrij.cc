/**
 * Buttons from the design system board (`Main.dc.html`, "Buttons and controls"): one look for a
 * `<button>` (`Button`), a router link (`ButtonLink`) and a round icon-only button (`IconButton`).
 */
import type { ButtonHTMLAttributes, ReactNode } from "react";
import { Link, type LinkProps } from "react-router";
import styles from "./Button.module.css";
import { ChevronForward } from "./icons";

/**
 * primary: the main action (teal). secondary: outlined alternative. accent: "go deeper" (amber).
 * contribute: "+ contribute to this topic" (amber outline). danger-text: a red text action
 * (sign out).
 */
export type ButtonVariant = "primary" | "secondary" | "accent" | "contribute" | "danger-text";
/** lg 56px (page actions), md 42px (cards, toolbars), sm 34px (inline). */
export type ButtonSize = "lg" | "md" | "sm";

interface LookProps {
  variant?: ButtonVariant;
  size?: ButtonSize;
  /** A decorative icon before the text (secondary buttons on the board). */
  icon?: ReactNode;
  /** A trailing chevron pointing forward in the reading direction. */
  arrow?: boolean;
  children: ReactNode;
}

const VARIANT_CLASS: Record<ButtonVariant, string | undefined> = {
  primary: styles.primary,
  secondary: styles.secondary,
  accent: styles.accent,
  contribute: styles.contribute,
  "danger-text": styles.dangerText,
};

function lookClass(variant: ButtonVariant, size: ButtonSize, extra?: string): string {
  return [styles.button, VARIANT_CLASS[variant], styles[size], extra].filter(Boolean).join(" ");
}

function Content({ icon, arrow, children }: Pick<LookProps, "icon" | "arrow" | "children">) {
  return (
    <>
      {icon}
      {children}
      {arrow ? <ChevronForward /> : null}
    </>
  );
}

export type ButtonProps = LookProps & Omit<ButtonHTMLAttributes<HTMLButtonElement>, "children">;

/** A `<button>` (type "button" unless given); `disabled` draws the locked style. */
export function Button({
  variant = "primary",
  size = "lg",
  icon,
  arrow,
  children,
  className,
  type = "button",
  ...rest
}: ButtonProps) {
  return (
    <button type={type} className={lookClass(variant, size, className)} {...rest}>
      <Content icon={icon} arrow={arrow}>
        {children}
      </Content>
    </button>
  );
}

export type ButtonLinkProps = LookProps & Omit<LinkProps, "children">;

/**
 * A router link that looks like a button, for actions that navigate. A locked action is a
 * disabled `Button`, never a link.
 */
export function ButtonLink({
  variant = "primary",
  size = "lg",
  icon,
  arrow,
  children,
  className,
  ...rest
}: ButtonLinkProps) {
  return (
    <Link className={lookClass(variant, size, className)} {...rest}>
      <Content icon={icon} arrow={arrow}>
        {children}
      </Content>
    </Link>
  );
}

export type IconButtonProps = Omit<ButtonHTMLAttributes<HTMLButtonElement>, "children" | "aria-label"> & {
  /** The accessible name; required because the button shows only an icon. */
  label: string;
  children: ReactNode;
};

/** A round 48px teal button showing only an icon, named by `label`. */
export function IconButton({ label, children, className, type = "button", ...rest }: IconButtonProps) {
  return (
    <button
      type={type}
      aria-label={label}
      className={[styles.button, styles.primary, styles.icon, className].filter(Boolean).join(" ")}
      {...rest}
    >
      {children}
    </button>
  );
}
