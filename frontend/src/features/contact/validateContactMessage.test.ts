import { describe, expect, it } from "vitest";
import { validateContactMessage, type ContactValues } from "./validateContactMessage";

const VALID: ContactValues = { name: "Lina", email: "lina@example.com", message: "Hello team, a question." };
const errorsFor = (patch: Partial<ContactValues>) => validateContactMessage({ ...VALID, ...patch });

describe("validateContactMessage", () => {
  it("accepts a valid message", () => {
    expect(errorsFor({})).toEqual({});
  });

  it("checks the name at 80 and 81 characters and when only spaces", () => {
    expect(errorsFor({ name: "a".repeat(80) })).toEqual({});
    expect(errorsFor({ name: "a".repeat(81) })).toEqual({ name: "nameTooLong" });
    expect(errorsFor({ name: "   " })).toEqual({ name: "nameMissing" });
    expect(errorsFor({ name: "Li\nna" })).toEqual({ name: "nameInvalid" });
  });

  it("checks the email format and length", () => {
    const local = "a".repeat(64);
    expect(errorsFor({ email: `${local}@example.com` })).toEqual({});
    expect(errorsFor({ email: `${local}a@example.com` })).toEqual({ email: "emailInvalid" });
    expect(errorsFor({ email: `a@${"b".repeat(248)}.com` })).toEqual({});
    expect(errorsFor({ email: `a@${"b".repeat(249)}.com` })).toEqual({ email: "emailTooLong" });
    expect(errorsFor({ email: "" })).toEqual({ email: "emailMissing" });
    for (const bad of ["lina", "a@b", "a@@b.com", "a b@c.com", "@c.com", "a@.com", "a@c."]) {
      expect(errorsFor({ email: bad })).toEqual({ email: "emailInvalid" });
    }
  });

  it("checks the message at 9, 10, 4000 and 4001 characters after stripping", () => {
    expect(errorsFor({ message: "a".repeat(9) })).toEqual({ message: "messageTooShort" });
    expect(errorsFor({ message: `  ${"a".repeat(9)}  ` })).toEqual({ message: "messageTooShort" });
    expect(errorsFor({ message: "a".repeat(10) })).toEqual({});
    expect(errorsFor({ message: "a".repeat(4000) })).toEqual({});
    expect(errorsFor({ message: "a".repeat(4001) })).toEqual({ message: "messageTooLong" });
    expect(errorsFor({ message: "" })).toEqual({ message: "messageMissing" });
    expect(errorsFor({ message: "line one\r\nline two" })).toEqual({});
    expect(errorsFor({ message: "hello\u0000 world!!" })).toEqual({ message: "messageInvalid" });
  });
});
