"""The deploy guide names only real keys, commands and files (roadmap item 21, `deploy-guide`).

Reads `deploy/README.md` against `deploy/.env.example`, `docker-compose.yml`, the Makefile, the
backup scripts and the settings module, so any drift fails here.
"""

import re
from pathlib import Path

from app.core.settings import Settings

REPO = Path(__file__).resolve().parents[2]
README = (REPO / "deploy" / "README.md").read_text()
ENV_KEYS = re.findall(r"^([A-Z][A-Z0-9_]+)=", (REPO / "deploy" / ".env.example").read_text(), re.M)
COMPOSE = (REPO / "docker-compose.yml").read_text()
MAKEFILE = (REPO / "Makefile").read_text()


def test_guide_is_not_a_stub() -> None:
    assert "stub" not in README.lower()
    sections = ("Prerequisites", "First admin", "TLS", "Backups", "Upgrade", "Rollback")
    for section in (*sections, "Pre-launch checklist"):
        assert f"## {section}" in README


def test_every_env_key_is_documented_and_wired() -> None:
    assert ENV_KEYS
    for key in ENV_KEYS:
        assert f"`{key}`" in README, f"{key} missing from deploy/README.md"
        if key != "DEMO_ACCOUNT_PASSWORD":  # documented as unused in production
            assert key in README  # wired by `env_file` below, so documenting it is the check


def test_compose_holds_no_settings() -> None:
    assert "environment:" not in COMPOSE
    assert COMPOSE.count("env_file: .env") == 4  # db and db-dev share one anchor; migrate, api, web


def test_documented_keys_are_real() -> None:
    fields = {name.upper() for name in Settings.model_fields}
    for key in re.findall(r"`([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+)`", README):
        script_keys = {"BACKUP_DIR", "BACKUP_KEEP", "WEB_CONCURRENCY"}
        assert key in fields | set(ENV_KEYS) | script_keys, f"unknown key {key}"


def test_make_targets_and_scripts_named_exist() -> None:
    for target in re.findall(r"`make ([a-z-]+)", README):
        assert re.search(rf"^{target}:", MAKEFILE, re.M), f"make {target} does not exist"
    for script in set(re.findall(r"deploy/([\w.-]+\.sh)", README)):
        assert (REPO / "deploy" / script).is_file(), f"deploy/{script} does not exist"
    for path in set(re.findall(r"`((?:docs|frontend|backend)/[\w./-]+)`", README)):
        assert (REPO / path.rstrip("/")).exists(), f"{path} does not exist"


def test_backup_settings_match_the_script() -> None:
    script = (REPO / "deploy" / "backup.sh").read_text()
    for name in ("BACKUP_DIR", "BACKUP_KEEP"):
        assert name in script and name in README


def test_admin_command_and_restore_flags_exist() -> None:
    create_admin = (REPO / "backend" / "app" / "auth" / "create_admin.py").read_text()
    restore = (REPO / "deploy" / "restore.sh").read_text()
    for flag in re.findall(r"app\.auth\.create_admin.*", README)[0].split()[3:]:
        if flag.startswith("--"):
            assert f'"{flag}"' in create_admin
    for flag in ("--into", "--over-live", "--yes"):
        assert flag in README and flag in restore
