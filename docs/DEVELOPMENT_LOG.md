# Dariyalal Electronics – Development Log

This log records daily development sessions, architectural decisions, open questions, and handoff notes for subsequent AI-assisted coding sessions.

---

## Day 1 – Architecture Planning & Foundation Documentation
**Date**: 2026-12-14  
**Phase**: Phase 0 (Architecture & Foundation)

### Activities Completed
1. Established the **Modular Monolith** system architecture unifying the Customer Storefront, Admin Retail Dashboard, and AI/ML Intelligence layer on a shared FastAPI + PostgreSQL + Redis backend.
2. Defined all 19 backend domain modules and their boundaries, dependencies, and synchronous/event communication rules.
3. Designed the monorepo directory structure (`frontend/`, `backend/`, `docs/`, `scripts/`, `infra/`, `.github/`) with clear separation of concerns.
4. Created the project's core living documentation suite:
   - `README.md`
   - `docs/PROJECT_CONTEXT.md`
   - `docs/ARCHITECTURE.md`
   - `docs/DATABASE_SCHEMA.md`
   - `docs/API_DOCUMENTATION.md`
   - `docs/DEVELOPMENT_ROADMAP.md`
   - `docs/DEVELOPMENT_LOG.md`
5. Planned an 8-phase incremental development roadmap with explicit dependencies, deliverables, and testing gates.

### Key Architectural Decisions Made
- **Modular Monolith over Microservices**: Chosen to guarantee single-transaction ACID consistency between inventory, sales billing, GST, and double-entry accounting while keeping deployment simple for a single-developer capstone.
- **Single Vite SPA with Lazy-Loaded Route Shells**: Both customer storefront and admin dashboard reside in `frontend/` using shared UI primitives/API clients, split into `StorefrontLayout` and `AdminLayout` chunks.
- **Decimal-First Financial Modeling**: Standardized on Python `Decimal` and PostgreSQL `NUMERIC(14, 2)` for all monetary, GST, and ledger fields; immutable posted invoices and journal entries.
- **Local-First AI**: Standardized on Ollama behind an `LLMClient` abstraction (so external APIs remain an optional config swap) and Scikit-learn for precomputed recommendations and demand forecasting.
- **Refinements Within Proposed Stack**: Recommended TanStack Query + Zustand (frontend state/server cache), MinIO (local S3-compatible storage), and Redis + ARQ (async background jobs) without introducing unnecessary external infrastructure.

### Pending Questions / Decisions for Upcoming Sessions
1. **Online Payment Gateway**: Will Phase 4/5 integrate Razorpay/Cashfree test-mode webhooks, or focus on COD + UPI QR / manual reference capture for local Morbi orders? *(Default assumption: COD + UPI QR/reference verification initially, with a clean payment-adapter interface for Razorpay).*
2. **Default Local Ollama Model**: Confirm developer hardware RAM/VRAM to pick the default local model (e.g., `llama3.2:3b` or `qwen2.5:7b` for fast tool-calling on consumer GPUs/CPUs).
3. **Morbi Village Seed List**: Compile an initial list of Morbi city pincodes (`363641`, `363642`) and nearby villages (e.g., Tankara, Wankaner, Jetpar, Lalpar, Trajpar, Ravapar, Ghuntu) with approximate coordinates for Phase 2 seeding.
4. **GST Invoice Number Prefix & FY Rule**: Confirm exact GSTIN/invoice series format (e.g., `DE/26-27/00001`) and whether B2B credit-period sales (udhar/ledger credit) are enabled for trusted Morbi dealers.

### Next Session Plan (Day 2 – Phase 1 Start)
- Initialize `.gitignore`, `.env.example`, `docker-compose.yml` (PostgreSQL, Redis, MinIO), `backend/` FastAPI + Alembic skeleton, and `frontend/` React + TypeScript + Vite + Tailwind skeleton.
- Verify `/api/v1/health` and database connectivity end-to-end.

---

## Day 2 – Initial Project Setup
**Date**: 2026-12-14  
**Phase**: Phase 1 (Initial Project Setup – Minimal Scaffolding)

### Activities Completed
1. Created the root monorepo scaffolding (`frontend/`, `backend/`, `docs/`, `scripts/`, `.gitignore`), preserving all Day 1 documentation intact.
2. Initialized the minimal FastAPI backend inside `backend/`:
   - `app/main.py`, `app/core/config.py`, `app/api/router.py`, `app/api/health.py`, `app/services/`, `app/utils/`
   - `backend/requirements.txt` (`fastapi`, `uvicorn[standard]`, `pydantic-settings`) and `backend/.env.example`
   - Created isolated Python virtual environment `backend/.venv` and installed dependencies.
3. Initialized the minimal React + TypeScript + Vite frontend inside `frontend/`:
   - `package.json`, `tsconfig.json`, `tsconfig.app.json`, `tsconfig.node.json`, `vite.config.ts`, `index.html`, `frontend/.env.example`
   - Clean `src/` skeleton (`components/`, `layouts/`, `features/`, `hooks/`, `services/`, `utils/`, `constants/`, `types/`, `assets/`, `App.tsx`, `main.tsx`) with dependencies installed via `npm.cmd install`.

### Decisions / Trade-offs
- **Minimal Day 2 Footprint**: Strictly deferred PostgreSQL, Alembic, Docker, Tailwind, auth, and AI packages to keep Day 2 isolated to runnable frontend/backend skeletons.
- **Windows PowerShell Execution Policy Note**: Running `npm` directly in PowerShell 5.1 is blocked by `npm.ps1` execution policy on this machine; `npm.cmd` (or running Vite via Node) works without changing system policies.

### Tests Run & Verification
- **Backend**: Started `uvicorn app.main:app --host 127.0.0.1 --port 8000` via `backend\.venv\Scripts\python.exe`; `GET http://127.0.0.1:8000/api/v1/health` returned HTTP `200` (`{"status":"ok","service":"Dariyalal Electronics API","environment":"development","version":"0.1.0"}`).
- **Frontend**: `npm.cmd run build` (`tsc -b && vite build`) succeeded with 0 errors (`dist/assets/index-CsUGgd1J.js`); Vite dev server on `http://127.0.0.1:5173/` returned HTTP `200` with expected HTML title.

### Next Session Plan (Day 3)
- Introduce PostgreSQL + Alembic + Docker Compose (when scheduled) and begin Phase 1 database connectivity & Auth/RBAC models.

---

## Day 3 – PostgreSQL Database Foundation
**Date**: 2026-12-15  
**Phase**: Phase 1 (Database & Migration Foundation)

### Activities Completed
1. Updated `backend/.env.example` and `backend/app/core/config.py` with configurable PostgreSQL connection settings (`DATABASE_URL`, `DB_ECHO`, `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`) and `is_database_configured` validation—without inventing or hardcoding credentials.
2. Added SQLAlchemy 2.x async database foundation in `backend/app/core/database.py`:
   - `Base(DeclarativeBase)` with standardized constraint `MetaData` naming conventions.
   - Lazy `get_engine()` (`create_async_engine`, `pool_pre_ping=True`) and `get_session_factory()` (`async_sessionmaker[AsyncSession]`).
   - FastAPI `get_db()` dependency with rollback-on-error and clean session scoping.
   - `check_database_connection()` (`SELECT 1`) and `dispose_engine()` wired into FastAPI `lifespan` in `backend/app/main.py`.
3. Initialized Alembic in `backend/` (`alembic.ini`, `alembic/env.py`, `alembic/script.py.mako`, `alembic/versions/.gitkeep`), wired `target_metadata = Base.metadata` and `get_database_url()` from `app.core.config.get_settings`. No business tables were created.
4. Added `GET /api/v1/health/db` in `backend/app/api/health.py` to verify PostgreSQL session creation and `SELECT 1`.
5. Installed `sqlalchemy[asyncio]==2.1.10`, `alembic==1.20.1`, `psycopg==3.3.10`, `psycopg-binary==3.3.10`, and `greenlet==3.5.6` into `backend/.venv`.

### Decisions / Trade-offs
- **Single `postgresql+psycopg://` Driver URL**: Used `psycopg` v3 (`psycopg[binary]`) + `sqlalchemy[asyncio]`, allowing the exact same `DATABASE_URL` to power both FastAPI `AsyncSession` routes and synchronous Alembic migrations without URL-scheme rewriting.
- **Safe Unconfigured Behavior**: When `backend/.env` is missing, `/api/v1/health` still reports `200 ok`, while `/api/v1/health/db` returns `503 Service Unavailable` with instructions instead of crashing at import time.

### Tests Run & Verification
- **Local PostgreSQL Service**: Verified Windows service `postgresql-x64-19` is `Running` and TCP port `127.0.0.1:5432` is open.
- **Imports & Metadata**: Verified `app.main`, `Base`, `get_db`, `get_engine`, `get_session_factory`, and `check_database_connection` import cleanly (`0` tables registered, naming convention `pk_%(table_name)s`).
- **FastAPI Health Endpoints**:
  - `GET http://127.0.0.1:8000/api/v1/health` returned HTTP `200` (`status: ok`).
  - `GET http://127.0.0.1:8000/api/v1/health/db` returned HTTP `503` (`"detail":"DATABASE_URL is not configured. Create backend/.env from backend/.env.example with valid PostgreSQL credentials."`) because `backend/.env` has not been created with local credentials yet.
- **Alembic**: `alembic heads` and `alembic branches` exited `0`; `alembic current` reached `env.py` and raised the expected `RuntimeError` due to missing `backend/.env` (`DATABASE_URL` not configured).
- **Live DB Connection & Migration Execution**: **Pending manual setup** (`backend/.env` credentials + `dariyalal_electronics` database creation).

### Pending Manual Steps
1. Create database `dariyalal_electronics` in local PostgreSQL 19 (e.g., via `psql` or pgAdmin).
2. Copy `backend/.env.example` to `backend/.env` and replace `YOUR_POSTGRES_PASSWORD` (and username/DB name if different) with real local PostgreSQL credentials.
3. Re-run `GET /api/v1/health/db` and `.\.venv\Scripts\alembic.exe current` to confirm live connectivity.

### Next Session Plan (Day 4)
- Confirm live PostgreSQL connectivity, then implement Phase 1 core Auth & RBAC models, first Alembic migration, and authentication endpoints.

---

## Day 4 – Database Schema Design and Product Catalogue Models
**Date**: 2026-12-15  
**Phase**: Phase 1/2 (Schema Refinement & Core Catalogue Models)

### Activities Completed
1. Verified live PostgreSQL connectivity (`backend/.env` configured by user): `GET /api/v1/health/db` returned HTTP `200` (`{"status":"ok","database":"connected","query":"SELECT 1"}`) under Uvicorn, and `alembic current` connected cleanly.
2. Refined `docs/DATABASE_SCHEMA.md` to align `categories`, `brands`, and `products` (including `UUID` PKs, `NUMERIC(14, 2)` money fields, `JSONB` specifications, `RESTRICT`/`SET NULL` FK delete policies, and exclusion of stock quantities from `products`) with the full multi-phase schema.
3. Implemented SQLAlchemy 2.x models in `backend/app/models/`:
   - `mixins.py` (`TimestampMixin`)
   - `category.py` (`Category` with self-referential `parent_id` `SET NULL` and `ck_categories_no_self_parent`)
   - `brand.py` (`Brand` with unique `name`/`slug` and `products` relationship)
   - `product.py` (`Product` with `Numeric(14, 2, asdecimal=True)`, `JSONB` specifications, `category_id` `RESTRICT`, `brand_id` `SET NULL`, DB check constraints `mrp >= 0`, `selling_price >= 0`, `selling_price <= mrp`, plus Python validators rejecting `float`, negative prices, and `selling_price > mrp`)
   - `__init__.py` registering all models on `Base.metadata`.
4. Wired `import app.models` into `backend/alembic/env.py`.
5. Generated, reviewed, and applied the initial Alembic migration `backend/alembic/versions/7a62ca1dc180_create_categories_brands_products.py` (`alembic upgrade head` -> `7a62ca1dc180 (head)`).
6. Added `backend/pyproject.toml`, `backend/requirements-dev.txt`, and `backend/tests/test_catalogue_models.py` (7 focused unit + read-only PostgreSQL schema inspection tests).

### Decisions / Trade-offs
- **No Stock Columns on `Product`**: Inventory quantities and serial/IMEI tracking remain separate so multi-branch stock and pessimistic locking stay isolated in the future `inventory` module.
- **Windows `asyncio` + `psycopg` Note**: Uvicorn uses a compatible `SelectorEventLoop` on Windows so `/api/v1/health/db` works cleanly (`200 OK`); standalone `asyncio.run()` scripts on Windows should set `WindowsSelectorEventLoopPolicy()` when using async `psycopg`.

### Tests Run & Verification
- `.\.venv\Scripts\alembic.exe upgrade head` and `alembic current`: passed (`7a62ca1dc180 (head)`).
- `.\.venv\Scripts\python.exe -m pytest -v`: **7 passed in 1.67s** (metadata registration, Category hierarchy, Brand constraints, Product FKs/no-inventory check, `Numeric(14, 2)` precision & price validation, Alembic single head, and live PostgreSQL read-only schema inspection).

### Pending Manual Steps
- None for Day 4 (`backend/.env` is configured and migration `7a62ca1dc180` is applied).

### Next Session Plan (Day 5)
- Implement User/Staff & RBAC Authentication models (`users`, `roles`, `permissions`, `refresh_tokens`) and core JWT + refresh-token security foundation (or catalogue schemas/services as scheduled next).

---

## Day 5A – User Model and Password Security Foundation
**Date**: 2026-12-16  
**Phase**: Phase 1 (Identity & Password Security Foundation)

### Activities Completed
1. Implemented `User` SQLAlchemy 2.x model and `UserRole` (`StrEnum`: `CUSTOMER`, `ADMIN`, `STAFF`) in `backend/app/models/user.py`, registered in `backend/app/models/__init__.py`.
2. Added email normalization (`strip().lower()` + DB `ck_users_email_normalized`), blank-to-`None` phone normalization + PostgreSQL partial unique index `uq_users_phone_number_not_null` (`WHERE phone_number IS NOT NULL`), and safe `__repr__` omitting `hashed_password`.
3. Installed `argon2-cffi==25.1.0` (`backend/requirements.txt`) and implemented Argon2id password security helpers in `backend/app/core/security.py`: `validate_password_strength()`, `hash_password()`, `verify_password()`, and `needs_rehash()`.
4. Generated, reviewed, and applied Alembic migration `backend/alembic/versions/d83e3456d2ca_create_users_table.py` (`alembic upgrade head` -> `d83e3456d2ca (head)`), preserving all Day 4 catalogue tables.
5. Created `backend/tests/test_user_and_security.py` and updated `backend/tests/test_catalogue_models.py` assertions for multi-migration compatibility.

### Decisions / Trade-offs
- **Extensible `VARCHAR(50)` for `users.role`**: Stored `role` as `String(50)` validated in Python via `UserRole` instead of a PostgreSQL native `ENUM` type, allowing future granular roles or RBAC table linkage without `ALTER TYPE` migration friction.
- **`argon2-cffi` over `passlib`**: Used `argon2-cffi` directly (`PasswordHasher(type=Type.ID)`) because `passlib` relies on stdlib `crypt` (removed in Python 3.13).

### Tests Run & Verification
- `.\.venv\Scripts\alembic.exe upgrade head` and `alembic current`: passed (`d83e3456d2ca (head)`).
- `.\.venv\Scripts\python.exe -m pytest -v`: **19 passed in 2.77s** (7 catalogue/migration tests + 12 user model, Argon2id hashing/verification, password strength, normalization, and rolled-back PostgreSQL uniqueness constraint tests).

### Pending Manual Steps
- None for Day 5A.

### Next Session Plan (Day 5B)
- Implement JWT access/refresh token security, `refresh_tokens` persistence, auth dependencies, and `/api/v1/auth/*` endpoints.

---

## Session Log Template (Copy for Future Days)
```markdown
## Day N – <Session Title>
**Date**: YYYY-MM-DD
**Phase**: Phase X

### Activities Completed
- ...

### Decisions / Trade-offs
- ...

### Tests Run & Verification
- ...

### Next Session Plan
- ...
```
