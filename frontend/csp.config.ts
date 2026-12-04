/**
 * The web app's Content-Security-Policy and security headers (spec feature 3 "Web server CSP").
 *
 * Built from MEDIA_BASE_URL and MEDIA_ALLOWED_HOSTS so images, video and embeds load only from
 * the configured media hosts (README.md "Media"). `vite preview` (and so e2e) sends the
 * production policy; `vite dev` adds only what HMR needs. The nginx image renders the same
 * policy (feature 4), and a test compares the two.
 */

export interface MediaHosts {
  /** `MEDIA_BASE_URL`, an https URL; only its origin is used. */
  mediaBaseUrl: string;
  /** `MEDIA_ALLOWED_HOSTS`, a comma list of bare host names (embeds such as YouTube). */
  mediaAllowedHosts: string;
}

/** The media origin plus each allowed host as an https origin, in a stable order. */
export function mediaSources({ mediaBaseUrl, mediaAllowedHosts }: MediaHosts): string[] {
  const base = new URL(mediaBaseUrl);
  if (base.protocol !== "https:") {
    throw new Error("MEDIA_BASE_URL must be an https URL");
  }
  const embeds = mediaAllowedHosts
    .split(",")
    .map((host) => host.trim().toLowerCase())
    .filter((host) => host !== "")
    .map((host) => `https://${host}`);
  return [base.origin, ...embeds.filter((origin) => origin !== base.origin)];
}

/** Host names the browser may load media from (used by the e2e foreign-host check). */
export function mediaHostNames(hosts: MediaHosts): string[] {
  return mediaSources(hosts).map((origin) => new URL(origin).hostname);
}

/** The production CSP: same-origin everything, media and embeds only from the media hosts. */
export function buildCsp(hosts: MediaHosts): string {
  const media = mediaSources(hosts).join(" ");
  const embeds = mediaSources(hosts).slice(1).join(" ");
  return [
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self'",
    `img-src 'self' data: ${media}`,
    `media-src ${media}`,
    `frame-src ${embeds || "'none'"}`,
    "font-src 'self'",
    "connect-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
  ].join("; ");
}

/** The dev-server CSP: the production policy plus inline scripts and styles and `ws:` for HMR. */
export function buildDevCsp(hosts: MediaHosts): string {
  return buildCsp(hosts)
    .replace("script-src 'self'", "script-src 'self' 'unsafe-inline'")
    .replace("style-src 'self'", "style-src 'self' 'unsafe-inline'")
    .replace("connect-src 'self'", "connect-src 'self' ws:");
}

/** Every header the web server sends with each response. */
export function securityHeaders(csp: string): Record<string, string> {
  return {
    "Content-Security-Policy": csp,
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "X-Frame-Options": "DENY",
  };
}
