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

## Day 5B + 5C + 5D – Complete Backend Authentication, Session Management & RBAC
**Date**: 2026-12-22  
**Phase**: Phase 1 (Authentication, Refresh Rotation & Role-Based Authorization)

### Activities Completed
1. Added `PyJWT==2.15.1` and `email-validator==2.4.0` to `backend/requirements.txt` and `httpx==0.29.0` to `backend/requirements-dev.txt`; installed into `backend/.venv`.
2. Updated `backend/.env.example` and `backend/app/core/config.py` with `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS`, `REFRESH_COOKIE_*`, and optional `TEST_DATABASE_URL` settings; generated a local dev `JWT_SECRET_KEY` in private `backend/.env`.
3. Created `RefreshToken` SQLAlchemy 2.x model (`backend/app/models/refresh_token.py`), wired `User.refresh_tokens` relationship, registered in `backend/app/models/__init__.py`, and generated + applied Alembic migration `6989e1363d9e_create_refresh_tokens_table.py` (`alembic current` -> `6989e1363d9e (head)`).
4. Extended `backend/app/core/security.py` with `create_access_token()`, `decode_access_token()`, `generate_refresh_token()`, and `hash_refresh_token()` (SHA-256).
5. Created `backend/app/schemas/auth.py` (`RegisterRequest`, `LoginRequest`, `UserPublicResponse`, `TokenResponse`, `RefreshResponse`, `LogoutResponse`) and `backend/app/services/auth_service.py` (`register_customer`, `authenticate_user`, `rotate_refresh_token` with `SELECT ... FOR UPDATE` & family reuse revocation, `revoke_refresh_token`).
6. Created `backend/app/core/dependencies.py` (`get_current_user`, `get_current_active_user`, `require_roles`, `verify_csrf_origin`), `backend/app/api/auth.py` (`/api/v1/auth/register`, `/login`, `/me`, `/refresh`, `/logout`), and `backend/app/api/access_demo.py` (`/api/v1/access-check/{customer,staff,admin}`), mounted in `backend/app/api/router.py`.
7. Added `WindowsSelectorEventLoopPolicy()` guard in `backend/app/main.py` for Windows `--loop none` compatibility; noted `uvicorn --reload` also uses `SelectorEventLoop`.
8. Created `backend/tests/conftest.py` (auto-provisions isolated `dariyalal_electronics_test` database so dev data is never modified) and `backend/tests/test_auth_and_rbac.py`.
9. Updated `docs/PROJECT_CONTEXT.md`, `docs/API_DOCUMENTATION.md`, `docs/DATABASE_SCHEMA.md`, and `docs/DEVELOPMENT_LOG.md`.

### Decisions / Trade-offs
- **Strict Role-Escalation Rejection on Public Registration**: `RegisterRequest` sets `extra="forbid"` (`422` if `role` is supplied) AND `register_customer` hardcodes `UserRole.CUSTOMER.value`.
- **Database-Backed Authorization**: `require_roles` always reads `user.role` and `user.is_active` from PostgreSQL rather than trusting JWT role claims.
- **Windows Event Loop Behavior**: `uvicorn 0.57.0` without `--reload` defaults to `ProactorEventLoop` on Windows, which `psycopg` async rejects; running with `--reload` (dev) or `--loop none` (using `WindowsSelectorEventLoopPolicy` in `app/main.py`) uses `SelectorEventLoop` cleanly.

### Tests Run & Verification
- `.\.venv\Scripts\alembic.exe upgrade head` & `alembic current`: passed (`6989e1363d9e (head)`).
- `.\.venv\Scripts\python.exe -m pytest -v`: **30 passed in 7.10s** (11 new auth/RBAC/session tests against isolated `dariyalal_electronics_test` + 7 catalogue tests + 12 Day 5A user/security tests).
- Live Uvicorn (`--reload`) check: `GET /api/v1/health/db` returned HTTP `200` (`connected`); unauthenticated `/api/v1/auth/me` and `/api/v1/access-check/admin` returned HTTP `401`.

### Pending Manual Steps
- Rotate `JWT_SECRET_KEY` and set `REFRESH_COOKIE_SECURE=true` before any production HTTPS deployment.

### Next Session Plan (Day 6)
- Implement Phase 2 store/catalogue schemas, services, and endpoints (or frontend authentication pages, depending on milestone selection).

---

## Day 6 – Product Catalogue APIs
**Date**: 2026-12-23  
**Phase**: Phase 2 (Categories, Brands & Products REST APIs)

### Activities Completed
1. Created Pydantic catalogue & pagination schemas in `backend/app/schemas/catalogue.py` (`CategoryCreate`, `CategoryUpdate`, `CategoryResponse`, `BrandCreate`, `BrandUpdate`, `BrandResponse`, `ProductCreate`, `ProductUpdate`, `ProductListItemResponse`, `ProductDetailResponse`, `PaginatedResponse`, `PaginationMeta`) with `Decimal` price validation and automatic slug generation/normalization.
2. Implemented catalogue business service in `backend/app/services/catalogue_service.py`:
   - Efficient SQL `COUNT` + `OFFSET`/`LIMIT` pagination, `selectinload` eager loading for `category` and `brand`, search by name/model number, filtering (`category_id`, `brand_id`, `min_price`, `max_price`), and sorting (`newest`, `name_asc`, `name_desc`, `price_asc`, `price_desc`).
   - Safe soft deactivation for categories (blocked with `409` if active products or subcategories depend on it), brands (preserves product relationships), and products (`is_active = False`).
   - Partial `PUT` updates via `model_fields_set` preserving omitted fields.
3. Implemented `backend/app/api/categories.py`, `backend/app/api/brands.py`, and `backend/app/api/products.py`, mounted in `backend/app/api/router.py`, and registered `CatalogueServiceError` handler in `backend/app/main.py`.
4. Guarded all `POST`, `PUT`, `DELETE` endpoints with `require_roles(UserRole.ADMIN, UserRole.STAFF)`.
5. Updated `backend/tests/conftest.py` cleanup and added `backend/tests/test_catalogue_apis.py` covering public listings, search/filters/sorting, create/update/duplicate/FK validation, soft deactivation, and RBAC restrictions.
6. Updated `docs/API_DOCUMENTATION.md`, `docs/PROJECT_CONTEXT.md`, and `docs/DEVELOPMENT_LOG.md`.

### Decisions / Trade-offs
- **No Schema Changes Needed**: Reused Day 4 `categories`, `brands`, and `products` tables untouched (`alembic current` remains `6989e1363d9e`).
- **Category Deactivation Guard**: `DELETE /api/v1/categories/{category_id}` blocks deactivation (`409 Conflict`) while active products or subcategories remain linked, preventing inaccessible active products in public queries.

### Tests Run & Verification
- `.\.venv\Scripts\python.exe -m pytest -v`: **34 passed in 10.14s** across `test_catalogue_apis.py`, `test_auth_and_rbac.py`, `test_catalogue_models.py`, and `test_user_and_security.py` using the isolated `dariyalal_electronics_test` database.
- Live Uvicorn (`--reload`) check: `GET /api/v1/categories`, `GET /api/v1/brands`, `GET /api/v1/products` returned `HTTP 200`; unauthenticated `POST /api/v1/products` returned `HTTP 401`.

### Pending Manual Steps
- None for Day 6.

### Next Session Plan (Day 7)
- Proceed with the next scheduled module (e.g., frontend auth/catalogue UI or store serviceability/inventory foundation).

---

## Day 7 – Customer-Facing React Storefront
**Date**: 2026-12-29  
**Phase**: Phase 2 (Customer Storefront UI & Live Catalogue Integration)

### Activities Completed
1. Installed `react-router-dom` and Tailwind CSS (`tailwindcss`, `@tailwindcss/vite`) in `frontend/` and configured `frontend/vite.config.ts`, `frontend/index.html`, and `frontend/src/styles/index.css`.
2. Created TypeScript interfaces matching live FastAPI schemas (`frontend/src/types/catalogue.ts`), store constants (`frontend/src/constants/store.ts`), INR/discount/specification formatters (`frontend/src/utils/format.ts`), and typed `fetch` API services (`frontend/src/services/api/client.ts`, `frontend/src/services/api/catalogue.ts`).
3. Created reusable UI components in `frontend/src/components/`: `Icons.tsx`, `ProductCard.tsx`, `Pagination.tsx`, and `StateFeedback.tsx` (`ProductGridSkeleton`, `CategoryGridSkeleton`, `ErrorBanner`, `EmptyState`).
4. Implemented responsive `StorefrontLayout` (`frontend/src/layouts/StorefrontLayout.tsx`) with Dariyalal Electronics branding, Home/Products/Contact navigation, integrated search bar, mobile drawer, and showroom footer.
5. Implemented storefront pages in `frontend/src/features/storefront/` and wired routing in `frontend/src/App.tsx`:
   - `HomePage.tsx`: Hero with "Shop Now" CTA, live Categories grid (`GET /api/v1/categories`), Featured Arrivals grid (`GET /api/v1/products?page=1&page_size=4&sort=newest`), and Showroom Contact section (`#contact`).
   - `ProductsPage.tsx`: URL-synced catalogue page with backend-driven search (name/model number), category filter, brand filter (`GET /api/v1/brands`), min/max selling price filter, sorting (`newest`, `price_asc`, `price_desc`, `name_asc`, `name_desc`), pagination, and loading/error/empty states.
   - `ProductDetailPage.tsx`: Product detail view (`GET /api/v1/products/{id}` and `/products/slug/{slug}`) showing brand, category, SKU, model number, selling price, MRP/discount, description, technical specifications table, warranty info, optional image rendering, and graceful 404 handling.

### Decisions / Trade-offs
- **Native `fetch` API Client with `AbortController`**: Avoided extra HTTP libraries while ensuring stale in-flight search/filter requests cancel cleanly.
- **No Hardcoded or Fake Products**: All categories, brands, and products come from FastAPI; when the local dev database is empty, pages render honest empty states.

### Tests Run & Verification
- `npm.cmd run build` (`tsc -b && vite build`): passed (`53` modules transformed, `dist/assets/index-Dxb8DlU4.css` `31.38 kB`, `dist/assets/index-_l-rktzg.js` `307.99 kB`, built in `1.71s`).
- Live Dev Servers (`uvicorn --reload` on `:8000` + `vite` on `:5173`):
  - Vite served `/` and `/products` with `HTTP 200`.
  - CORS-enabled requests from `Origin: http://127.0.0.1:5173` returned `HTTP 200` for `/api/v1/categories`, `/api/v1/brands`, and `/api/v1/products?page=1&page_size=12&search=Bravia&min_price=1000&max_price=50000&sort=price_asc`, and `HTTP 404` (`{"detail":"Product not found."}`) for an unknown UUID.
- Interactive Chrome DevTools browser inspection could not run because Chrome remote debugging (`DevToolsActivePort`) was not active on this machine.

### Pending Manual Steps
- Optionally run backend & frontend locally to visually inspect the storefront in a browser, or seed real showroom products via admin APIs when ready.

### Next Session Plan (Day 8)
- Continue Phase 2/1 integration (e.g., frontend authentication UI or store serviceability/admin catalogue management per roadmap).

---

## Sample Database Seed Setup (Development & Testing)
**Date**: 2026-12-29  
**Script**: `scripts/seed_dev_data.py`

### Activities Completed
1. Created idempotent development seed script `scripts/seed_dev_data.py` reusing `app.core.database.get_session_factory()`, `app.core.security.hash_password()`, and `Category`, `Brand`, `Product`, `User`, `UserRole` models without modifying models, APIs, or migrations.
2. Documented `SEED_ADMIN_FULL_NAME`, `SEED_ADMIN_EMAIL`, `SEED_ADMIN_PASSWORD`, and `SEED_ADMIN_PHONE` placeholders in `backend/.env.example`, and configured development admin environment variables in private `backend/.env` (never committed or hardcoded).
3. Seeded fictional development/test sample records:
   - **Categories (5)**: Televisions, Refrigerators, Washing Machines, Air Conditioners, Kitchen Appliances
   - **Brands (5)**: Samsung, LG, Sony, Whirlpool, Bosch
   - **Products (10)**: 2 sample electronics products per category across all 5 brands (`DEV-*` SKUs)
   - **Admin User (1)**: Created only when no `ADMIN` user exists in `users`

### Usage Command
From `backend/`:
```powershell
.\.venv\Scripts\python.exe ..\scripts\seed_dev_data.py
```
Or from repository root:
```powershell
.\backend\.venv\Scripts\python.exe .\scripts\seed_dev_data.py
```

### Verification Results
- **Run 1**: Inserted `categories=5`, `brands=5`, `products=10`, `admin_users=1`; verified all 10 product-category and product-brand links.
- **Run 2 (Idempotency)**: Inserted `0` across all entities (`already_present`: categories `5`, brands `5`, products `10`, admin_users `1`), confirming existing records are never duplicated or overwritten.
- **Live FastAPI Check**: `GET /api/v1/categories`, `GET /api/v1/brands`, `GET /api/v1/products`, and `GET /api/v1/products/slug/sony-bravia-43-inch-4k-ultra-hd-google-tv` returned the seeded counts and nested category/brand objects.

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
