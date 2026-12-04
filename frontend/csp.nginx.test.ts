import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { buildCsp, securityHeaders, type MediaHosts } from "./csp.config";

/** The nginx image renders its headers with this POSIX sh script at container start. */
const renderer = fileURLToPath(new URL("./nginx/security-headers.sh", import.meta.url));
const HSTS = "max-age=31536000; includeSubDomains";

function renderNginx(hosts: MediaHosts) {
  return spawnSync("sh", [renderer], {
    env: { PATH: process.env.PATH, MEDIA_BASE_URL: hosts.mediaBaseUrl, MEDIA_ALLOWED_HOSTS: hosts.mediaAllowedHosts },
    encoding: "utf8",
  });
}

/** The `add_header Name "value" always;` lines as a header record. */
function nginxHeaders(hosts: MediaHosts): Record<string, string> {
  const result = renderNginx(hosts);
  expect(result.stderr).toBe("");
  expect(result.status).toBe(0);
  const lines = result.stdout.trim().split("\n");
  return Object.fromEntries(
    lines.map((line) => {
      const match = /^add_header (\S+) "([^"]*)" always;$/.exec(line);
      if (!match?.[1] || match[2] === undefined) throw new Error(`unexpected line: ${line}`);
      return [match[1], match[2]];
    }),
  );
}

const samples: [string, MediaHosts][] = [
  ["the dev and e2e hosts", { mediaBaseUrl: "https://picsum.photos", mediaAllowedHosts: "www.youtube-nocookie.com,player.vimeo.com" }],
  ["a CDN path, spaces and capitals", { mediaBaseUrl: "https://CDN.Example.org/tadrij/", mediaAllowedHosts: " WWW.youtube-nocookie.com , player.vimeo.com " }],
  ["no embed host", { mediaBaseUrl: "https://cdn.example.org", mediaAllowedHosts: "" }],
  ["an explicit port", { mediaBaseUrl: "https://cdn.example.org:8443/m", mediaAllowedHosts: "player.vimeo.com" }],
  ["the default port", { mediaBaseUrl: "https://cdn.example.org:443", mediaAllowedHosts: "player.vimeo.com" }],
  ["the media host also listed as embed", { mediaBaseUrl: "https://cdn.example.org", mediaAllowedHosts: "cdn.example.org,player.vimeo.com" }],
];

describe("nginx security headers", () => {
  it.each(samples)("match csp.config.ts plus HSTS for %s", (_name, hosts) => {
    expect(nginxHeaders(hosts)).toEqual({
      ...securityHeaders(buildCsp(hosts)),
      "Strict-Transport-Security": HSTS,
    });
  });

  it.each([
    ["an http media base", { mediaBaseUrl: "http://cdn.example.org", mediaAllowedHosts: "" }],
    ["a missing media base", { mediaBaseUrl: "", mediaAllowedHosts: "" }],
    ["a quote in the media host", { mediaBaseUrl: 'https://cdn".example.org', mediaAllowedHosts: "" }],
    ["user info in the media base", { mediaBaseUrl: "https://user@cdn.example.org", mediaAllowedHosts: "" }],
    ["a bad port", { mediaBaseUrl: "https://cdn.example.org:99999", mediaAllowedHosts: "" }],
    ["an embed host with a path", { mediaBaseUrl: "https://cdn.example.org", mediaAllowedHosts: "player.vimeo.com/x" }],
    ["an embed host breaking out of the value", { mediaBaseUrl: "https://cdn.example.org", mediaAllowedHosts: 'a.org" always; add_header X "y' }],
  ])("refuse %s", (_name, hosts) => {
    const result = renderNginx(hosts);
    expect(result.status).not.toBe(0);
    expect(result.stdout).toBe("");
    expect(result.stderr).toMatch(/^tadrij-web: MEDIA_/);
  });
});
