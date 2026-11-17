# system

Operational endpoints for the orchestrator, the load balancer and the frontend clock. No tables, no seed.

| Endpoint | Access | Response |
|---|---|---|
| `GET /api/health` | public | 200 `{"status": "ok"}` when `SELECT 1` answers within 2 s (own probe engine with 2 s connect and statement timeouts); otherwise 503 `service_unavailable`. |
| `GET /api/time` | public | 200 `{"now": "<UTC, Z, seconds>", "timezone": "<IANA>", "frozen": bool}` from the app clock (`MASAR_NOW`, `MASAR_TZ`). Under tests: `2026-10-20T14:00:00Z`, `Asia/Amman`, `true`. |

Any other `/api/...` path is a 404 `not_found` envelope (core error handlers).

Files: `router.py` (HTTP only), `service.py` (database probe, clock reading), `schemas.py` (`HealthOut`, `TimeOut`). Tests: `tests/test_system.py`.
