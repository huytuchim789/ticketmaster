# 🎟️ Ticketmaster — System Design Deep Dive

<p align="center">
  <img src="https://img.shields.io/badge/Next.js-000000?style=for-the-badge&logo=next.js&logoColor=white" alt="Next.js" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/Redis-DC382D?style=for-the-badge&logo=redis&logoColor=white" alt="Redis" />
  <img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker" />
  <img src="https://img.shields.io/badge/Bun-000000?style=for-the-badge&logo=bun&logoColor=white" alt="Bun" />
  <img src="https://img.shields.io/badge/uv-DE5FE9?style=for-the-badge&logo=uv&logoColor=white" alt="uv" />
</p>

> 🎯 **A hands-on system design implementation of Ticketmaster** — built from scratch to master distributed systems, database internals, and real-world backend patterns.

---

## 📋 Table of Contents

- [🎟️ Ticketmaster — System Design Deep Dive](#-ticketmaster--system-design-deep-dive)
  - [📋 Table of Contents](#-table-of-contents)
  - [✨ What is This?](#-what-is-this)
  - [🏗️ Architecture Overview](#️-architecture-overview)
  - [🧱 Tech Stack](#-tech-stack)
  - [📁 Project Structure](#-project-structure)
  - [🚀 Getting Started](#-getting-started)
    - [Prerequisites](#prerequisites)
    - [Installation](#installation)
    - [Running Locally](#running-locally)
  - [⚙️ Configuration](#️-configuration)
  - [🗄️ Database Design](#️-database-design)
    - [Entity Relationship](#entity-relationship)
    - [🔬 Deep Dives Covered](#-deep-dives-covered)
  - [🧩 System Design Concepts](#-system-design-concepts)
  - [📚 Learning Roadmap](#-learning-roadmap)
  - [🛣️ Roadmap](#️-roadmap)
    - [Phase 0: Foundation ✅](#phase-0-foundation-)
    - [Phase 1: Database Schema \& Migration](#phase-1-database-schema--migration)
    - [Phase 2: Indexing \& Query Optimization](#phase-2-indexing--query-optimization)
    - [Phase 3: Concurrency \& Locking](#phase-3-concurrency--locking)
    - [Phase 4: Database Scaling](#phase-4-database-scaling)
    - [Phase 5: FastAPI \& SQLAlchemy](#phase-5-fastapi--sqlalchemy)
    - [Phase 6: Redis Caching \& Distributed Locking](#phase-6-redis-caching--distributed-locking)
    - [Phase 7: Frontend \& Real-time](#phase-7-frontend--real-time)
    - [Phase 8: Full-text Search \& Elasticsearch](#phase-8-full-text-search--elasticsearch)
  - [🧪 Testing Strategy](#-testing-strategy)
  - [🤝 Contributing](#-contributing)
  - [📄 License](#-license)

---

## ✨ What is This?

This project is a **fully functional Ticketmaster clone** built for **learning system design**. Instead of just reading theory, this repo lets you:

- 🧑‍💻 **Build** a production-grade ticket booking system step by step
- 🗄️ **Deep dive** into PostgreSQL internals: MVCC, row-level locking, GIN indexes, partitioning
- ⚡ **Master** FastAPI with Clean Architecture patterns
- 🔐 **Implement** distributed locking with Redis to prevent double bookings
- 📡 **Explore** real-time seat updates with SSE and virtual waiting queues

> 💡 **Inspired by**: [HelloInterview — Ticketmaster System Design](https://www.hellointerview.com/learn/system-design/problem-breakdowns/ticketmaster)

---

## 🏗️ Architecture Overview

```
┌─────────────┐     ┌──────────────┐     ┌──────────────┐
│   🌐 Next.js │────▶│  ⚡ FastAPI  │────▶│  🐘 PostgreSQL│
│   Frontend   │     │  Backend     │     │  (Primary)   │
│  (App Router)│     │(Clean Arch)  │     │              │
└─────────────┘     └──────┬───────┘     └──────────────┘
                           │                     ▲
                           ▼                     │
                    ┌──────────────┐     ┌───────┴───────┐
                    │  🟥 Redis    │     │  🔍 Elasticsearch│
                    │  (Cache/Lock)│     │  (Full-text)  │
                    └──────────────┘     └───────────────┘
```

**Key Flows:**
| Flow | Path | Pattern |
|------|------|---------|
| 👀 View Events | `Next.js → FastAPI EventService → PostgreSQL` | Read-through cache |
| 🔍 Search Events | `Next.js → FastAPI SearchService → Elasticsearch` | CQRS with CDC |
| 🎫 Book Tickets | `Next.js → FastAPI BookingService → Redis Lock → PostgreSQL` | Distributed lock |
| ⏱️ Real-time | `FastAPI SSE → Next.js EventSource` | Server-Sent Events |
| 🚦 Waiting Room | `Next.js → Redis Sorted Set → FastAPI` | Virtual queue |

---

## 🧱 Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Frontend** | ![Next.js](https://img.shields.io/badge/Next.js-14-000000?logo=next.js) ![TypeScript](https://img.shields.io/badge/TypeScript-5.5-3178C6?logo=typescript) ![Tailwind](https://img.shields.io/badge/Tailwind-3.4-06B6D4?logo=tailwindcss) | SSR, App Router, type-safe UI |
| **Backend** | ![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi) ![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python) | Async API, Pydantic validation |
| **Database** | ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-316192?logo=postgresql) | MVCC, ACID, full-text search |
| **Cache** | ![Redis](https://img.shields.io/badge/Redis-7-FF4438?logo=redis) | Distributed locks, caching, queues |
| **ORM** | ![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-CC3333?logo=sqlalchemy) | Async ORM, migration with Alembic |
| **Package** | ![uv](https://img.shields.io/badge/uv-0.4-DE5FE9?logo=uv) | Python package manager |
| **Runtime** | ![Bun](https://img.shields.io/badge/Bun-1.1-000000?logo=bun) | JavaScript runtime & package manager |
| **Infra** | ![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker) | Containerization |

---

## 📁 Project Structure

```
🎟️ ticketmaster/
├── 📦 docker-compose.yml          # PostgreSQL + Redis
│
├── ⚡ backend/                     # FastAPI Clean Architecture
│   ├── 🎯 main.py                 # Entry point
│   ├── 📦 container.py            # DI container
│   ├── 📄 pyproject.toml          # uv dependencies
│   ├── 🐳 Dockerfile
│   ├── 🗄️ migrations/             # Alembic
│   ├── 🧠 domain/                 # Core business logic
│   │   ├── entities/              # Event, Venue, Ticket, Booking, User
│   │   └── interfaces/            # Repository & Service contracts
│   ├── ⚙️ application/            # Use cases & DTOs
│   ├── 🔌 infrastructure/         # Database, Redis, Stripe implementations
│   ├── 🚪 interfaces/             # API routes & Pydantic schemas
│   └── 🧪 tests/
│       ├── 🔬 unit/
│       ├── 🔗 integration/
│       └── ⚔️ concurrency/        # Double-booking race tests
│
└── 🎨 frontend/                   # Next.js 14 App Router
    ├── 📱 app/                    # Pages & layouts
    │   ├── 🏠 page.tsx            # Landing / Search
    │   ├── 🎫 events/[eventId]/   # Event detail + seat map
    │   └── 💳 booking/[bookingId]/ # Checkout page
    ├── 🧩 components/             # Reusable components
    │   ├── 🎨 ui/                 # Button, Modal, Countdown
    │   ├── 🪑 events/             # SeatMap, EventCard
    │   ├── 💰 booking/            # CheckoutForm, BookingTimer
    │   └── 🔍 search/             # SearchBar, SearchResults
    ├── 🪝 hooks/                  # useEvent, useBooking, useSSE
    ├── 📚 lib/                    # API client
    └── 📐 types/                  # TypeScript definitions
```

---

## 🚀 Getting Started

### Prerequisites

| Tool | Version | Why |
|------|---------|-----|
| [Docker Desktop](https://www.docker.com/products/docker-desktop/) | Latest | Run PostgreSQL & Redis |
| [Python](https://www.python.org/) | 3.12+ | FastAPI backend |
| [uv](https://docs.astral.sh/uv/) | Latest | Python package manager |
| [Bun](https://bun.sh/) | 1.1+ | JavaScript runtime & package manager |

### Installation

```bash
# 1️⃣ Clone the repository
git clone https://github.com/huytuchim789/ticketmaster.git
cd ticketmaster

# 2️⃣ Start infrastructure (PostgreSQL + Redis)
docker-compose up -d

# 3️⃣ Setup backend
cd backend
uv sync                      # Install Python dependencies
uv run alembic upgrade head  # Run database migrations

# 4️⃣ Setup frontend
cd ../frontend
bun install                  # Install JS dependencies
```

### Running Locally

```bash
# Terminal 1: Backend
cd backend
uv run uvicorn main:app --reload --port 8000

# Terminal 2: Frontend
cd frontend
bun run dev                  # → http://localhost:3000

# Terminal 3: PostgreSQL CLI (optional)
docker exec -it ticketmaster-postgres-1 psql -U ticketmaster
```

> 🌐 **Frontend**: http://localhost:3000
> 🚀 **Backend API**: http://localhost:8000
> 📖 **API Docs**: http://localhost:8000/docs (Swagger)

---

## ⚙️ Configuration

All configuration is managed via **environment variables**:

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql://ticketmaster:ticketmaster@localhost:5432/ticketmaster` | PostgreSQL connection string |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection string |
| `STRIPE_SECRET_KEY` | — | Stripe API key (sandbox) |
| `TICKET_HOLD_TTL` | `600` | Ticket reservation TTL (seconds) |

---

## 🗄️ Database Design

### Entity Relationship

```
┌───────────┐     ┌───────────┐     ┌──────────────┐
│   Venue   │1──N│   Event   │N──M│  Performer    │
│           │     │           │     │              │
│ capacity  │     │ start_date│     │ name, genre  │
│ seat_map  │     │ end_date  │     │ description  │
│ address   │     │ status    │     │              │
└───────────┘     └─────┬─────┘     └──────────────┘
                        │ 1
                        │
                   ┌────┴──────┐
                   │   Ticket  │
                   │           │
                   │ section   │
                   │ row, seat │
                   │ price     │
                   │ status ◄──┐
                   │ version   │   (OCC)
                   └────┬─────┘
                        │ N
                        │
                   ┌────┴──────┐     ┌──────────┐
                   │  Booking  │N──1│   User   │
                   │           │     │          │
                   │ status    │     │ email    │
                   │ total_price│    │ name     │
                   └───────────┘     └──────────┘
```

### 🔬 Deep Dives Covered

| Topic | Implementation | Status |
|-------|---------------|--------|
| 🏗️ **Schema Design** | Normalization, data types, constraints | ✅ Done |
| 📊 **Indexing** | B-tree, composite, partial, covering, GIN | 🔜 Phase 2 |
| 🔒 **MVCC** | Transaction isolation, snapshots | 🔜 Phase 3 |
| 🔐 **Row Locking** | `SELECT FOR UPDATE`, `FOR NO KEY UPDATE` | 🔜 Phase 3 |
| ⚡ **OCC** | Version column, retry logic | 🔜 Phase 3 |
| 🔄 **Table Partitioning** | Range partitioning by event_date | 🔜 Phase 4 |
| 📈 **Query Optimization** | `EXPLAIN ANALYZE`, index-only scans | 🔜 Phase 2 |
| 🧹 **Vacuum & Bloat** | autovacuum tuning | 🔜 Phase 4 |

---

## 🧩 System Design Concepts

| Concept | Implementation | Key Learnings |
|---------|---------------|---------------|
| ⚡ **Scaling Reads** | Redis caching, read replicas, CDN | Cache invalidation strategies |
| 🔒 **Dealing with Contention** | Distributed locks, OCC, row locking | Lock granularity, deadlock detection |
| 🔄 **Real-time Updates** | Server-Sent Events (SSE) | Connection management, reconnection |
| 🔍 **Full-text Search** | PostgreSQL tsvector → Elasticsearch | Inverted indexes, ranking |
| 🚦 **Virtual Waiting Queue** | Redis sorted sets | Fairness, TTL, position updates |
| 🏛️ **Clean Architecture** | Domain → Application → Infrastructure → Interfaces | Dependency inversion, testability |
| 💉 **Dependency Injection** | FastAPI `Depends` | Testable services, mockable repos |

---

## 📚 Learning Roadmap

```
Week 1-2   🗄️ Database Schema + Indexing
Week 3     🔒 Concurrency + Locking Deep Dive
Week 4     📈 Database Scaling + Maintenance
Week 5-6   ⚡ FastAPI + SQLAlchemy Implementation
Week 7     🟥 Redis: Caching + Distributed Locking
Week 8+    🎨 Frontend + SSE + Elasticsearch
```

---

## 🛣️ Roadmap

### Phase 0: Foundation ✅
- [x] Project structure with Clean Architecture
- [x] Docker Compose (PostgreSQL 16 + Redis 7)
- [x] FastAPI entry point with health check
- [x] Next.js 14 App Router skeleton
- [x] Alembic migration setup
- [x] uv + Bun package management

### Phase 1: Database Schema & Migration
- [ ] Define SQLAlchemy ORM models
- [ ] Create initial Alembic migration
- [ ] Add constraints, foreign keys, indices
- [ ] Seed script with sample data

### Phase 2: Indexing & Query Optimization
- [ ] Composite indexes for ticket lookups
- [ ] Partial indexes for available tickets
- [ ] GIN index for full-text search
- [ ] `EXPLAIN ANALYZE` deep analysis
- [ ] Benchmark: before vs after indexing

### Phase 3: Concurrency & Locking
- [ ] MVCC behavior experiments
- [ ] `SELECT FOR UPDATE` — row locking
- [ ] Deadlock creation & resolution
- [ ] Optimistic Concurrency Control
- [ ] Concurrency tests: 10 threads, 1 ticket

### Phase 4: Database Scaling
- [ ] Table partitioning by event_date
- [ ] Read replicas configuration
- [ ] Connection pooling with PgBouncer
- [ ] autovacuum tuning

### Phase 5: FastAPI & SQLAlchemy
- [ ] Repository pattern implementation
- [ ] Use cases: SearchEvents, ViewEvent, ReserveTicket, ConfirmBooking
- [ ] Transaction management
- [ ] N+1 query prevention

### Phase 6: Redis Caching & Distributed Locking
- [ ] Read-through cache for event details
- [ ] Distributed lock for ticket reservation
- [ ] Benchmark: Redis vs DB-only locking

### Phase 7: Frontend & Real-time
- [ ] Event list + detail page
- [ ] Interactive seat map component
- [ ] SSE for real-time updates
- [ ] Virtual waiting queue UI

### Phase 8: Full-text Search & Elasticsearch
- [ ] PostgreSQL full-text search with tsvector
- [ ] Elasticsearch integration
- [ ] Change Data Capture sync

---

## 🧪 Testing Strategy

| Layer | Tool | Focus |
|-------|------|-------|
| 🧪 **Unit** | `pytest` | Domain entities, use cases |
| 🔗 **Integration** | `pytest + testcontainers` | Database queries, API endpoints |
| ⚔️ **Concurrency** | `pytest-asyncio` | Race conditions, deadlocks |
| 🎭 **Frontend** | `Vitest + Testing Library` | Components, hooks |
| 🔄 **E2E** | `Playwright` | Booking flow simulation |

```python
# Example: Concurrency test — 10 users, 1 ticket
async def test_no_double_booking():
    ticket = await create_available_ticket()
    results = await asyncio.gather(*[
        reserve_ticket(ticket.id) for _ in range(10)
    ])
    success_count = sum(1 for r in results if r.status == "reserved")
    assert success_count == 1  # Only one winner 🏆
```

---

## 🤝 Contributing

This is a **learning project**, not production software. Contributions are welcome if they improve the educational value:

1. 🍴 Fork the repo
2. 🌿 Create a branch: `git checkout -b feature/awesome-lesson`
3. 💻 Make your changes
4. ✅ Run tests
5. 📬 Open a Pull Request

---

## 📄 License

This project is for **educational purposes only**. Not affiliated with Ticketmaster®.

---

<p align="center">
  Made with ❤️ for system design learners everywhere
</p>
