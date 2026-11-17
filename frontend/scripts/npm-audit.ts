/**
 * `make audit`, npm half: runs `npm audit` on all dependencies and on runtime ones only, and
 * applies the rules of audit-gate.ts with the reviewed exceptions in audit-exceptions.json.
 * Run with Node 22 (type stripping): `node scripts/npm-audit.ts`.
 */
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { auditVerdict, type AuditException, type AuditReport } from "./audit-gate.ts";

function npmAudit(...args: string[]): AuditReport {
  const result = spawnSync("npm", ["audit", "--json", ...args], { encoding: "utf8", timeout: 120_000 });
  try {
    return JSON.parse(result.stdout) as AuditReport;
  } catch {
    throw new Error(`npm audit gave no JSON report: ${result.stderr.trim()}`);
  }
}

const exceptionsFile = new URL("../audit-exceptions.json", import.meta.url);
const { exceptions } = JSON.parse(readFileSync(exceptionsFile, "utf8")) as { exceptions: AuditException[] };
// eslint-disable-next-line no-restricted-syntax -- tooling, not the app: expiry uses the real date
const today = new Date().toISOString().slice(0, 10);
const verdict = auditVerdict(npmAudit(), npmAudit("--omit=dev"), exceptions, today);
for (const line of verdict.lines) console.log(line);
const accepted = verdict.lines.filter((line) => line.startsWith("ACCEPTED")).length;
const summary = accepted
  ? `npm audit: passed with ${accepted} accepted dev-only advisory(ies) listed above, see deploy/README.md`
  : "npm audit: no high or critical advisory";
console.log(verdict.ok ? summary : "npm audit: failed");
process.exitCode = verdict.ok ? 0 : 1;
