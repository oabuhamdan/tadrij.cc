"""Typed configuration: the only module that reads the environment (README.md "Config")."""

import re
import unicodedata
from datetime import datetime
from functools import lru_cache
from ipaddress import ip_address
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
from sqlalchemy.engine import make_url

REPO_ROOT = Path(__file__).resolve().parents[3]

DEV_SECRET_KEY = "dev-only-insecure-secret-key-do-not-use-in-production"  # noqa: S105 - dev default, refused in production
DEV_DATABASE_PASSWORD = "tadrij-dev"  # noqa: S105 - dev default, refused in production
MIN_SECRET_KEY_LENGTH = 32
DEV_CONTACT_EMAIL = "contact@tadrij.example"  # dev default, refused in production
DEV_MAIL_FROM = "no-reply@tadrij.example"  # dev default, refused in production
DEV_DEMO_ACCOUNT_PASSWORD = "tadrij-demo-password"  # noqa: S105 - dev default, seeded outside production only
DEV_PUBLIC_BASE_URL = "http://localhost:5273"  # dev default, refused in production
DEV_DEMO_INVITATION_TOKEN = "dev-demo-invitation-token-0123456789abcdef"  # noqa: S105 - seeded outside production only
DEMO_INVITATION_TOKEN_PATTERN = re.compile(r"^[A-Za-z0-9_-]{32,128}$")
# Search-console verification tokens: URL-safe characters only, so they sit safely in a meta tag.
VERIFICATION_TOKEN_PATTERN = re.compile(r"^[A-Za-z0-9_-]{0,100}$")
# A Google Analytics 4 measurement ID (`G-` and 6 to 12 capitals or digits), or empty for off.
GA_MEASUREMENT_ID_PATTERN = re.compile(r"(G-[A-Z0-9]{6,12})?")
DEV_WEB_SHELL_URL = "http://127.0.0.1:5273/index.html"  # dev default: the Vite dev server
# Reserved for documentation (RFC 2606): never a real inbox, so refused in production.
_PLACEHOLDER_MAIL_DOMAINS = ("example.com", "example.net", "example.org")

# A lower-case DNS host name (labels of 1 to 63 letters, digits, inner dashes); shared with media.
HOST_NAME = re.compile(
    r"^(?=.{1,253}$)[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)*$"
)
_LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "[::1]", "::1", "0.0.0.0"})  # noqa: S104

CommaList = Annotated[tuple[str, ...], NoDecode]


def _split_commas(value: object) -> object:
    """Accept `a,b,c` from the environment as a tuple of trimmed, non-empty items."""
    if isinstance(value, str):
        return tuple(item.strip() for item in value.split(",") if item.strip())
    return value


def _is_mail_address(value: str) -> bool:
    """One `@`, a non-empty local part, a domain of two or more non-empty labels, no spaces."""
    if value.count("@") != 1 or any(char.isspace() for char in value):
        return False
    local, domain = value.split("@")
    labels = domain.split(".")
    return bool(local) and len(labels) >= 2 and all(labels)


def _is_ip_literal(value: str) -> bool:
    """True for an IPv4 or IPv6 address."""
    try:
        ip_address(value)
    except ValueError:
        return False
    return True


def _is_placeholder_mail(address: str) -> bool:
    """True for the dev default and addresses on documentation domains (`*.example`, ...)."""
    domain = address.rsplit("@", 1)[-1].lower()
    if address == DEV_CONTACT_EMAIL or domain.endswith(".example"):
        return True
    return any(domain == d or domain.endswith("." + d) for d in _PLACEHOLDER_MAIL_DOMAINS)


class Settings(BaseSettings):
    """Every setting of the API, from environment variables and the repo-root `.env`.

    Field checks here apply in every environment; production-only rules live in
    `ensure_safe_for_production`, which the app factory calls.
    """

    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        extra="ignore",
        hide_input_in_errors=True,  # a refused value (maybe a secret) never reaches a log
        frozen=True,
    )

    app_env: Literal["development", "test", "production"] = "development"
    database_url: str = f"postgresql+psycopg://tadrij:{DEV_DATABASE_PASSWORD}@127.0.0.1:5434/tadrij"
    secret_key: str = DEV_SECRET_KEY
    app_now: datetime | None = None
    app_tz: str = "Asia/Amman"
    cors_origins: CommaList = ("http://127.0.0.1:5273", "http://localhost:5273")
    media_base_url: str = "https://picsum.photos"
    media_allowed_hosts: CommaList = (
        "www.youtube-nocookie.com",
        "player.vimeo.com",
        "fastly.picsum.photos",  # where the sample host picsum.photos redirects each image
    )
    max_request_bytes: int = Field(default=1_048_576, ge=1024, le=10 * 1024 * 1024)
    rate_limit_writes_per_minute: int = Field(default=10, ge=1, le=1000)
    # Signed-in writes per account per minute, all routes together (SEC-05).
    rate_limit_account_writes_per_minute: int = Field(default=60, ge=1, le=1000)
    ai_paths_per_minute: int = Field(default=300, ge=1, le=6000)  # calls per AI token per minute
    ai_paths_writes_per_minute: int = Field(
        default=300, ge=1, le=6000
    )  # AI writes per token per minute
    auth_attempts_per_minute: int = Field(default=10, ge=1, le=1000)  # sign-in, sign-up per address
    sign_in_per_email_per_minute: int = Field(default=5, ge=1, le=1000)
    demo_account_password: str = Field(
        default=DEV_DEMO_ACCOUNT_PASSWORD, min_length=8, max_length=128
    )
    trust_proxy_headers: bool = False
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    api_port: int = Field(default=8100, ge=1, le=65535)  # used by `make dev`
    web_port: int = Field(default=5273, ge=1, le=65535)  # used by `make dev`
    contact_email: str = Field(default=DEV_CONTACT_EMAIL, min_length=3, max_length=254)
    # Mail interface of the `contact` feature: smtp (production), outbox (dev), memory (tests).
    mail_backend: Literal["smtp", "outbox", "memory"] = "memory"
    mail_from: str = Field(default=DEV_MAIL_FROM, min_length=3, max_length=254)
    smtp_host: str = Field(default="", max_length=253)
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_security: Literal["starttls", "tls", "none"] = "starttls"
    smtp_username: str = Field(default="", max_length=254)
    smtp_password: str = Field(default="", max_length=1024)
    smtp_timeout_seconds: int = Field(default=10, ge=1, le=30)
    mail_outbox_dir: str = ".mail-outbox"
    # Origin of the public site: the host of the links in invitation mail (ADR 0007).
    public_base_url: str = DEV_PUBLIC_BASE_URL
    # Token of the seeded pending invitation for invitee@tadrij.example (e2e); empty seeds none.
    demo_invitation_token: str = DEV_DEMO_INVITATION_TOKEN
    # Brand shown in page titles, share cards, the favicon and structured data (ADR 0011).
    brand_name_ar: str = Field(default="تدريج", min_length=1, max_length=40)
    brand_name_en: str = Field(default="Tadrij", min_length=1, max_length=40)
    brand_tagline_ar: str = Field(
        default="خرائط تعلّم بالعربية، يرسمها مدرّبون حقيقيون ويمشونها معك.",
        min_length=1,
        max_length=160,
    )
    brand_tagline_en: str = Field(
        default="Learning maps in Arabic, drawn by real trainers who walk them with you.",
        min_length=1,
        max_length=160,
    )
    brand_mark: str = Field(default="ت", min_length=1, max_length=2)  # the favicon's glyph
    # The font drawn into share previews and icons; installed by the API image (fonts-dejavu-core),
    # never stored in the repo. A missing file falls back to Pillow's font in development only.
    og_font_path: str = Field(
        default="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        min_length=1,
        max_length=1024,
    )
    # ADR 0013: empty switches Google Analytics off (dev, e2e); the web CSP follows this key too.
    ga_measurement_id: str = ""
    google_site_verification: str = ""
    bing_site_verification: str = ""
    # The built app shell the API fills with a page's content: an http(s) URL (the web container)
    # or a file path (tests).
    web_shell_url: str = Field(default=DEV_WEB_SHELL_URL, min_length=1, max_length=2048)
    # ADR 0016: Google sign-in is on when both are set, off when both are empty.
    google_client_id: str = Field(default="", max_length=256)
    google_client_secret: str = Field(default="", max_length=256)
    # True once a lawyer has reviewed the Privacy and Terms texts (feature `legal-pages`).
    legal_reviewed: bool = False

    @field_validator("app_now")
    @classmethod
    def _require_offset(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.utcoffset() is None:
            raise ValueError("APP_NOW must be ISO 8601 with a UTC offset")
        return value

    @field_validator("app_now", mode="before")
    @classmethod
    def _empty_means_real_clock(cls, value: object) -> object:
        return None if value == "" else value

    @field_validator("app_tz")
    @classmethod
    def _require_known_zone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError("APP_TZ must be an IANA time zone") from None
        return value

    @field_validator("cors_origins", "media_allowed_hosts", mode="before")
    @classmethod
    def _parse_comma_list(cls, value: object) -> object:
        return _split_commas(value)

    @field_validator("media_base_url")
    @classmethod
    def _require_https_media(cls, value: str) -> str:
        parts = urlsplit(value)
        if parts.scheme != "https" or not parts.hostname or parts.query or parts.fragment:
            raise ValueError("MEDIA_BASE_URL must be an https URL without query or fragment")
        return value.rstrip("/")

    @field_validator("media_allowed_hosts")
    @classmethod
    def _require_bare_hosts(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        hosts = tuple(host.lower() for host in value)
        if not all(HOST_NAME.match(host) for host in hosts):
            raise ValueError("MEDIA_ALLOWED_HOSTS must be bare host names")
        return hosts

    @field_validator("contact_email")
    @classmethod
    def _require_mail_address(cls, value: str) -> str:
        if not _is_mail_address(value):
            raise ValueError("CONTACT_EMAIL must be one address: local part @ dotted domain")
        return value

    @field_validator("mail_from")
    @classmethod
    def _require_mail_from_address(cls, value: str) -> str:
        if not _is_mail_address(value):
            raise ValueError("MAIL_FROM must be one address: local part @ dotted domain")
        return value

    @field_validator("public_base_url")
    @classmethod
    def _require_origin(cls, value: str) -> str:
        parts = urlsplit(value)
        try:
            parts.port  # noqa: B018 - raises on a malformed port
        except ValueError:
            raise ValueError("PUBLIC_BASE_URL must be an http or https origin") from None
        is_origin = (
            parts.scheme in ("http", "https")
            and bool(parts.hostname)
            and "@" not in parts.netloc
            and parts.path in ("", "/")
            and "?" not in value
            and "#" not in value
        )
        if not is_origin:
            raise ValueError("PUBLIC_BASE_URL must be an http or https origin without a path")
        return value.rstrip("/")

    @field_validator("demo_invitation_token")
    @classmethod
    def _require_url_safe_token(cls, value: str) -> str:
        if value and not DEMO_INVITATION_TOKEN_PATTERN.match(value):
            raise ValueError("DEMO_INVITATION_TOKEN must be 32 to 128 URL-safe characters")
        return value

    @field_validator(
        "brand_name_ar", "brand_name_en", "brand_tagline_ar", "brand_tagline_en", "brand_mark"
    )
    @classmethod
    def _require_plain_brand_text(cls, value: str) -> str:
        if value != value.strip() or any(unicodedata.category(c).startswith("C") for c in value):
            raise ValueError("brand texts must be trimmed and free of control characters")
        return value

    @field_validator("google_site_verification", "bing_site_verification")
    @classmethod
    def _require_verification_token(cls, value: str) -> str:
        if not VERIFICATION_TOKEN_PATTERN.match(value):
            raise ValueError("a site verification token is 0 to 100 letters, digits, _ or -")
        return value

    @field_validator("ga_measurement_id")
    @classmethod
    def _require_measurement_id(cls, value: str) -> str:
        if not GA_MEASUREMENT_ID_PATTERN.fullmatch(value):
            raise ValueError("GA_MEASUREMENT_ID must be empty or look like G-XXXXXXXXXX")
        return value

    @field_validator("web_shell_url")
    @classmethod
    def _require_url_or_path(cls, value: str) -> str:
        if "://" not in value:
            return value  # a file path
        parts = urlsplit(value)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            raise ValueError("WEB_SHELL_URL must be an http(s) URL or a file path")
        return value

    @field_validator("smtp_host")
    @classmethod
    def _require_smtp_host(cls, value: str) -> str:
        if value and not (HOST_NAME.match(value.lower()) or _is_ip_literal(value)):
            raise ValueError("SMTP_HOST must be a host name or an IP address")
        return value

    @model_validator(mode="after")
    def _google_keys_come_together(self) -> "Settings":
        if bool(self.google_client_id) != bool(self.google_client_secret):
            raise ValueError("GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET must be set together")
        return self

    @property
    def google_sign_in_enabled(self) -> bool:
        """True when the Google client keys are configured (ADR 0016)."""
        return bool(self.google_client_id)

    @property
    def mail_outbox_path(self) -> Path:
        """The outbox folder; a relative `MAIL_OUTBOX_DIR` resolves against the repo root."""
        path = Path(self.mail_outbox_dir)
        return path if path.is_absolute() else REPO_ROOT / path

    @property
    def zone(self) -> ZoneInfo:
        """The platform time zone (`APP_TZ`)."""
        return ZoneInfo(self.app_tz)

    @property
    def is_production(self) -> bool:
        """True when `APP_ENV=production`."""
        return self.app_env == "production"


class UnsafeConfigurationError(RuntimeError):
    """A setting is refused in production. The message names the key, never its value."""

    def __init__(self, key: str, reason: str) -> None:
        super().__init__(f"Refusing to start in production: {key} {reason}")
        self.key = key


def _is_unsafe_origin(origin: str) -> bool:
    """True unless `origin` is exactly `https://<public host>[:port]` (what browsers send)."""
    parts = urlsplit(origin)
    try:
        parts.port  # noqa: B018 - raises on a malformed port
    except ValueError:
        return True
    host = parts.hostname or ""
    return (
        parts.scheme != "https"
        or not HOST_NAME.match(host)
        or host in _LOCAL_HOSTS
        or "@" in parts.netloc
        or bool(parts.path)
        or "?" in origin
        or "#" in origin
    )


def ensure_safe_for_production(settings: Settings) -> None:
    """Refuse dev defaults and test-only settings when `APP_ENV=production`."""
    if not settings.is_production:
        return
    if settings.secret_key == DEV_SECRET_KEY or len(settings.secret_key) < MIN_SECRET_KEY_LENGTH:
        raise UnsafeConfigurationError(
            "SECRET_KEY", f"must be a random value of at least {MIN_SECRET_KEY_LENGTH} characters"
        )
    if settings.app_now is not None:
        raise UnsafeConfigurationError("APP_NOW", "must be empty (the clock is never frozen)")
    if any(_is_unsafe_origin(origin) for origin in settings.cors_origins):
        raise UnsafeConfigurationError(
            "CORS_ORIGINS", "must list https origins on public hosts only"
        )
    if make_url(settings.database_url).password == DEV_DATABASE_PASSWORD:
        raise UnsafeConfigurationError("DATABASE_URL", "must not use the dev database password")
    if _is_placeholder_mail(settings.contact_email):
        raise UnsafeConfigurationError("CONTACT_EMAIL", "must be a real inbox of the site")
    if not Path(settings.og_font_path).is_file():
        raise UnsafeConfigurationError("OG_FONT_PATH", "must be an installed font file")
    _ensure_mail_is_safe(settings)
    _ensure_invitations_are_safe(settings)


def _ensure_mail_is_safe(settings: Settings) -> None:
    """Production sends through a verified SMTP relay from a real sender address.

    An empty SMTP_HOST is allowed so a site can launch before its relay exists: every send
    then fails as `mail_unavailable` (503) until the relay is configured (user, 2026-12-04).
    """
    if settings.mail_backend != "smtp":
        raise UnsafeConfigurationError("MAIL_BACKEND", "must be smtp")
    if settings.smtp_security == "none":
        raise UnsafeConfigurationError("SMTP_SECURITY", "must be starttls or tls")
    if _is_placeholder_mail(settings.mail_from):
        raise UnsafeConfigurationError("MAIL_FROM", "must be a real sender address")
    if settings.smtp_username and not settings.smtp_password:
        raise UnsafeConfigurationError("SMTP_PASSWORD", "must be set when SMTP_USERNAME is")


def _ensure_invitations_are_safe(settings: Settings) -> None:
    """Invitation links use the real https site; the demo invitation token is never set."""
    host = urlsplit(settings.public_base_url).hostname or ""
    if (
        _is_unsafe_origin(settings.public_base_url)
        or host.endswith(".example")
        or settings.public_base_url == DEV_PUBLIC_BASE_URL
    ):
        raise UnsafeConfigurationError("PUBLIC_BASE_URL", "must be the https origin of the site")
    if settings.demo_invitation_token:
        raise UnsafeConfigurationError("DEMO_INVITATION_TOKEN", "must be empty")


@lru_cache
def get_settings() -> Settings:
    """The process-wide settings, read once from the environment."""
    return Settings()
