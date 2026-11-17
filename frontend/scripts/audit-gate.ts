/**
 * The npm half of `make audit` (spec feature 4): decides whether `npm audit` reports pass.
 *
 * Rules: no high or critical advisory in a runtime dependency, ever; a high or critical
 * advisory in a dev-only dependency passes only while it is listed in `audit-exceptions.json`
 * with a reason, the advisory's package and a real `reviewBy` date (YYYY-MM-DD) that is not
 * past and at most REVIEW_HORIZON_DAYS ahead, so an exception cannot be made permanent; an
 * exception nothing matches any more fails too, so the list never outlives its advisories.
 */

type Severity = "info" | "low" | "moderate" | "high" | "critical";

interface AdvisoryVia {
  name: string;
  title: string;
  url: string;
  severity: Severity;
}

/** The parts of `npm audit --json` (report version 2) the gate reads. */
export interface AuditReport {
  vulnerabilities: Record<string, { via: (string | AdvisoryVia)[] }>;
}

/** One accepted dev-only advisory, reviewed by a person. */
export interface AuditException {
  advisory: string;
  package: string;
  reason: string;
  reviewBy: string;
}

export interface Advisory {
  id: string;
  package: string;
  title: string;
  severity: Severity;
}

export interface AuditVerdict {
  ok: boolean;
  lines: string[];
}

const BLOCKING: ReadonlySet<Severity> = new Set(["high", "critical"]);

/** How far ahead a `reviewBy` date may be: an accepted advisory is looked at twice a year. */
export const REVIEW_HORIZON_DAYS = 180;

const DAY_MS = 86_400_000;

/** Days since 1970-01-01 of a real calendar date written YYYY-MM-DD, else null. */
function dayNumber(date: string): number | null {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(date);
  if (!match) return null;
  const [year, month, day] = [Number(match[1]), Number(match[2]), Number(match[3])];
  if (month < 1 || month > 12) return null;
  const daysInMonth = (Date.UTC(year, month, 1) - Date.UTC(year, month - 1, 1)) / DAY_MS;
  if (day < 1 || day > daysInMonth) return null;
  return Date.UTC(year, month - 1, day) / DAY_MS;
}

/** Why an exception cannot accept this advisory today, or null when it can. */
function exceptionProblem(exception: AuditException, advisory: Advisory, today: number): string | null {
  if (typeof exception.reason !== "string" || exception.reason.trim() === "") {
    return "its exception has no reason";
  }
  if (exception.package !== advisory.package) {
    return `its exception names package ${String(exception.package)}, not ${advisory.package}`;
  }
  const reviewBy = dayNumber(String(exception.reviewBy));
  if (reviewBy === null) {
    return `its exception's reviewBy ${String(exception.reviewBy)} is not a YYYY-MM-DD date`;
  }
  if (reviewBy < today) {
    return `its exception expired on ${exception.reviewBy}, review it again`;
  }
  if (reviewBy - today > REVIEW_HORIZON_DAYS) {
    return `its exception's reviewBy ${exception.reviewBy} is more than ${REVIEW_HORIZON_DAYS} days ahead`;
  }
  return null;
}

/** The high and critical advisories of a report, once each, keyed by GHSA id. */
export function blockingAdvisories(report: AuditReport): Map<string, Advisory> {
  if (typeof report.vulnerabilities !== "object" || report.vulnerabilities === null) {
    throw new Error("npm audit did not return a report (network or registry error?)");
  }
  const found = new Map<string, Advisory>();
  for (const entry of Object.values(report.vulnerabilities)) {
    for (const via of entry.via) {
      if (typeof via === "string" || !BLOCKING.has(via.severity)) continue;
      const id = via.url.split("/").pop() ?? via.url;
      found.set(id, { id, package: via.name, title: via.title, severity: via.severity });
    }
  }
  return found;
}

function describe(advisory: Advisory): string {
  return `${advisory.id} ${advisory.package} (${advisory.severity}): ${advisory.title}`;
}

/** Applies the rules to the full report, the runtime-only report and the exceptions. */
export function auditVerdict(
  full: AuditReport,
  runtime: AuditReport,
  exceptions: AuditException[],
  today: string,
): AuditVerdict {
  const todayNumber = dayNumber(today);
  if (todayNumber === null) throw new Error(`today ${today} is not a YYYY-MM-DD date`);
  const lines: string[] = [];
  let ok = true;
  const fail = (line: string) => {
    ok = false;
    lines.push(`FAIL ${line}`);
  };
  for (const advisory of blockingAdvisories(runtime).values()) {
    fail(`runtime dependency, no exception possible: ${describe(advisory)}`);
  }
  const reported = blockingAdvisories(full);
  const byId = new Map(exceptions.map((exception) => [exception.advisory, exception]));
  for (const advisory of reported.values()) {
    const exception = byId.get(advisory.id);
    if (!exception) {
      fail(`${describe(advisory)}; fix it or add a reviewed entry to audit-exceptions.json`);
      continue;
    }
    const problem = exceptionProblem(exception, advisory, todayNumber);
    if (problem) {
      fail(`${describe(advisory)}; ${problem}`);
    } else {
      lines.push(`ACCEPTED (dev only, review by ${exception.reviewBy}) ${describe(advisory)}: ${exception.reason}`);
    }
  }
  for (const exception of exceptions) {
    if (!reported.has(exception.advisory)) {
      fail(`stale exception ${exception.advisory} (${exception.package}): no longer reported, remove it`);
    }
  }
  return { ok, lines };
}
