import { describe, expect, it } from "vitest";
import { auditVerdict, type AuditException, type AuditReport } from "./audit-gate";

const picomatch = {
  name: "picomatch",
  title: "ReDoS",
  url: "https://github.com/advisories/GHSA-fc5q-39xc-vjpf",
  severity: "high" as const,
};
const devOnly: AuditReport = {
  vulnerabilities: { picomatch: { via: [picomatch] }, vite: { via: ["picomatch"] } },
};
const clean: AuditReport = { vulnerabilities: {} };
const accepted: AuditException = {
  advisory: "GHSA-fc5q-39xc-vjpf",
  package: "picomatch",
  reason: "dev only",
  reviewBy: "2027-01-31",
};

describe("npm audit gate", () => {
  it("passes a clean report", () => {
    expect(auditVerdict(clean, clean, [], "2026-11-18")).toEqual({ ok: true, lines: [] });
  });

  it("fails a high advisory nobody reviewed", () => {
    const verdict = auditVerdict(devOnly, clean, [], "2026-11-18");
    expect(verdict.ok).toBe(false);
    expect(verdict.lines).toEqual([expect.stringMatching(/^FAIL GHSA-fc5q-39xc-vjpf picomatch \(high\)/)]);
  });

  it("accepts a reviewed dev-only advisory up to and including its review date", () => {
    const verdict = auditVerdict(devOnly, clean, [accepted], "2027-01-31");
    expect(verdict.ok).toBe(true);
    expect(verdict.lines).toEqual([expect.stringMatching(/^ACCEPTED \(dev only, review by 2027-01-31\)/)]);
  });

  it("fails once the review date has passed", () => {
    const verdict = auditVerdict(devOnly, clean, [accepted], "2027-02-01");
    expect(verdict.ok).toBe(false);
    expect(verdict.lines[0]).toContain("expired on 2027-01-31");
  });

  it("never accepts an advisory in a runtime dependency", () => {
    const verdict = auditVerdict(devOnly, devOnly, [accepted], "2026-11-18");
    expect(verdict.ok).toBe(false);
    expect(verdict.lines[0]).toMatch(/^FAIL runtime dependency/);
  });

  it("ignores moderate and low advisories", () => {
    const moderate: AuditReport = { vulnerabilities: { x: { via: [{ ...picomatch, severity: "moderate" }] } } };
    expect(auditVerdict(moderate, moderate, [], "2026-11-18").ok).toBe(true);
  });

  it("counts a critical advisory", () => {
    const critical: AuditReport = { vulnerabilities: { x: { via: [{ ...picomatch, severity: "critical" }] } } };
    expect(auditVerdict(critical, clean, [], "2026-11-18").ok).toBe(false);
  });

  it("fails an exception that matches nothing any more", () => {
    const verdict = auditVerdict(clean, clean, [accepted], "2026-11-18");
    expect(verdict.ok).toBe(false);
    expect(verdict.lines[0]).toContain("stale exception GHSA-fc5q-39xc-vjpf");
  });

  it.each(["never", "TBD", "9999-12-31", "2027-1-31", "2027-02-30", "2027-13-01"])(
    "fails a reviewBy of %s, which is not a real date within the horizon",
    (reviewBy) => {
      const verdict = auditVerdict(devOnly, clean, [{ ...accepted, reviewBy }], "2026-11-18");
      expect(verdict.ok).toBe(false);
      expect(verdict.lines[0]).toContain(`reviewBy ${reviewBy}`);
    },
  );

  it("accepts a reviewBy exactly 180 days ahead and fails one day beyond", () => {
    // 2026-12-01 + 180 days = 2027-05-30
    expect(auditVerdict(devOnly, clean, [{ ...accepted, reviewBy: "2027-05-30" }], "2026-12-01").ok).toBe(true);
    const beyond = auditVerdict(devOnly, clean, [{ ...accepted, reviewBy: "2027-05-31" }], "2026-12-01");
    expect(beyond.ok).toBe(false);
    expect(beyond.lines[0]).toContain("more than 180 days ahead");
  });

  it("fails an exception with an empty reason", () => {
    const verdict = auditVerdict(devOnly, clean, [{ ...accepted, reason: "  " }], "2026-11-18");
    expect(verdict.ok).toBe(false);
    expect(verdict.lines[0]).toContain("no reason");
  });

  it("fails an exception whose package is not the advisory's", () => {
    const verdict = auditVerdict(devOnly, clean, [{ ...accepted, package: "lodash" }], "2026-11-18");
    expect(verdict.ok).toBe(false);
    expect(verdict.lines[0]).toContain("names package lodash, not picomatch");
  });

  it("refuses a report without vulnerabilities, such as a registry error", () => {
    const broken = { error: { code: "ENOTFOUND" } } as unknown as AuditReport;
    expect(() => auditVerdict(broken, clean, [], "2026-11-18")).toThrow("did not return a report");
  });
});
