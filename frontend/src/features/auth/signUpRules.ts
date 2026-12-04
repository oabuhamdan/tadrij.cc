/**
 * The sign-up rules, checked in the browser before sending so each field says what is wrong at
 * once. They mirror the server's (`backend/app/auth/schemas.py`), which stays the authority:
 * lengths count characters (code points) as Python does, the name and email are trimmed, the
 * password never is.
 */
export const NAME_MAX = 80;
export const EMAIL_MAX = 254;
export const EMAIL_LOCAL_MAX = 64;
export const PASSWORD_MIN = 8;
export const PASSWORD_MAX = 128;

export interface SignUpValues {
  name: string;
  email: string;
  password: string;
}

export type SignUpField = keyof SignUpValues;

/** The server's validation reasons (`ApiError.fields`), reused for the browser's own checks. */
export type FieldReason = "missing" | "too_short" | "too_long" | "invalid_format" | "invalid";

export type SignUpErrors = Partial<Record<SignUpField, FieldReason>>;

/** Length in characters, not UTF-16 units, so an emoji counts once as on the server. */
function characters(value: string): number {
  return [...value].length;
}

/** Unicode category Cc: tabs, newlines and other control characters. */
function hasControlCharacter(value: string): boolean {
  return /\p{Cc}/u.test(value);
}

function nameReason(raw: string): FieldReason | undefined {
  const name = raw.trim();
  if (name === "") return "missing";
  if (characters(name) > NAME_MAX) return "too_long";
  if (hasControlCharacter(name)) return "invalid";
  return undefined;
}

/** One `@`, a local part of 1..64, a dotted domain with no empty label, no spaces. */
function isMailAddress(email: string): boolean {
  const parts = email.split("@");
  if (parts.length !== 2) return false;
  const [local = "", domain = ""] = parts;
  const labels = domain.split(".");
  return (
    characters(local) >= 1 &&
    characters(local) <= EMAIL_LOCAL_MAX &&
    labels.length >= 2 &&
    labels.every((label) => label !== "") &&
    !/[\s\p{Cc}]/u.test(email)
  );
}

export function emailReason(raw: string): FieldReason | undefined {
  const email = raw.trim();
  if (email === "") return "missing";
  if (characters(email) > EMAIL_MAX) return "too_long";
  if (!isMailAddress(email)) return "invalid_format";
  return undefined;
}

export function passwordReason(password: string): FieldReason | undefined {
  if (password === "") return "missing";
  if (characters(password) < PASSWORD_MIN) return "too_short";
  if (characters(password) > PASSWORD_MAX) return "too_long";
  return undefined;
}

/** Every field's problem, or `{}` when the form can be sent. */
export function validateSignUp(values: SignUpValues): SignUpErrors {
  const errors: SignUpErrors = {};
  const name = nameReason(values.name);
  const email = emailReason(values.email);
  const password = passwordReason(values.password);
  if (name) errors.name = name;
  if (email) errors.email = email;
  if (password) errors.password = password;
  return errors;
}
