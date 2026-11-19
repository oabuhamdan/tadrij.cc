import { describe, expect, it } from "vitest";
import { validateSignUp, type SignUpValues } from "./signUpRules";

const VALID: SignUpValues = { name: "Nour", email: "nour@mail.com", password: "12345678" };

function errorsFor(change: Partial<SignUpValues>) {
  return validateSignUp({ ...VALID, ...change });
}

/** An address of exactly `length` characters: a 64-character local part and a dotted domain. */
function emailOf(length: number): string {
  const local = "l".repeat(64);
  const domainLength = length - local.length - 1 - ".com".length;
  return `${local}@${"d".repeat(domainLength)}.com`;
}

describe("validateSignUp", () => {
  it("passes valid values", () => {
    expect(validateSignUp(VALID)).toEqual({});
  });

  it("checks the name: 1 and 80 characters pass, 81, empty and spaces fail", () => {
    expect(errorsFor({ name: "N" })).toEqual({});
    expect(errorsFor({ name: "ن".repeat(80) })).toEqual({});
    expect(errorsFor({ name: "  Nour  " })).toEqual({});
    expect(errorsFor({ name: "n".repeat(81) })).toEqual({ name: "too_long" });
    expect(errorsFor({ name: "" })).toEqual({ name: "missing" });
    expect(errorsFor({ name: "   " })).toEqual({ name: "missing" });
    expect(errorsFor({ name: "No\tur" })).toEqual({ name: "invalid" });
  });

  it("counts characters as the server does (code points, not UTF-16 units)", () => {
    expect(errorsFor({ name: "😀".repeat(80) })).toEqual({});
    expect(errorsFor({ password: "😀".repeat(8) })).toEqual({});
  });

  it("checks the email: 254 characters pass, 255 fail, and the shape", () => {
    expect(errorsFor({ email: emailOf(254) })).toEqual({});
    expect(errorsFor({ email: emailOf(255) })).toEqual({ email: "too_long" });
    expect(errorsFor({ email: "  Nour@Mail.com " })).toEqual({});
    expect(errorsFor({ email: "" })).toEqual({ email: "missing" });
    expect(errorsFor({ email: "nour.mail.com" })).toEqual({ email: "invalid_format" });
    expect(errorsFor({ email: "nour@@mail.com" })).toEqual({ email: "invalid_format" });
    expect(errorsFor({ email: "no@ur@mail.com" })).toEqual({ email: "invalid_format" });
    expect(errorsFor({ email: "nour@mail" })).toEqual({ email: "invalid_format" });
    expect(errorsFor({ email: "nour@mail..com" })).toEqual({ email: "invalid_format" });
    expect(errorsFor({ email: "no ur@mail.com" })).toEqual({ email: "invalid_format" });
    expect(errorsFor({ email: `${"l".repeat(65)}@mail.com` })).toEqual({ email: "invalid_format" });
  });

  it("checks the password untrimmed: 8 and 128 pass, 7 and 129 fail", () => {
    expect(errorsFor({ password: "a".repeat(8) })).toEqual({});
    expect(errorsFor({ password: "a".repeat(128) })).toEqual({});
    expect(errorsFor({ password: "        " })).toEqual({});
    expect(errorsFor({ password: "a".repeat(7) })).toEqual({ password: "too_short" });
    expect(errorsFor({ password: "a".repeat(129) })).toEqual({ password: "too_long" });
    expect(errorsFor({ password: "" })).toEqual({ password: "missing" });
  });

  it("reports every invalid field at once", () => {
    expect(validateSignUp({ name: "", email: "", password: "" })).toEqual({
      name: "missing",
      email: "missing",
      password: "missing",
    });
  });
});
