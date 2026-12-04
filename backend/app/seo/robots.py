"""`robots.txt`: what crawlers stay out of, and where the sitemap is."""

from app.core.settings import Settings

# Private and app-internal prefixes, each also under `/en/`. Public pages stay crawlable.
DISALLOWED = (
    "/api/",
    "/dashboard",
    "/my/",
    "/owner",
    "/admin",
    "/onboarding",
    "/sign-in",
    "/sign-up",
    "/verify-email",
    "/forgot-password",
    "/reset-password",
    "/invite/",
    "/p/",
)


def build_robots(settings: Settings) -> str:
    """The text of `robots.txt` for `settings.public_base_url`."""
    lines = ["User-agent: *"]
    for prefix in DISALLOWED:
        lines.append(f"Disallow: {prefix}")
        if prefix != "/api/":
            lines.append(f"Disallow: /en{prefix}")
    lines += ["", f"Sitemap: {settings.public_base_url}/sitemap.xml", ""]
    return "\n".join(lines)
