"""Find feature routers, models and seeds by package scan, so no central list exists.

A feature is a subpackage of `app` other than `core` (README.md "Feature folders").
"""

import heapq
import importlib
import importlib.util
import pkgutil
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from types import ModuleType

from fastapi import APIRouter
from sqlalchemy.orm import Session

SHARED_PACKAGE = "core"


def _features(package: str) -> Iterator[str]:
    """Feature names under `package`, sorted for a stable OpenAPI document and seed order."""
    root = importlib.import_module(package)
    names = (info.name for info in pkgutil.iter_modules(root.__path__) if info.ispkg)
    yield from sorted(name for name in names if name != SHARED_PACKAGE)


def _feature_module(package: str, feature: str, module: str) -> ModuleType | None:
    name = f"{package}.{feature}.{module}"
    if importlib.util.find_spec(name) is None:
        return None
    return importlib.import_module(name)


def discover_routers(package: str = "app") -> list[APIRouter]:
    """The `router` of every feature that has a `router.py`."""
    routers: list[APIRouter] = []
    for feature in _features(package):
        module = _feature_module(package, feature, "router")
        if module is None:
            continue
        router = getattr(module, "router", None)
        if not isinstance(router, APIRouter):
            raise TypeError(f"{module.__name__} must define `router: APIRouter`")
        routers.append(router)
    return routers


def discover_models(package: str = "app") -> None:
    """Import the core tables and every feature's `models.py`, filling `Base.metadata`."""
    importlib.import_module("app.core.models")
    for feature in _features(package):
        _feature_module(package, feature, "models")


@dataclass(frozen=True)
class SeedStep:
    """One feature's seed: `run(session)` upserts its sample data on stable natural keys."""

    feature: str
    depends_on: tuple[str, ...]
    run: Callable[[Session], None]


class SeedOrderError(RuntimeError):
    """Seeds depend on an unknown feature or on each other in a cycle."""


def _seed_steps(package: str) -> dict[str, SeedStep]:
    steps: dict[str, SeedStep] = {}
    for feature in _features(package):
        module = _feature_module(package, feature, "seed")
        if module is None:
            continue
        run = getattr(module, "seed", None)
        if not callable(run):
            raise TypeError(f"{module.__name__} must define `seed(session) -> None`")
        depends_on = tuple(getattr(module, "DEPENDS_ON", ()))
        steps[feature] = SeedStep(feature=feature, depends_on=depends_on, run=run)
    return steps


def _check_dependencies_exist(steps: dict[str, SeedStep]) -> None:
    for step in steps.values():
        unknown = sorted(set(step.depends_on) - steps.keys())
        if unknown:
            raise SeedOrderError(f"Seed {step.feature!r} depends on unknown seeds: {unknown}")


def discover_seeds(package: str = "app") -> list[SeedStep]:
    """Every feature seed in dependency order (`DEPENDS_ON`), ties broken by feature name."""
    steps = _seed_steps(package)
    _check_dependencies_exist(steps)
    waiting = {name: set(step.depends_on) for name, step in steps.items()}
    ready = [name for name, deps in waiting.items() if not deps]
    heapq.heapify(ready)
    ordered: list[SeedStep] = []
    while ready:
        name = heapq.heappop(ready)
        ordered.append(steps[name])
        for other, deps in waiting.items():
            if name in deps:
                deps.discard(name)
                if not deps:
                    heapq.heappush(ready, other)
    if len(ordered) < len(steps):
        cyclic = sorted(set(steps) - {step.feature for step in ordered})
        raise SeedOrderError(f"Seeds depend on each other in a cycle: {cyclic}")
    return ordered
