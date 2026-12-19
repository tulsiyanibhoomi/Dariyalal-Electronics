# Dariyalal Electronics – System Architecture

## 1. Architectural Vision

Dariyalal Electronics is designed as a **Modular Monolith** backed by a single PostgreSQL database, a Redis instance (for caching, rate limiting, and background tasks), S3-compatible object storage (MinIO locally), and a local AI inference service (Ollama + Scikit-learn).

Why a **Modular Monolith**?
- **Capstone & Team Velocity**: Built by a single developer in incremental daily sessions; avoids distributed systems overhead (network hops, eventual consistency bugs, multi-repo deployments).
- **Strict Financial Consistency**: Sales billing, inventory deduction, GST calculation, and double-entry accounting execute inside a **single PostgreSQL ACID transaction**.
- **Future Extraction Path**: Each business capability lives in an isolated module (`app/modules/<domain>/`) with explicit service boundaries. Modules never reach directly into another module's database tables for writes—they call the owning module's service interface. This allows high-load modules (e.g., `ai`, `analytics`, `notifications`) to be extracted into standalone workers or services later without rewriting business logic.

---

## 2. High-Level Architecture Diagram

```mermaid
flowchart TB
    subgraph Clients["Client Applications (React + TypeScript + Vite SPA)"]
        Storefront["Customer Storefront UI\n(Browse All-India, Cart, Checkout, EMI Enquiry, AI Chat)"]
        AdminUI["Admin Retail Dashboard\n(POS Billing, Inventory, Purchases, Accounting, GST, Maps, Analytics)"]
    end

    subgraph Edge["Edge & Security Layer"]
        Nginx["Reverse Proxy / API Gateway\n(TLS, CORS, Rate Limiting)"]
    end

    subgraph Backend["FastAPI Modular Monolith (Python)"]
        APIRouter["Versioned REST API (/api/v1)\nAuth Guard | RBAC | Pydantic Validation"]
        
        subgraph CoreModules["Core Domain Modules"]
            AuthMod["auth & staff"]
            CatalogMod["catalog, categories & brands"]
            InvMod["inventory (Stock & Serials)"]
            PartyMod["customers & suppliers"]
            OrderSalesMod["orders, sales & promotions"]
            PurchaseMod["purchases (PO, GRN, Bills)"]
            DeliveryMod["delivery (Morbi & Villages)"]
            FinanceMod["finance & EMI"]
            AcctGSTMod["accounting & gst (Double-Entry)"]
            SettingsMod["settings & notifications"]
        end

        subgraph AIModules["AI & Intelligence Modules"]
            AIAssist["ai.assistant (RAG + Tool Calls)"]
            AIRec["ai.recommendations (Scikit-learn)"]
            AIForecast["ai.forecasting (Demand & Reorder)"]
            AnalyticsMod["analytics (KPIs & Aggregations)"]
        end

        Worker["Background Task Worker\n(PDF Invoices, Emails/SMS, AI Indexing, Model Retraining)"]
    end

    subgraph DataInfra["Data, Storage & AI Infrastructure"]
        Postgres[("PostgreSQL\n(ACID Operational, Ledger & Analytics Data)")]
        Redis[("Redis\n(Cache, Token Blacklist/Sessions, Job Queue)")]
        ObjStore[("Object Storage (MinIO / S3)\n(Product Images, Invoice PDFs, EMI Docs)")]
        Ollama["Ollama Local LLM\n(Chat & Embeddings)"]
        OSM["OpenStreetMap Tiles\n(via Leaflet on Frontend)"]
    end

    Storefront -->|HTTPS JSON /api/v1| Nginx
    AdminUI -->|HTTPS JSON /api/v1| Nginx
    AdminUI -->|Map Tiles| OSM
    Storefront -->|Serviceability Map| OSM

    Nginx --> APIRouter
    APIRouter --> CoreModules
    APIRouter --> AIModules

    OrderSalesMod -->|Atomic Tx| InvMod
    OrderSalesMod -->|Atomic Tx| AcctGSTMod
    PurchaseMod -->|Atomic Tx| InvMod
    PurchaseMod -->|Atomic Tx| AcctGSTMod
    OrderSalesMod --> DeliveryMod

    CoreModules --> Postgres
    AIModules --> Postgres
    CoreModules --> Redis
    CoreModules --> ObjStore
    CoreModules -->|Enqueue Jobs| Redis
    Redis -->|Dequeue| Worker
    Worker --> Postgres
    Worker --> ObjStore
    AIAssist --> Ollama
    AIRec --> Postgres
    AIForecast --> Postgres
```

---

## 3. Communication Flows

### 3.1 Frontend, Backend, and Database Communication
1. **Frontend to Backend**: Both customer and admin views live inside a single React + Vite TypeScript codebase, split into dedicated route trees (`/`, `/products/*`, `/cart`, `/checkout` vs. `/admin/*`) using lazy-loaded chunks so customers never download admin bundles. All API calls go through a centralized Axios/Fetch client in `frontend/src/services/api/` targeting `/api/v1/*`.
2. **Backend Request Pipeline**:
   - **Middleware**: Request ID injection, structured JSON logging, CORS policy, rate limiting (Redis-backed on auth/AI endpoints), and global exception handling returning RFC-7807-style uniform JSON error envelopes.
   - **Dependencies**: FastAPI `Depends()` injects the database `AsyncSession`, current authenticated user, and RBAC permission checks before route handlers execute.
   - **Layering inside every module**: `router.py` (HTTP transport + Pydantic validation) $\rightarrow$ `service.py` (business rules & cross-module orchestration) $\rightarrow$ `repository.py` (SQLAlchemy queries) $\rightarrow$ `models.py` (PostgreSQL schema).
3. **Database Communication**: SQLAlchemy 2.0 async engine with connection pooling (`asyncpg`) talks to PostgreSQL. Schema changes are strictly managed via Alembic migrations.

### 3.2 Shared Backend Services for Storefront & Admin
Rather than building separate backends or duplicating business logic, both surfaces call shared domain services:
- **Unified Pricing & GST Engine**: Whether a customer adds a TV to an online cart or a cashier scans it at the Morbi counter POS, `sales` / `promotions` / `gst` calculate the exact same tax slabs (CGST+SGST vs. IGST), discounts, and final invoice totals.
- **Unified Inventory & Reservation**: Online checkout and POS counter sales both lock and deduct from the same `inventory` stock ledger, preventing double-selling of the last unit.
- **Unified Product Catalogue**: Admin edits in `/api/v1/admin/products` immediately update what customers see on `/api/v1/products` (with cache invalidation in Redis).
- **Endpoint Separation**: Public/customer routes (`/api/v1/store/*` or `/api/v1/products`, `/api/v1/orders`) enforce customer-scoped access (users see only their own orders/addresses), while `/api/v1/admin/*` routes enforce staff RBAC permissions (e.g., `inventory:write`, `accounting:read`, `pos:bill`).

### 3.3 Inter-Module Communication
- **Synchronous Service Calls (In-Process)**: Modules import and call another module's public `service` interface (or shared DTOs) rather than querying foreign tables directly for mutations.
  - *Example*: When `orders` confirms an order, it calls `delivery.service.verify_serviceability()`, `inventory.service.reserve_stock()`, and `sales.service.create_invoice()`.
- **Transactional Domain Events (In-Process Event Bus / Outbox)**: For side effects that do not belong inside the core business rule (e.g., sending an SMS/email notification after order placement, refreshing AI search embeddings after product creation), modules emit lightweight domain events handled post-commit via FastAPI background tasks or Redis job queues.

### 3.4 AI Services Integration
AI capabilities live inside `backend/app/modules/ai/` and communicate through clean adapter interfaces:
1. **AI Shopping Assistant (`ai.assistant`)**:
   - Uses **Ollama** (e.g., Llama 3 / Qwen / Mistral running locally) via an internal `LLMClient` abstraction (allowing an optional external API provider via environment config if hardware constraints require it).
   - Implements **grounded RAG / Tool Calling**: The assistant queries live PostgreSQL product specs, real-time stock status, active offers, and Morbi village serviceability before generating answers—never fabricating prices or stock.
   - Guardrails: Prompt-injection sanitization, strict domain scope (Dariyalal Electronics retail only), and rate limiting via Redis.
2. **Product Recommendations (`ai.recommendations`)**:
   - Uses **Scikit-learn** (TF-IDF / cosine similarity on product specs + category/brand features, combined with co-purchase matrix factorization/association rules from historical `sales_items`).
   - Precomputes recommendation lists on a schedule into PostgreSQL/Redis so storefront product pages load in `< 20ms` without running ML inference per page view.
3. **Sales Forecasting & Inventory Intelligence (`ai.forecasting`)**:
   - Uses **Scikit-learn** regression / time-series feature pipelines (day-of-week, seasonality, festival flags, historical moving averages) trained on aggregated `sales` and `purchases` history.
   - Outputs 7/30/90-day demand predictions and suggested reorder quantities directly into the Admin Dashboard's Analytics & Inventory screens.

---

## 4. Authentication & Authorization Architecture

- **Authentication Flow**:
  - Passwords hashed with **Argon2id** (via `passlib` / `pwdlib`).
  - Login returns a short-lived **JWT Access Token** (e.g., 15 minutes, stored in memory on the client) and sets a long-lived **Refresh Token** (e.g., 7–14 days) in an `HttpOnly`, `Secure`, `SameSite=Lax` cookie.
  - Refresh tokens are stored as SHA-256 hashes in PostgreSQL (`refresh_tokens` table) with **token rotation and reuse detection**—if a rotated refresh token is replayed, the entire token family is revoked immediately.
- **Role-Based Access Control (RBAC)**:
  - Roles: `customer`, `super_admin`, `store_manager`, `cashier`, `inventory_clerk`, `accountant`, `delivery_staff`.
  - Each staff role maps to fine-grained permissions (e.g., `catalog:write`, `pos:create`, `accounting:view`, `gst:export`, `settings:manage`).
  - Route dependencies verify both authentication and permission claims (`require_permission("pos:create")`).

---

## 5. Financial & Accounting Consistency Strategy

Financial bugs are unacceptable in retail ERP systems. The following invariants are enforced at the architecture and database levels:

1. **Single-Transaction Unit of Work**: Creating a finalized Sales Invoice (`sales`) or Purchase Bill (`purchases`) automatically creates the balanced `journal_entries` + `journal_lines` and `inventory_movements` in the **exact same PostgreSQL transaction**. If any line fails validation or stock is insufficient, the entire transaction rolls back.
2. **Double-Entry Invariant**: Every `JournalEntry` must satisfy $\sum \text{Debit} = \sum \text{Credit} > 0$, validated both in Pydantic/service logic and via a PostgreSQL deferred constraint trigger or pre-commit repository assertion.
3. **Concurrency Control for Inventory**: Stock updates use pessimistic row-level locking (`SELECT ... FOR UPDATE` on `inventory_balances`) sorted by `product_id` to prevent deadlocks and negative stock races between simultaneous online checkouts and POS counter bills.
4. **Immutable Audit Trail**: Posted invoices, stock movements, and journal entries cannot be edited or deleted. Refunds/returns issue a **Credit Note** (or **Debit Note** for purchases) with its own reversing journal entry and stock-in movement.
5. **Sequential Invoice Numbering**: Uses a locked sequence table per financial year (`FY 2026-27`) to guarantee gap-free GST invoice numbers (e.g., `DE/26-27/00001`).

---

## 6. Scalability & Future Expansion Path

- **Read/Analytics Offloading**: Heavy reporting queries in `analytics` and `gst` can read from PostgreSQL materialized views or a read replica without touching core code.
- **Background Workers**: Moving PDF rendering, notifications, and ML model training to dedicated Redis/ARQ worker containers is already isolated behind the queue interface.
- **Module Extraction**: Because modules avoid cross-module table joins for writes and communicate via service interfaces, `ai` or `notifications` can be deployed as separate FastAPI services behind Nginx if traffic grows beyond a single node.
- **Multi-Branch Readiness**: `inventory_balances`, `sales_invoices`, and `staff` include a `branch_id` (defaulting to Morbi Main Store in Phase 1) so opening a second showroom in Rajkot or Tankara requires configuration rather than a schema rewrite.

---

## 7. Proposed Monorepo Folder Structure

```text
dariyalal-electronics/
├── .github/
│   └── workflows/                    # CI/CD pipelines (backend pytest/ruff, frontend tsc/build/playwright)
├── docs/                             # Living project documentation (Context, Architecture, Schema, API, Roadmap, Log)
├── infra/
│   ├── docker/                       # Dockerfiles & Nginx reverse-proxy configuration
│   └── compose/                      # docker-compose.yml & production overrides
├── scripts/                          # Seed scripts (Morbi locations, Chart of Accounts, GST slabs), DB backup/restore
├── .env.example                      # Safe template of all required environment variables
├── .gitignore
├── README.md
│
├── backend/
│   ├── alembic/                      # Database migration scripts & env.py
│   │   └── versions/
│   ├── alembic.ini
│   ├── pyproject.toml                # Dependencies, ruff, mypy, pytest configuration
│   ├── app/
│   │   ├── main.py                   # FastAPI application factory, router mounting, lifespan hooks
│   │   ├── core/                     # Config (Pydantic Settings), DB engine/session, security (JWT/Argon2),
│   │   │                             # RBAC dependencies, exceptions, logging, middleware, idempotency
│   │   ├── integrations/             # External adapters: object_storage (MinIO/S3), ollama_client,
│   │   │                             # email_sms_gateway, pdf_renderer
│   │   ├── shared/                   # Reusable base SQLAlchemy mixins, pagination schemas, Decimal helpers
│   │   ├── workers/                  # Redis/ARQ background jobs (notifications, PDFs, AI index/forecast jobs)
│   │   └── modules/                  # Domain-isolated Modular Monolith modules
│   │       ├── auth/                 # router.py, service.py, repository.py, models.py, schemas.py
│   │       ├── staff/
│   │       ├── catalog/              # products, variants, categories, brands, media
│   │       ├── inventory/            # balances, movements, serial_numbers
│   │       ├── customers/
│   │       ├── suppliers/
│   │       ├── purchases/            # POs, GRNs, purchase bills
│   │       ├── orders/               # cart, checkout, order state machine
│   │       ├── sales/                # POS & online invoices, credit notes, payments
│   │       ├── delivery/             # Morbi/village serviceability, dispatch, COD settlement
│   │       ├── finance/              # EMI plans & finance enquiries
│   │       ├── accounting/           # chart of accounts, journal entries, ledger, financial statements
│   │       ├── gst/                  # HSN tax slabs, CGST/SGST/IGST engine, GSTR-1/3B reports
│   │       ├── promotions/           # offers & coupons
│   │       ├── analytics/            # KPIs, margins, stock turnover aggregations
│   │       ├── ai/                   # assistant/, recommendations/, forecasting/
│   │       ├── notifications/
│   │       └── settings/
│   └── tests/
│       ├── unit/                     # Pure domain logic tests (GST math, EMI calc, accounting rules)
│       ├── integration/              # API + PostgreSQL + transaction concurrency tests
│       └── conftest.py
│
└── frontend/
    ├── index.html
    ├── package.json
    ├── tsconfig.json
    ├── vite.config.ts
    ├── tailwind.config.ts
    ├── tests/
    │   └── e2e/                      # Playwright end-to-end tests
    └── src/
        ├── main.tsx
        ├── App.tsx
        ├── routes/                   # Route definitions, lazy loading, Customer & Admin RBAC guards
        ├── layouts/
        │   ├── StorefrontLayout.tsx  # Customer e-commerce header, search, AI chat drawer, footer
        │   └── AdminLayout.tsx       # Admin sidebar, role-filtered navigation, topbar alerts
        ├── components/               # Reusable UI primitives (Button, DataTable, Modal, Form inputs, MapPicker)
        ├── features/                 # Feature-based vertical slices
        │   ├── auth/
        │   ├── storefront/           # Home, product listing, product detail, pincode serviceability widget
        │   ├── cart-checkout/        # Cart drawer, address picker, coupon, checkout
        │   ├── orders/               # Customer order tracking & invoice download
        │   ├── pos/                  # Fast counter POS billing UI & receipt printing
        │   ├── catalog-admin/        # Products, variants, categories, brands management
        │   ├── inventory/            # Stock balances, serial/IMEI lookup, adjustments
        │   ├── purchases/            # Suppliers, POs, purchase bills
        │   ├── delivery/             # Morbi/village zones (Leaflet+OSM), dispatch board
        │   ├── finance-emi/          # EMI calculator widget & admin enquiry pipeline
        │   ├── accounting-gst/       # Chart of accounts, journal viewer, Trial Balance, GSTR-1/3B
        │   ├── analytics-ai/         # Recharts KPI dashboards, AI assistant widget, forecast views
        │   └── settings-staff/       # Store settings, staff roles, audit logs
        ├── hooks/                    # Shared hooks (useAuth, useDebounce, useServiceability, usePermission)
        ├── services/
        │   └── api/                  # Axios instance, interceptors (token refresh), typed API clients per feature
        ├── store/                    # Zustand stores (authStore, cartStore, uiStore)
        ├── types/                    # Shared TypeScript interfaces & API response types
        ├── utils/                    # INR currency formatting, GST display helpers, date/validation utils
        ├── constants/                # Route paths, role/permission constants, Morbi default map center
        └── styles/                   # Global Tailwind entry & theme tokens
```

---

## 8. Recommended Architectural Refinements (Within Proposed Stack)

| Area | Refinement | Justification |
| :--- | :--- | :--- |
| **Frontend State & Fetching** | Add **TanStack Query** + **Zustand** | Eliminates boilerplate API caching, loading/error states, and stale data bugs between Admin edits and UI views. |
| **Object Storage (Local)** | Use **MinIO** in Docker Compose | Provides S3-compatible APIs locally so production migration to AWS S3 / Cloudflare R2 requires zero code changes. |
| **Background Queue** | Use **Redis + ARQ** (async Python worker) | Native `asyncio` integration with FastAPI & SQLAlchemy async without Celery's heavy broker overhead. |
| **Vector/Semantic Search** | Use **PostgreSQL (`pgvector` or JSONB + Scikit-learn)** | Supports RAG product search for Ollama inside existing PostgreSQL without adding a separate vector database. |
