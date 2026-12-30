# Dariyalal Electronics – Project Context

## 1. Project Overview

**Dariyalal Electronics** is a full-stack, AI-powered Retail Management and E-Commerce Platform built as a B.Tech Semester 8 individual capstone project for a real-world consumer electronics and home appliances retailer located in **Morbi, Gujarat, India**.

The platform unifies three interconnected pillars on a single backend and PostgreSQL database:
1. **Customer-Facing E-Commerce Website**: Product discovery across India, real-time stock visibility, AI shopping assistant, EMI/finance enquiry submission, and online ordering for serviceable Morbi & nearby village locations.
2. **Administrative Retail Management Dashboard**: End-to-end store operations including counter/POS billing, inventory & serial-number tracking, supplier purchases, delivery dispatch with map visualization, integrated double-entry accounting, and Indian GST compliance reports.
3. **AI-Powered Business Intelligence & Analytics System**: Conversational shopping and business assistant (Ollama), personalized product recommendations, and demand/sales forecasting (Scikit-learn) paired with interactive Recharts dashboards.

---

## 2. Business Context & Geographic Rules

- **Business Name**: Dariyalal Electronics
- **Location**: Morbi, Gujarat, India (State Code: `24` – Gujarat)
- **Domain**: Consumer Electronics, Home Appliances, Mobile Phones, Accessories, and After-Sales Warranty/EMI Retail.
- **Serviceability Model**:
  - **All-India Browsing**: Any visitor across India can browse the catalogue, compare specifications, check prices, read warranty details, and interact with the AI shopping assistant.
  - **Location-Restricted Purchasing & Delivery**: Checkout, Cash-on-Delivery (COD), and local store delivery are restricted to **Morbi city and admin-configured nearby villages/talukas** (validated by pincode, village/area master list, and delivery zone polygons/radii).
  - **Store Pickup Option**: Customers outside delivery zones (or nearby customers) may optionally place store-pickup enquiries/orders if enabled by admin settings.

---

## 3. Core Functional Scope

### Retail & Operations
- **Catalogue & Taxonomy**: Multi-brand, multi-category electronics catalogue with technical specifications, HSN codes, warranty periods, MRP vs. selling price, and product media.
- **Inventory & Serial Tracking**: Real-time stock quantities, reorder thresholds, stock movement ledger, and serial/IMEI number tracking for high-value electronics (TVs, ACs, refrigerators, smartphones).
- **Customers & Suppliers**: Customer profiles with multiple delivery addresses and credit/loyalty history; supplier profiles with GSTIN, credit terms, and payable ledgers.
- **Purchases**: Purchase orders, Goods Receipt Notes (GRN), supplier bills, purchase returns, and automatic inventory/ITC updates.
- **Sales, POS Billing & Orders**: Unified engine supporting both **in-store counter (POS) billing** and **online e-commerce orders**, generating GST-compliant PDF invoices and credit notes.
- **Delivery Management**: Admin-configurable serviceable villages/pincodes, delivery slot assignment, dispatch tracking, rider/vehicle notes, and Leaflet + OpenStreetMap visualization.
- **Finance & EMI Enquiries**: Monthly EMI estimators on product pages and structured EMI/finance enquiry workflows (capturing customer intent, preferred down payment, tenure, and lender partner such as Bajaj Finserv / HDFC / ICICI / in-house) for admin follow-up.

### Finance, Accounting & Tax Compliance
- **Double-Entry Accounting**: Automated, balanced journal entries posted atomically for every sale, purchase, receipt, payment, return, and expense. Chart of Accounts, General Ledger, Trial Balance, P&L, and Balance Sheet.
- **GST Engine**: HSN-based tax slabs (e.g., 5%, 12%, 18%, 28%), automatic intra-state (`CGST + SGST` for Gujarat) vs. inter-state (`IGST`) split, B2B (with customer GSTIN) vs. B2C classification, Input Tax Credit (ITC) tracking, and GSTR-1 / GSTR-3B exportable summaries.
- **Offers & Discounts**: Coupon codes, brand/category festival offers, combo pricing, and cart-level discount rules.

### Intelligence & Administration
- **Analytics**: Revenue, gross margin, GST liability, top-moving SKUs, dead-stock alerts, and payment-mode breakdowns.
- **AI Shopping Assistant**: Local LLM (Ollama) backed by live catalogue/stock/serviceability tools to answer customer questions accurately without hallucinating prices or availability.
- **Product Recommendations**: Hybrid content-based (specs/category/price) and behavioural (co-purchase/co-view) recommendations.
- **Sales Forecasting & Inventory Intelligence**: Scikit-learn demand forecasting to suggest reorder quantities and detect slow-moving or seasonal stock (e.g., ACs/coolers in summer, TVs/appliances during Diwali/Navratri).
- **Notifications, Staff & Settings**: Multi-role staff management (Super Admin, Store Manager, Cashier/Billing, Inventory Clerk, Delivery Staff, Accountant), audit logs, notification dispatch, and store configuration.

---

## 4. Technology Stack

| Layer | Technologies | Notes / Rationale |
| :--- | :--- | :--- |
| **Frontend** | React.js, TypeScript, Vite, Tailwind CSS, Recharts, Leaflet + OpenStreetMap | Single SPA with lazy-loaded Customer Storefront and Admin Dashboard shells. |
| **Backend** | Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.x | Async-ready REST API with strict schema validation and modular service layer. |
| **Database & Cache** | PostgreSQL 16+, Alembic, Redis | ACID transactions for financial integrity; Redis for caching, rate limiting, and background jobs. |
| **Security** | JWT (short-lived access tokens) + rotating refresh tokens, Argon2/bcrypt, RBAC | HttpOnly cookie refresh tokens, input validation, audit logging. |
| **AI / ML** | Python, Scikit-learn, Ollama (local LLM) | Local-first AI for privacy and zero per-token cost; optional external LLM fallback interface. |
| **Storage & DevOps** | S3-compatible Object Storage (MinIO locally), Docker & Docker Compose, GitHub Actions | Reproducible environments, automated lint/test CI pipelines. |
| **Testing** | Pytest (backend unit & integration), Playwright (frontend E2E) | Mandatory coverage on GST, accounting, inventory locking, and checkout flows. |

---

## 5. Current Development Status

- **Current Phase**: Phase 1 – Complete Backend Authentication, Session Management & RBAC (Day 5B–5D)
- **Completed**:
  - **Day 1**: Modular Monolith architecture, module boundaries, monorepo design, 8-phase roadmap, and core `docs/` suite created.
  - **Day 2**: Root monorepo scaffolding (`frontend/`, `backend/`, `docs/`, `scripts/`, `.gitignore`), minimal FastAPI application with `/api/v1/health` and environment config (`backend/.env.example`), and minimal React + TypeScript + Vite skeleton (`frontend/`) initialized and verified locally.
  - **Day 3**: PostgreSQL configuration (`DATABASE_URL` in `backend/.env.example` and `app/core/config.py`), SQLAlchemy 2.x async foundation (`app/core/database.py`), Alembic initialization (`alembic.ini`, `alembic/env.py`), and `GET /api/v1/health/db` connectivity endpoint added; local `backend/.env` configured and PostgreSQL connectivity confirmed.
  - **Day 4**: Refined `docs/DATABASE_SCHEMA.md`, implemented `Category`, `Brand`, and `Product` SQLAlchemy 2.x models in `backend/app/models/`, wired metadata registration into `alembic/env.py`, generated and applied Alembic migration `7a62ca1dc180_create_categories_brands_products.py`, and verified catalogue model tests.
  - **Day 5A**: Implemented `User` SQLAlchemy 2.x model and `UserRole` (`CUSTOMER`, `ADMIN`, `STAFF`) in `backend/app/models/user.py`, Argon2id password security utilities in `backend/app/core/security.py`, and migration `d83e3456d2ca_create_users_table.py`.
  - **Day 5B + 5C + 5D**: Completed backend authentication, refresh-token session management, and RBAC authorization: `RefreshToken` model + migration `6989e1363d9e_create_refresh_tokens_table.py`, Pydantic auth schemas (`app/schemas/auth.py`), JWT + SHA-256 refresh helpers (`app/core/security.py`), auth business service (`app/services/auth_service.py`), `/api/v1/auth/*` endpoints (`register`, `login`, `me`, `refresh`, `logout`) with HttpOnly cookie rotation & CSRF origin check, reusable RBAC dependencies (`app/core/dependencies.py`), protected demo routes (`/api/v1/access-check/*`), and 30 passing Pytest tests using an isolated `dariyalal_electronics_test` database.
  - **Day 6**: Implemented Product Catalogue backend APIs (`/api/v1/categories`, `/api/v1/brands`, `/api/v1/products`) with Pydantic schemas (`app/schemas/catalogue.py`), service layer (`app/services/catalogue_service.py`), SQL-level search/filtering/sorting/pagination, `ADMIN`/`STAFF` RBAC protection on writes, safe soft deactivation, and 34 passing Pytest tests (zero new DB migrations required).
  - **Day 7 + Sample Seed Setup**: Implemented initial customer-facing React + TypeScript + Tailwind storefront (`StorefrontLayout`, `HomePage`, `ProductsPage`, `ProductDetailPage`) and created idempotent dev seed script [`scripts/seed_dev_data.py`](../scripts/seed_dev_data.py) populating 5 sample categories, 5 brands, 10 fictional products, and 1 dev `ADMIN` account (credentials via env vars).
- **Next Immediate Step (Day 8)**: Implement next scheduled milestone (e.g., frontend authentication UI, product images/media, or store serviceability/admin catalogue management).

---

## 6. Important Constraints & Architectural Rules

1. **Modular Monolith First**: No microservices; modules communicate through clean Python service interfaces/events inside one deployable backend.
2. **Financial Precision**: All monetary values, tax calculations, and quantities must use `Decimal` (Python) and `NUMERIC(14, 2)` (PostgreSQL)—never floating-point types.
3. **ACID Accounting & Stock Integrity**: Operational writes (sales invoice, purchase bill, stock deduction) and their corresponding accounting journal entries must commit in the same database transaction.
4. **Immutability of Posted Financial Records**: Finalized invoices and posted journal entries are never deleted or overwritten; corrections use Credit/Debit Notes or reversing journal entries.
5. **Incremental Delivery**: Features are built phase-by-phase; do not implement tables, endpoints, or UI prematurely before their scheduled phase.
6. **Environment & Secrets Hygiene**: All credentials, keys, and environment-specific URLs live in `.env` (never committed); only `.env.example` is tracked in Git.
7. **Serviceability Enforcement**: Delivery eligibility must always be enforced on the backend during checkout—never rely solely on frontend validation.
