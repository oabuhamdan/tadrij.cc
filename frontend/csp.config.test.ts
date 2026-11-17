import { describe, expect, it } from "vitest";
import { buildCsp, buildDevCsp, mediaHostNames, securityHeaders } from "./csp.config";

const hosts = {
  mediaBaseUrl: "https://picsum.photos",
  mediaAllowedHosts: "www.youtube-nocookie.com, player.vimeo.com",
};

describe("web CSP", () => {
  it("limits media and embeds to the configured hosts", () => {
    expect(buildCsp(hosts)).toBe(
      [
        "default-src 'self'",
        "script-src 'self'",
        "style-src 'self'",
        "img-src 'self' data: https://picsum.photos https://www.youtube-nocookie.com https://player.vimeo.com",
        "media-src https://picsum.photos https://www.youtube-nocookie.com https://player.vimeo.com",
        "frame-src https://www.youtube-nocookie.com https://player.vimeo.com",
        "font-src 'self'",
        "connect-src 'self'",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "frame-ancestors 'none'",
      ].join("; "),
    );
  });

  it("refuses a media base that is not https", () => {
    expect(() => buildCsp({ ...hosts, mediaBaseUrl: "http://picsum.photos" })).toThrow("https");
  });

  it("blocks frames when no embed host is configured", () => {
    expect(buildCsp({ ...hosts, mediaAllowedHosts: "" })).toContain("frame-src 'none'");
  });

  it("relaxes only scripts, styles and HMR sockets on the dev server", () => {
    const dev = buildDevCsp(hosts);
    expect(dev).toContain("script-src 'self' 'unsafe-inline'");
    expect(dev).toContain("style-src 'self' 'unsafe-inline'");
    expect(dev).toContain("connect-src 'self' ws:");
    const relaxed = dev
      .replace(" 'unsafe-inline'", "")
      .replace(" 'unsafe-inline'", "")
      .replace(" ws:", "");
    expect(relaxed).toBe(buildCsp(hosts));
  });

  it("names the media hosts the e2e harness answers locally", () => {
    expect(mediaHostNames(hosts)).toEqual(["picsum.photos", "www.youtube-nocookie.com", "player.vimeo.com"]);
  });

  it("sends the CSP with the other security headers", () => {
    expect(Object.keys(securityHeaders("x"))).toEqual([
      "Content-Security-Policy",
      "X-Content-Type-Options",
      "Referrer-Policy",
      "X-Frame-Options",
    ]);
  });
});
