/** Browser-side check of the invited email, mirroring the server's limits (spec "Feature 3"); the server checks again. */
export const INVITE_EMAIL_MAX = 254;

const SPACE_OR_CONTROL = /[\s\p{Cc}]/u;

/** The reason (a key of `app:fieldErrors.*`) the email is wrong, or `null` when it can be sent. */
export function inviteEmailProblem(raw: string): "missing" | "too_long" | "invalid_format" | null {
  const email = raw.trim();
  if (email === "") return "missing";
  if (email.length > INVITE_EMAIL_MAX) return "too_long";
  const parts = email.split("@");
  if (parts.length !== 2 || SPACE_OR_CONTROL.test(email)) return "invalid_format";
  const [local = "", domain = ""] = parts;
  const labels = domain.split(".");
  const validDomain = labels.length >= 2 && labels.every((label) => label !== "");
  return local.length >= 1 && local.length <= 64 && validDomain ? null : "invalid_format";
}
