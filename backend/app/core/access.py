"""Access policies, deny by default (README.md "Auth and access").

A policy is a FastAPI dependency registered with `@access_policy`. Every `/api` route must
depend on at least one (on the route, its router, or through another dependency); the app
factory refuses to start otherwise. Role policies: `app.auth.policies` (`require_student`,
`require_admin`).
"""

from collections.abc import Callable, Iterator

from fastapi import APIRouter
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute

_POLICIES: set[Callable[..., object]] = set()


def access_policy[F: Callable[..., object]](dependency: F) -> F:
    """Mark a dependency as an access policy so routes using it pass the startup check."""
    _POLICIES.add(dependency)
    return dependency


@access_policy
def public() -> None:
    """Anyone may call the route, signed in or not."""


class MissingAccessPolicyError(RuntimeError):
    """An `/api` route declares no access policy."""


def _calls(dependant: Dependant) -> Iterator[Callable[..., object]]:
    for sub in dependant.dependencies:
        if sub.call is not None:
            yield sub.call
        yield from _calls(sub)


def _has_policy(route: APIRoute) -> bool:
    return any(call in _POLICIES for call in _calls(route.dependant))


def ensure_every_route_has_policy(router: APIRouter, prefix: str) -> None:
    """Raise naming the first route of `router` (mounted at `prefix`) without an access policy.

    Router-level `dependencies` count, as FastAPI copies them onto each route. A nested
    `include_router` or websocket route cannot be checked here, so it is refused too.
    """
    for route in router.routes:
        if not isinstance(route, APIRoute):
            raise MissingAccessPolicyError(
                f"Router at {prefix}{router.prefix} has a route that is not a plain API route; "
                "declare every route directly on the feature router"
            )
        if not _has_policy(route):
            methods = ",".join(sorted(route.methods or ()))
            raise MissingAccessPolicyError(
                f"Route {methods} {prefix}{route.path} declares no access policy"
            )
