# Ticketmaster — Project Rules

This file is the authoritative set of rules for working in this repository.
Always follow it. When in doubt, ask the user before making a structural change.

## Repository layout

```
backend/                 # FastAPI — Clean Architecture (3 layers)
├── main.py              # App entry point + lifespan tasks
├── domain/              # Layer 3 — pure, NO dependencies
│   ├── entities/        # Plain dataclasses (mirror the ORM schema) + status constants
│   └── interfaces/      # Protocol ports (structural typing)
│       ├── repositories/   # user, venue, performer, event, ticket, booking
│       └── services/       # payment, security, seat bus, cache/lock
├── application/         # Layer 2 — depends ONLY on domain
│   ├── dto/             # Frozen dataclasses crossing the use-case boundary
│   ├── services/        # auth, venue, performer, event, ticket, booking,
│   │                    #   + booking_sweeper, event_cache
│   └── exceptions.py
├── infrastructure/      # Layer 1 — concrete adapters (SQLAlchemy, Redis, Stripe, JWT)
│   ├── database/
│   │   ├── models/          # ORM models (SQLAlchemy)
│   │   ├── repository/      # Repo adapters implementing domain protocols
│   │   └── mappers.py       # ORM → domain ONLY
│   ├── cache/           # Redis / noop KV + lock
│   ├── events/          # Redis seat bus + SSE
│   ├── external/stripe.py   # Stripe client (satisfies PaymentGateway)
│   ├── config.py        # pydantic-settings
│   └── security.py      # SecurityService (satisfies the security port)
├── interfaces/          # Layer 0 — FastAPI wiring (outer adapter / composition root)
│   ├── api/
│   │   ├── deps.py              # Composition root (builds concrete adapters)
│   │   ├── mappers.py           # domain → response schemas ONLY
│   │   ├── exception_handlers.py
│   │   └── v1/                  # auth, me, venues, performers, events, bookings
│   └── schemas/generated.py     # Pydantic from OpenAPI contract
├── scripts/seed.py
└── tests/               # unit/ · integration/ · concurrency/
```

`frontend/` is a separate Next.js app. `frontend/yay/` is an unrelated nested
git repo — NEVER stage or touch it.

---

## HARD RULE — Clean Architecture dependency matrix

This rule is enforced automatically by `backend/scripts/check_architecture.py`.
After ANY backend change, run `uv run poe arch-check` (also in pre-commit and CI).
A violation fails the build.

| Layer             | May import                              | FORBIDDEN                          |
|-------------------|-----------------------------------------|------------------------------------|
| `domain/`         | stdlib, `domain.*`                      | `application`, `infrastructure`, `interfaces` |
| `application/`    | stdlib, `domain.*`, `application.*`     | `infrastructure`, `interfaces` (incl. `interfaces.schemas`) |
| `infrastructure/` | stdlib, `domain.*`, `application.*`, `infrastructure.*` | `interfaces`, `main` |
| `interfaces/`     | everything (outer adapter)              | —                                  |
| `main.py`         | everything (entry point)                | —                                  |

Consequences you MUST respect:

- `application/` never imports `infrastructure.*` or `interfaces.schemas.*`.
  If `application` needs a capability that lives in `infrastructure`
  (DB, Redis, Stripe, JWT, config), define a **Protocol port** in
  `domain/interfaces/services/` (or a repository port) and let the caller /
  composition root inject the concrete adapter.
- `domain/` is pure: no SQLAlchemy, no FastAPI, no Pydantic, no settings.
  Status/state strings live as module constants inside the entity file.
- `infrastructure/` never imports `interfaces.*` or `main`.
- The ONLY place that imports `infrastructure.*` concrete classes into the
  web layer is `interfaces/api/deps.py` (the composition root). Routers use
  `Depends(get_*)` from `deps.py` — they do not import infra directly.

---

## Where new code goes

| You want to add…                 | Put it in                                             | Shape |
|----------------------------------|-------------------------------------------------------|-------|
| Entity / status constant         | `domain/entities/<name>.py` + re-export in `__init__.py` | `@dataclass`, plain fields |
| Port (capability)                | `domain/interfaces/services/<name>.py`                | `Protocol` with method stubs |
| Repository port                  | `domain/interfaces/repositories/<name>_repository.py` | `Protocol`, typed against `domain.entities` |
| Use case / service               | `application/services/<name>_service.py`              | `@dataclass` + `execute(...)` |
| DTO crossing the boundary        | `application/dto/<name>.py` (frozen dataclass)        | `frozen=True` |
| Repository adapter (concrete)    | `infrastructure/database/repository/<name>_repository.py` | `@dataclass(db: Session)`, implements the Protocol, maps via mappers |
| ORM model                        | `infrastructure/database/models/<name>.py`            | SQLAlchemy `Mapped`/`mapped_column` |
| Router / endpoint                | `interfaces/api/v1/<name>.py` + register in `v1/__init__.py` | uses `Depends(get_*)` + `interfaces/api/mappers.py` |
| Response schema                  | `contracts/openapi.yaml` → regenerate `interfaces/schemas/generated.py` | do NOT hand-edit the generated file |
| Migration                        | `backend/migrations/` via `uv run alembic`            | — |

### Service signature conventions
- `execute()` takes **primitives / DTOs / repository ports**, never Pydantic
  request bodies. Routers translate Pydantic → primitives before calling.
- Config values (hold duration, currency, flags) are passed as constructor
  params, not imported from `infrastructure.config`.
- Return domain entities; never ORM models.

### Mapper split (one direction each)
- `infrastructure/database/mappers.py`: ORM → domain ONLY (`*_to_domain`).
- `interfaces/api/mappers.py`: domain → response schema ONLY (`to_*_response`).
- Never map response → domain or domain → ORM.

### Repositories
- Receive/return domain entities. On save: `model = db.get(Model, entity.id)`,
  create if missing, copy fields, `commit()` + `refresh()`, then return
  `*_to_domain(model)`.
- `SeatUnavailableError` lives in `domain/interfaces/repositories/ticket_repository.py`.

---

## Conventions

- Python 3.12, type hints everywhere. Run `mypy` — it is strict.
- Line length 100. Imports sorted (ruff isort).
- **No comments** unless they explain non-obvious "why" (e.g. transaction/rollback order).
- Use `field(default_factory=...)` for mutable defaults; `datetime.now(UTC)` for timestamps.
- Naming: modules snake_case; routers plural (`venues`, `events`, `bookings`).
- Status/state are plain strings via module constants (e.g. `TICKET_AVAILABLE`,
  `BOOKING_RESERVED`, `EVENT_ACTIVE`), NOT `Enum`.

---

## Verification (run from `backend/`)

```bash
uv run ruff check .                # lint
uv run ruff format --check .       # formatting
uv run poe arch-check              # clean-architecture import gate  ← MANDATORY
uv run mypy .                      # typecheck
uv run pytest                      # tests (140)
```

All of these must pass after any backend change. Lint/format/arch-check are
also enforced by the pre-commit hook and CI (GitHub Actions).

## Frontend

- Next.js 14 App Router + TypeScript + Tailwind, Bun as the package manager.
- Verify with `bun run lint`, `bun run typecheck`, `bun run test`, `bun run build`.
- Do not modify `frontend/yay/`.
