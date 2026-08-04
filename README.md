# 🎟️ Ticketmaster Clone

<p align="center">
  <img src="https://img.shields.io/badge/Next.js-14-000000?style=for-the-badge&logo=next.js&logoColor=white" alt="Next.js" />
  <img src="https://img.shields.io/badge/FastAPI-0.141-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/TypeScript-5.5-3178C6?style=for-the-badge&logo=typescript&logoColor=white" alt="TypeScript" />
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/PostgreSQL-16-316192?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/Redis-7-DC382D?style=for-the-badge&logo=redis&logoColor=white" alt="Redis" />
  <img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker" />
  <img src="https://img.shields.io/badge/Bun-1.1-000000?style=for-the-badge&logo=bun&logoColor=white" alt="Bun" />
  <img src="https://img.shields.io/badge/uv-0.4-DE5FE9?style=for-the-badge&logo=uv&logoColor=white" alt="uv" />
</p>

> **A full-stack ticket booking platform** with real-time seat selection, secure checkout and a live seat map streamed over Server-Sent Events.

---

## 📋 Table of Contents

- [✨ Features](#-features)
- [🏗️ Architecture](#️-architecture)
- [🧱 Tech Stack](#-tech-stack)
- [📁 Project Structure](#-project-structure)
- [🚀 Quick Start](#-quick-start)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Running Locally](#running-locally)
  - [Mock Mode](#mock-mode)
  - [Payments](#payments)
- [⚙️ Configuration](#️-configuration)
- [🔌 API](#-api)
- [🧪 Testing & CI](#-testing--ci)
- [📄 License](#-license)

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🔐 **Authentication** | Register / login with JWT access tokens and bcrypt password hashing |
| 🎪 **Event Catalog** | Browse events with full-text search (PostgreSQL `tsvector` + trigram index), genre and date filters, infinite scrolling |
| 🏟️ **Venues & Performers** | Venue profiles with seat maps and performer catalog |
| 🪑 **Interactive Seat Map** | Section / row / seat picker with per-section pricing |
| ⏳ **Ticket Holds** | Seats are reserved for a configurable hold window (default 10 min); a background sweeper releases expired holds automatically |
| 💳 **Checkout & Payments** | Stripe Checkout integration, with a **dev-simulation mode** for local testing (no real Stripe account needed) |
| 📡 **Real-time Seat Map** | Seats stream live over **SSE** — when another user takes a seat, it's dropped from your selection with a toast notification; a pulsing "Live" badge shows connection status |
| 🎫 **My Bookings** | View your bookings and cancel an unpaid reservation to release the seats |
| 🧪 **Mock Mode** | Run the frontend fully offline with **MSW** mocks, including a simulated SSE stream |

---

## 🏗️ Architecture

```
┌─────────────┐        ┌──────────────┐        ┌──────────────┐
│  🌐 Next.js │──────▶ │  ⚡ FastAPI  │──────▶ │  🐘 PostgreSQL│
│   Frontend  │   REST │   Backend    │  SQL   │   (Primary)  │
│  (App Router)│       │(Clean Arch)  │        │              │
└─────────────┘        └──────┬───────┘        └──────────────┘
      │  SSE (EventSource)     │ ▲                    ▲
      └───────────────┐        │ └─ Redis cache       │
                      ▼        │   (event detail)     │
               ┌───────────────┴───────┐              │
               │  🟥 Redis  Pub/Sub    │              │
               │  seat event bus       │              │
               └───────────────▲───────┘              │
                               │                      │
                        💳 Stripe / localstripe ──────┘
```

**Key Flows:**

| Flow | Path |
|------|------|
| 👀 Browse & search events | `Next.js → FastAPI → PostgreSQL` (read-through Redis cache for event detail) |
| 🪑 Pick seats & book | `Next.js → FastAPI → PostgreSQL` (row-level locking prevents double-booking) |
| ⏳ Hold lifecycle | FastAPI sweeper releases expired holds; publishes seat events |
| 📡 Live seat updates | `FastAPI publishes → Redis Pub/Sub → SSE endpoint → Next.js EventSource` |
| 💳 Payment | `Next.js → FastAPI → Stripe (or localstripe in dev)` → webhook confirms booking |

### Backend Layering

The backend is a strict 3-layer Clean Architecture with **ports & adapters** (Dependency Inversion):

```
interfaces/  ──▶  application/  ──▶  domain/
 (FastAPI,       (use cases,        (entities +
  composition      DTOs)              Protocol ports)
  root deps.py)
     │
     └──────▶ infrastructure/  (concrete adapters: SQLAlchemy, Redis, Stripe, JWT)
```

- `domain/` is pure Python — entities + `Protocol` ports only. No SQLAlchemy, FastAPI, or settings.
- `application/` implements use cases and depends **only** on `domain`. It never imports `infrastructure` or `interfaces.schemas` — capabilities like Stripe, JWT or Redis are injected via `Protocol` ports (`PaymentGateway`, `SecurityService`, `SeatEventBus`, …).
- `infrastructure/` provides concrete adapters that *structurally* satisfy the ports (no inheritance required).
- `interfaces/` is the outer adapter: `deps.py` is the composition root that wires concrete adapters into the use cases; routers use `Depends(get_*)` and the `interfaces/api/mappers.py` response mappers.

**The dependency matrix is machine-enforced**: `backend/scripts/check_architecture.py` (run via `uv run poe arch-check`, also in pre-commit and CI) fails the build on any forbidden import (e.g. `application → infrastructure`).

---

## 🧱 Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Frontend** | ![Next.js](https://img.shields.io/badge/Next.js-14-000000?logo=next.js) ![React](https://img.shields.io/badge/React-18-61DAFB?logo=react) ![TypeScript](https://img.shields.io/badge/TypeScript-5.5-3178C6?logo=typescript) ![Tailwind](https://img.shields.io/badge/Tailwind-3.4-06B6D4?logo=tailwindcss) | SSR App Router, type-safe UI |
| **State & Data** | ![TanStack Query](https://img.shields.io/badge/TanStack_Query-5-FF4154) ![Zustand](https://img.shields.io/badge/Zustand-5-764ABC) ![React Hook Form](https://img.shields.io/badge/React_Hook_Form-7-EC5990) ![Zod](https://img.shields.io/badge/Zod-3-3E67B1) | Server state caching, client state, forms & validation |
| **Backend** | ![FastAPI](https://img.shields.io/badge/FastAPI-0.141-009688?logo=fastapi) ![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python) | Async API, Pydantic validation |
| **Database** | ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-316192?logo=postgresql) | ACID storage, full-text search |
| **ORM & Migrations** | ![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-CC3333?logo=sqlalchemy) ![Alembic](https://img.shields.io/badge/Alembic-1.18-3178C6) | Async ORM, schema migrations |
| **Cache & Messaging** | ![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis) | Event detail cache, seat event Pub/Sub bus, distributed lock |
| **Payments** | ![Stripe](https://img.shields.io/badge/Stripe-11-635BFF?logo=stripe) | Checkout & webhooks (localstripe for dev) |
| **Security** | JWT + bcrypt | Auth tokens, password hashing |
| **API Contract** | OpenAPI (contract-first) | Single `contracts/openapi.yaml` generates Pydantic + TypeScript types |
| **Testing** | ![Pytest](https://img.shields.io/badge/Pytest-9-C21325?logo=pytest) ![Vitest](https://img.shields.io/badge/Vitest-4-6E9F18?logo=vitest) ![MSW](https://img.shields.io/badge/MSW-2-FF6A33) | Backend unit/integration/concurrency tests, frontend component & hook tests, API mocking |
| **Tooling** | ![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker) ![uv](https://img.shields.io/badge/uv-0.4-DE5FE9?logo=uv) ![Bun](https://img.shields.io/badge/Bun-1.1-000000?logo=bun) | Containerization, Python & JS package management |
| **CI/CD** | GitHub Actions | Lint, typecheck, tests and build on push / PR |

---

## 📁 Project Structure

```
ticketmaster/
├── docker-compose.yml       # PostgreSQL, Redis, localstripe
├── contracts/
│   └── openapi.yaml         # API contract (single source of truth)
│
├── backend/                 # FastAPI — Clean Architecture (3 layers)
│   ├── main.py              # App entry point + lifespan tasks
│   ├── domain/              # Layer 3 — pure, no dependencies
│   │   ├── entities/        # Dataclass entities (+ status constants)
│   │   └── interfaces/      # Protocol ports
│   │       ├── repositories/  # user, venue, performer, event, ticket, booking
│   │       └── services/      # payment, security, seat bus, cache/lock
│   ├── application/         # Layer 2 — depends only on domain
│   │   ├── dto/             # Frozen DTOs (e.g. CheckoutResult)
│   │   ├── services/        # auth, venue, performer, event, ticket, booking,
│   │   │                    #   + booking sweeper + event cache
│   │   └── exceptions.py
│   ├── infrastructure/      # Layer 1 — concrete adapters (SQLAlchemy, Redis, Stripe)
│   │   ├── database/
│   │   │   ├── models/      # ORM models
│   │   │   ├── repository/  # repo adapters (implement the ports)
│   │   │   └── mappers.py   # ORM → domain ONLY
│   │   ├── cache/  events/  external/  config.py  security.py
│   ├── interfaces/          # Layer 0 — FastAPI wiring (composition root)
│   │   ├── api/
│   │   │   ├── deps.py      # composition root (builds concrete adapters)
│   │   │   ├── mappers.py   # domain → response schemas ONLY
│   │   │   ├── exception_handlers.py
│   │   │   └── v1/          # auth, me, venues, performers, events, bookings
│   │   └── schemas/generated.py   # Pydantic from OpenAPI contract
│   ├── scripts/check_architecture.py  # dependency-matrix gate (uv run poe arch-check)
│   ├── scripts/seed.py
│   ├── migrations/          # Alembic
│   └── tests/               # unit/ · integration/ · concurrency/
│
└── frontend/                # Next.js 14 App Router
    ├── app/                 # Pages: home, event detail, booking, auth, my bookings
    ├── components/          # booking-flow, seat-map, search, ui
    ├── hooks/               # useEvent, useBooking, useSeatStream, ...
    ├── lib/                 # API client, seat-stream client, seat selection
    ├── mocks/               # MSW handlers + browser worker
    └── types/               # Generated TS types from the OpenAPI contract
```

---

## 🚀 Quick Start

### Prerequisites

| Tool | Version | Why |
|------|---------|-----|
| [Docker](https://www.docker.com/products/docker-desktop/) | Latest | Run PostgreSQL, Redis & localstripe |
| [Python](https://www.python.org/) | 3.12+ | FastAPI backend |
| [uv](https://docs.astral.sh/uv/) | Latest | Python package manager |
| [Bun](https://bun.sh/) | 1.1+ | JavaScript runtime & package manager |

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/huytuchim789/ticketmaster.git
cd ticketmaster

# 2. Start infrastructure (PostgreSQL + Redis + localstripe)
docker compose up -d

# 3. Setup the backend
cd backend
cp .env.example .env
uv sync                                  # Install Python dependencies
uv run alembic upgrade head              # Run database migrations
uv run python scripts/seed.py            # Seed demo data (optional)

# 4. Setup the frontend
cd ../frontend
bun install                              # Install JS dependencies
```

### Running Locally

```bash
# Terminal 1: Backend
cd backend
uv run uvicorn main:app --reload --port 8000

# Terminal 2: Frontend
cd frontend
bun run dev
```

| Service | URL |
|---------|-----|
| 🌐 Frontend | http://localhost:3000 |
| 🚀 Backend API | http://localhost:8000 |
| 📖 Swagger Docs | http://localhost:8000/docs |
| 🔄 ReDoc Docs | http://localhost:8000/redoc |

### Mock Mode

Run the frontend without the backend — MSW intercepts every request, including the live seat stream:

```bash
cd frontend
bun run dev:mock        # → http://localhost:3000 (no backend needed)
```

### Payments

By default the backend runs in **dev-simulation mode** — set `PAYMENT_SIMULATE_DEV=true` and checkout completes instantly without a real Stripe account. Stripe Checkout sessions can also be run against `localstripe` (already in `docker-compose.yml`):

```bash
cd backend
uv run poe stripe-mock   # start localstripe
```

---

## ⚙️ Configuration

Backend settings are read from `backend/.env` (see `backend/.env.example`):

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql+psycopg://ticketmaster:ticketmaster@localhost:5432/ticketmaster` | PostgreSQL connection string |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection string |
| `JWT_SECRET_KEY` | — | Secret used to sign JWT tokens (set in production) |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `JWT_EXPIRE_MINUTES` | `60` | Access token lifetime |
| `HOLD_DURATION_MINUTES` | `10` | How long reserved seats stay held before release |
| `SWEEP_INTERVAL_SECONDS` | `60` | How often the sweeper checks for expired holds |
| `STRIPE_API_KEY` | `sk_test_localstripe` | Stripe API key |
| `STRIPE_API_BASE` | `http://localhost:8420` | Stripe base URL (localstripe in dev) |
| `STRIPE_WEBHOOK_SECRET` | — | Stripe webhook signing secret |
| `PAYMENT_SIMULATE_DEV` | `false` | Simulate successful payment instead of Stripe Checkout |

Frontend settings (see `frontend/.env.local`):

| Variable | Default | Description |
|----------|---------|-------------|
| `NEXT_PUBLIC_API_BASE_URL` | `/api/v1` | Backend API base URL |
| `NEXT_PUBLIC_ENABLE_MOCK` | `false` | Enable MSW mock mode (`bun run dev:mock` sets this) |

---

## 🔌 API

The API is **contract-first**: `contracts/openapi.yaml` is the single source of truth, and generated artifacts are committed:

- Backend: `interfaces/schemas/generated.py` (via `datamodel-codegen`, `uv run poe generate-schemas`)
- Frontend: `types/api-types.ts` (via `openapi-typescript`, `bun run generate:types`)

**Endpoints:**

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/v1/auth/register` | Create an account |
| `POST` | `/api/v1/auth/login` | Log in, receive a JWT |
| `GET` | `/api/v1/auth/me` | Current user |
| `GET` | `/api/v1/venues` `/performers` `/events` | Catalog listings (search / filters / pagination) |
| `GET` | `/api/v1/events/{eventId}` | Event detail (cached) |
| `GET` | `/api/v1/events/{eventId}/tickets` | Seats for an event |
| `GET` | `/api/v1/events/{eventId}/tickets/stream` | **SSE** — live seat updates |
| `POST` | `/api/v1/bookings` | Create a booking (holds seats) |
| `GET` | `/api/v1/bookings` | My bookings |
| `GET` | `/api/v1/bookings/{bookingId}` | Booking detail |
| `POST` | `/api/v1/bookings/{bookingId}/checkout` | Start checkout |
| `POST` | `/api/v1/bookings/{bookingId}/pay` | Confirm payment |
| `DELETE` | `/api/v1/bookings/{bookingId}` | Cancel a booking, release seats |

Interactive docs are available at **http://localhost:8000/docs**.

---

## 🧪 Testing & CI

### Backend (`pytest` — 140 tests)

```bash
cd backend
uv run ruff check .                  # lint
uv run ruff format --check .         # formatting
uv run poe arch-check                # clean-architecture import gate
uv run mypy .                        # typecheck
uv run pytest                        # unit + integration + concurrency tests
```

### Frontend (`vitest` — 53 tests)

```bash
cd frontend
bun run lint                         # ESLint
bun run typecheck                    # tsc --noEmit
bun run test                         # Vitest (components, hooks, seat-stream lib)
bun run build                        # production build
```

### CI (GitHub Actions)

- **Backend CI**: ruff lint + format, clean-architecture import gate, mypy, pytest against a PostgreSQL service container
- **Frontend CI**: ESLint, typecheck, vitest, production build

---

## 📄 License

For educational purposes only. Not affiliated with or endorsed by Ticketmaster®.
