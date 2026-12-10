import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { claimedPaths, discoveredRouteModules } from "./src/app/featureRoutes";

/**
 * The web server's route handling (ADR 0011): public pages proxied to the API, crawl files,
 * `noindex` on private routes, and a 404 with the shell for routes nobody claims. The template
 * is rendered the way entrypoint.sh does it; nothing needs nginx or Docker here.
 */
const template = readFileSync(fileURLToPath(new URL("./nginx/nginx.conf.template", import.meta.url)), "utf8");
const config = template
  .replaceAll("${NGINX_MAX_BODY}", "1048576")
  .replaceAll("${NGINX_API_UPSTREAM}", "api:8000")
  .replaceAll("${NGINX_RESOLVER}", "127.0.0.11");

/** Routes the server knows before the feature that renders them lands; none is pending now. */
const PENDING_ROUTES: string[] = [];
/** Section names that have a server-rendered page (`/api/seo/page/...`). */
const PUBLIC_SECTIONS = ["roadmaps", "trainers", "courses", "live", "calendar", "contact", "sponsors", "missing-arabic", "privacy", "terms"];

/** The text of a `location <header> { ... }` block, found by its header line. */
function block(header: string): string {
  const start = config.indexOf(header);
  expect(start, `missing: ${header}`).toBeGreaterThan(-1);
  let depth = 0;
  for (let i = config.indexOf("{", start); i < config.length; i++) {
    if (config[i] === "{") depth++;
    if (config[i] === "}" && --depth === 0) return config.slice(start, i + 1);
  }
  throw new Error(`unterminated: ${header}`);
}

/** The `~regex value;` lines of an nginx `map` block, as [regex, value]. */
function mapEntries(header: string): [RegExp, string][] {
  return block(header)
    .split("\n")
    .map((line) => /^\s*~(\S+)\s+"?([^";]*)"?;$/.exec(line))
    .filter((match): match is RegExpExecArray => match !== null)
    .map((match) => [new RegExp(match[1] as string), match[2] as string]);
}

const PAGE_HEADER = "location ~ ^(/en)?(/(roadmaps";
const pageRegex = new RegExp(
  // nginx's PCRE `\z` (end of input, never before a trailing newline) in JS terms.
  (/location ~ (\S+) \{/.exec(block(PAGE_HEADER))?.[1] as string).replaceAll("\\z", "(?![\\s\\S])"),
);

/** Claimed client paths with every `:param` unified, both languages implied. */
const claimed = new Set(
  claimedPaths(Object.values(discoveredRouteModules()).flatMap((module) => module.routes)).map((path) =>
    path.replace(/:[a-z]+/g, ":param"),
  ),
);

/** The nginx known-route map back as route patterns (`roadmaps/:param`, `""` for home). */
function knownRoutes(): string[] {
  return block("map $uri $client_route_known")
    .split("\n")
    .map((line) => (/^\s*~\^\(\/en\)\?\/\?\$ 1;$/.test(line) ? "" : /^\s*~\^\(\/en\)\?\/(.*?)\/\?\$ 1;$/.exec(line)?.[1]))
    .filter((route): route is string => route !== undefined)
    .map((route) => route.replaceAll("[a-z0-9-]+", ":param").replaceAll("[^/]+", ":param"));
}

/** A concrete URL for a route pattern, in the given language. */
function sample(route: string, lang: "ar" | "en"): string {
  const path = route.replaceAll(":param", "sample-1");
  return (lang === "en" ? "/en" : "") + "/" + path;
}

describe("nginx public routes", () => {
  it("lists exactly the app's claimed client routes, plus the ones whose feature is pending", () => {
    const known = new Set(knownRoutes());
    expect([...claimed].filter((route) => !known.has(route))).toEqual([]);
    expect([...known].filter((route) => !claimed.has(route))).toEqual(PENDING_ROUTES.filter((route) => known.has(route)));
    expect(known.has("")).toBe(true);
  });

  it("answers every claimed client route with the shell, in both languages, and nothing else", () => {
    const entries = mapEntries("map $uri $client_route_known");
    const matches = (uri: string) => entries.some(([regex]) => regex.test(uri));
    for (const route of claimed) {
      expect(matches(sample(route, "ar")), sample(route, "ar")).toBe(true);
      expect(matches(sample(route, "en")), sample(route, "en")).toBe(true);
    }
    for (const unknown of ["/nothing", "/en/nothing", "/roadmaps/a/b/c", "/roadmaps/a/Bad_Slug", "/roadmaps/Bad_Slug", "/enroll", "/english"]) {
      expect(matches(unknown), unknown).toBe(false);
    }
  });

  it("sends the public pages, and only them, to the API's render endpoint", () => {
    const pages = block(PAGE_HEADER);
    expect(pages).toContain("proxy_pass $api_upstream/api/seo/page$uri$is_args$args;");
    for (const route of claimed) {
      const [section] = route.split("/");
      const isPublicPage = PUBLIC_SECTIONS.includes(section ?? "") && !route.endsWith("contributions");
      const expected = route === "" || isPublicPage;
      for (const lang of ["ar", "en"] as const) {
        expect(pageRegex.test(sample(route, lang)), sample(route, lang)).toBe(expected);
      }
    }
    for (const other of ["/dashboard", "/api/health", "/roadmaps/Bad", "/roadmaps/x/contributions", "/enroll"]) {
      expect(pageRegex.test(other), other).toBe(false);
    }
    for (const topicPage of ["/roadmaps/x/arrays", "/en/roadmaps/x/arrays", "/roadmaps/x/contributions-2"]) {
      expect(pageRegex.test(topicPage), topicPage).toBe(true);
    }
    for (const app of ["/roadmaps/x/contributions", "/en/roadmaps/x/contributions/", "/roadmaps/x/Bad", "/roadmaps/x/a/b"]) {
      expect(pageRegex.test(app), app).toBe(false);
    }
    expect(pageRegex.test("/en")).toBe(true);
    expect(pageRegex.test("/en/")).toBe(true);
    expect(pageRegex.test("/roadmaps/web\n")).toBe(false);
    expect(pageRegex.test("/\n")).toBe(false);
  });

  it("hides the API's CSP, frame and cache headers and adds the web ones", () => {
    const pages = block(PAGE_HEADER);
    for (const header of ["Content-Security-Policy", "X-Frame-Options", "Cache-Control"]) {
      expect(pages).toContain(`proxy_hide_header ${header};`);
    }
    expect(pages).toContain("include /tmp/nginx/security-headers.conf;");
    expect(pages).toContain('add_header Cache-Control "no-cache" always;');
  });

  it("forwards the client address and request id and times out fast so a hung API falls back to the shell", () => {
    const server = block("server {");
    expect(server).toContain("proxy_set_header X-Forwarded-For $remote_addr;");
    expect(server).toContain("proxy_set_header X-Request-ID $request_id;");
    expect(server).toContain("proxy_connect_timeout 5s;");
    expect(block(PAGE_HEADER)).toContain("proxy_connect_timeout 1s;");
    expect(block(PAGE_HEADER)).toContain("proxy_read_timeout 3s;");
  });

  it("falls back to the plain shell when the API or the shell is unavailable", () => {
    const pages = block(PAGE_HEADER);
    expect(pages).toContain("proxy_intercept_errors on;");
    expect(pages).toContain("error_page 502 503 504 = @spa_shell;");
    expect(pages).not.toMatch(/error_page[^;]*\b(404|410)\b/);
    expect(block("location @spa_shell")).toContain("rewrite ^ /index.html break;");
  });

  it("proxies the crawl and icon files to /api/seo", () => {
    const files = block("location ~ ^/(?<crawl_file>");
    for (const name of ["robots\\.txt", "sitemap\\.xml", "favicon\\.svg", "manifest\\.webmanifest"]) {
      expect(files).toContain(name);
    }
    expect(files).toContain("proxy_pass $api_upstream/api/seo/$crawl_file;");
    // the favicons and the apple-touch-icon are static files of the web image, not API routes
    expect(config).not.toContain("location = /apple-touch-icon.png");
    expect(block("location ~ ^/icons/")).toContain("proxy_pass $api_upstream/api/seo/icons/$icon_name;");
  });

  it("marks private routes noindex in both languages, still serving the shell", () => {
    const entries = mapEntries("map $uri $private_route_robots");
    const isNoindex = (uri: string) => entries.some(([regex]) => regex.test(uri));
    const privateStarts = ["dashboard", "onboarding", "sign-in", "sign-up", "verify-email", "forgot-password", "reset-password", "admin", "owner", "my", "invite", "p"];
    for (const route of claimed) {
      const isPrivate = privateStarts.includes(route.split("/")[0] ?? "") || route.endsWith("/contributions") && route.startsWith("roadmaps");
      for (const lang of ["ar", "en"] as const) {
        expect(isNoindex(sample(route, lang)), sample(route, lang)).toBe(isPrivate);
      }
    }
    expect(isNoindex("/p/sometoken")).toBe(true);
    expect(isNoindex("/en/p/sometoken")).toBe(true);
    const client = block("location @client_route");
    expect(client).toContain("add_header X-Robots-Tag $robots_value always;");
    expect(client).toContain("try_files /index.html =404;");
  });

  it("answers unknown routes with the shell and status 404 (no soft 404), never indexed", () => {
    expect(config).toContain("error_page 404 /index.html;");
    expect(block("location @client_route")).toMatch(/if \(\$client_route_known = 0\) \{\s*return 404;/);
    expect(block("location / {")).toContain("try_files $uri @client_route;");
    expect(block("location = /index.html")).toContain("add_header X-Robots-Tag $shell_robots always;");
    expect(block("map $status $shell_robots")).toContain('404 "noindex";');
  });
});
