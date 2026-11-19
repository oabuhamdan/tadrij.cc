/**
 * Browser-side checks of a contact message, mirroring the server limits (spec "Backend contract")
 * so the person hears about a wrong field before anything is sent. The server checks again.
 */
export const NAME_MAX = 80;
export const EMAIL_MAX = 254;
export const MESSAGE_MIN = 10;
export const MESSAGE_MAX = 4000;

export interface ContactValues {
  name: string;
  email: string;
  message: string;
}

/** The fields that can be wrong; error values are keys of `contact:errors.*`. */
export type ContactField = keyof ContactValues;
export type FieldErrors = Partial<Record<ContactField, string>>;

/** A control character (Unicode category Cc) or a line or paragraph separator. */
const CONTROL = /[\p{Cc}\p{Zl}\p{Zp}]/u;
const CONTROL_EXCEPT_LINE_AND_TAB = /[^\P{Cc}\n\t]/u;
const SPACE_OR_CONTROL = /[\s\p{Cc}]/u;

function nameError(raw: string): string | undefined {
  const name = raw.trim();
  if (name === "") return "nameMissing";
  if (name.length > NAME_MAX) return "nameTooLong";
  if (CONTROL.test(name)) return "nameInvalid";
  return undefined;
}

function emailError(raw: string): string | undefined {
  const email = raw.trim();
  if (email === "") return "emailMissing";
  if (email.length > EMAIL_MAX) return "emailTooLong";
  const parts = email.split("@");
  if (parts.length !== 2 || SPACE_OR_CONTROL.test(email)) return "emailInvalid";
  const [local = "", domain = ""] = parts;
  const labels = domain.split(".");
  const validDomain = labels.length >= 2 && labels.every((label) => label !== "");
  if (local.length < 1 || local.length > 64 || !validDomain) return "emailInvalid";
  return undefined;
}

function messageError(raw: string): string | undefined {
  const message = raw.trim().replace(/\r\n?/g, "\n");
  if (message === "") return "messageMissing";
  if (message.length < MESSAGE_MIN) return "messageTooShort";
  if (message.length > MESSAGE_MAX) return "messageTooLong";
  if (CONTROL_EXCEPT_LINE_AND_TAB.test(message)) return "messageInvalid";
  return undefined;
}

/** The wrong fields of a message, as error keys; an empty object means it can be sent. */
export function validateContactMessage(values: ContactValues): FieldErrors {
  const errors: FieldErrors = {};
  const name = nameError(values.name);
  const email = emailError(values.email);
  const message = messageError(values.message);
  if (name) errors.name = name;
  if (email) errors.email = email;
  if (message) errors.message = message;
  return errors;
}

/** The error key for a server validation reason (`ApiError.fields`), per field. */
export function errorKeyForReason(field: ContactField, reason: string): string | undefined {
  const keys: Record<ContactField, Record<string, string>> = {
    name: { missing: "nameMissing", too_short: "nameMissing", too_long: "nameTooLong", invalid_format: "nameInvalid" },
    email: { missing: "emailMissing", too_short: "emailMissing", too_long: "emailTooLong", invalid_format: "emailInvalid" },
    message: {
      missing: "messageMissing",
      too_short: "messageTooShort",
      too_long: "messageTooLong",
      invalid_format: "messageInvalid",
    },
  };
  return keys[field][reason];
}
