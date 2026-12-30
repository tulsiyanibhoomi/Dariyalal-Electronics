# Dariyalal Electronics – Development Roadmap

This roadmap breaks the **Dariyalal Electronics** platform into **8 incremental, manageable phases** tailored for daily AI-assisted development sessions. Each phase builds cleanly on the previous one without premature complexity.

---

## Phase Overview

1. **Phase 1**: Project Scaffolding, Infrastructure & Authentication Foundation
2. **Phase 2**: Store Settings, Serviceability (Morbi & Villages), Catalogue & Media
3. **Phase 3**: Inventory, Serial Tracking, Suppliers & Purchases
4. **Phase 4**: Customer Storefront, Cart, Orders, Offers & Local Delivery
5. **Phase 5**: Counter POS Billing, GST Engine & Double-Entry Accounting
6. **Phase 6**: Finance & EMI Enquiries, Notifications & Staff Polish
7. **Phase 7**: Business Analytics Dashboard & AI/ML Suite (Ollama + Scikit-learn)
8. **Phase 8**: End-to-End QA, Performance Hardening, CI/CD & Production Deployment

---

## Phase 1: Project Scaffolding, Infrastructure & Auth Foundation

- **Objective**: Establish the runnable monorepo skeleton (`backend/`, `frontend/`, Docker Compose, CI) and secure JWT + RBAC authentication.
- **Modules Involved**: `core` (config, DB, security, middleware), `auth`, `staff` (basic roles/seed), `settings` (basic health/branch seed).
- **Dependencies**: None (greenfield foundation).
- **Expected Deliverables**:
  - Docker Compose (`postgres`, `redis`, `minio`, `backend`, `frontend`).
  - FastAPI app with `/api/v1/health`, Alembic setup, structured logging, error envelope.
  - `users`, `roles`, `permissions`, `refresh_tokens`, `branches` migrations & seed script.
  - `/api/v1/auth/*` endpoints (`register`, `login`, `refresh`, `logout`, `me`) with Argon2id hashing and rotating HttpOnly refresh tokens.
  - React + Vite + TypeScript + Tailwind CSS app shell with `StorefrontLayout`, `AdminLayout`, Axios client with silent token refresh, and login/register pages.
  - GitHub Actions workflow running `ruff`/`pytest` and `tsc`/`eslint`/build.
- **Testing Requirements**:
  - Pytest unit & integration tests for password hashing, JWT issuance, refresh token rotation & reuse revocation, and RBAC permission guards.
- **Completion Criteria**:
  - `docker compose up` starts all core services cleanly; `/api/v1/health` returns 200; auth tests pass; Admin login routes to `/admin` and Customer login routes to `/`.

---

## Phase 2: Store Settings, Serviceability, Product Catalogue & Media

- **Objective**: Enable admin management of Morbi/nearby-village serviceability, tax slabs (HSN/GST), categories, brands, products, variants, and images; expose public browsing APIs and storefront catalogue UI.
- **Modules Involved**: `settings`, `delivery` (serviceable locations master), `catalog` (`products`, `variants`, `categories`, `brands`, `media`), `gst` (tax slabs / HSN master).
- **Dependencies**: Phase 1 (Auth, RBAC, MinIO, DB).
- **Expected Deliverables**:
  - Alembic migrations for `serviceable_locations`, `categories`, `brands`, `tax_slabs`, `products`, `product_variants`, `product_images`, `system_settings`.
  - Admin UI for managing Categories, Brands, Products, Variants, HSN/GST slabs, and MinIO image uploads.
  - Admin UI + Leaflet/OpenStreetMap picker for Morbi showroom & serviceable nearby villages/pincodes.
  - Customer Storefront Home, Product Listing (filters by category, brand, price, specs, search), Product Detail page, and Pincode/Village Serviceability Checker.
- **Testing Requirements**:
  - Pytest tests for SKU uniqueness, variant pricing validation, HSN slab lookup, and `/store/serviceability/check` boundary cases.
  - Component/Playwright test for browsing, filtering, and checking Morbi vs. non-serviceable pincode.
- **Completion Criteria**:
  - Admin can create a multi-variant electronics product with images and GST slab; any visitor can browse/search the catalogue and test pincode serviceability.
- **Progress Note (Day 6–7)**: Backend Category/Brand/Product APIs and Customer Storefront UI (Home, Catalogue with search/filters/sorting/pagination, and Product Details) are implemented; serviceability, media uploads, and Admin UI remain pending for subsequent sessions.

---

## Phase 3: Inventory, Serial Tracking, Suppliers & Purchases

- **Objective**: Track real-time stock per branch, enforce serial/IMEI tracking for electronics, manage suppliers, and record purchases (PO $\rightarrow$ GRN/Purchase Bill $\rightarrow$ Stock-In).
- **Modules Involved**: `inventory`, `suppliers`, `purchases`.
- **Dependencies**: Phase 2 (`product_variants`, `tax_slabs`, `branches`).
- **Expected Deliverables**:
  - Migrations for `inventory_balances`, `inventory_movements`, `serial_numbers`, `suppliers`, `purchase_orders`, `purchase_bills`, `purchase_bill_items`.
  - Atomic stock-in and adjustment service with `SELECT ... FOR UPDATE` locking and immutable movement ledger.
  - Admin UI for Suppliers, Purchase Orders, Purchase Bill entry (with GST input tax breakdown and serial/IMEI capture), and Stock Ledger/Low-Stock alerts.
- **Testing Requirements**:
  - Pytest tests verifying stock balance updates on purchase bill posting, serial number uniqueness/status transitions, and rejection of negative stock adjustments.
- **Completion Criteria**:
  - Recording a Purchase Bill increases stock balances, registers serial numbers as `in_stock`, and logs `purchase_in` movements accurately.

---

## Phase 4: Customer Storefront Orders, Offers & Local Delivery

- **Objective**: Complete the end-to-end online e-commerce ordering pipeline with offers/coupons, backend serviceability enforcement, stock reservation, and local Morbi delivery management.
- **Modules Involved**: `customers`, `promotions`, `orders`, `delivery`.
- **Dependencies**: Phase 2 (Catalogue, Serviceable Locations) & Phase 3 (Inventory reservation/deduction).
- **Expected Deliverables**:
  - Migrations for `customers`, `customer_addresses`, `offers_coupons`, `carts`, `cart_items`, `orders`, `order_items`, `deliveries`.
  - Persistent cart (guest session merge on login), coupon/offer validation engine, `/checkout/preview`, and idempotent `/store/orders`.
  - Order lifecycle state machine (`pending` $\rightarrow$ `confirmed` $\rightarrow$ `packed` $\rightarrow$ `out_for_delivery` $\rightarrow$ `delivered` / `cancelled`).
  - Admin Delivery Dispatch board with Leaflet + OpenStreetMap drop-off pins and COD collection tracking.
  - Customer Order History & live status tracking UI.
- **Testing Requirements**:
  - Pytest concurrency test simulating two simultaneous checkouts for the last unit in stock (must succeed once and return `409 Conflict` once).
  - Pytest tests for non-serviceable address rejection and coupon calculation edge cases.
  - Playwright E2E test for customer signup $\rightarrow$ add to cart $\rightarrow$ apply coupon $\rightarrow$ Morbi checkout $\rightarrow$ order confirmation.
- **Completion Criteria**:
  - Customers in Morbi/configured villages can place online orders; out-of-zone addresses are blocked on the backend; stock reserves and releases cleanly on cancellation.

---

## Phase 5: Counter POS Billing, GST Engine & Double-Entry Accounting

- **Objective**: Build the unified sales invoicing engine (Counter POS + Online Orders), GST invoice PDFs, GSTR reports, and fully automated double-entry accounting.
- **Modules Involved**: `sales`, `gst`, `accounting`, `customers` (walk-in POS & B2B GSTIN).
- **Dependencies**: Phase 3 (Inventory/Purchases) & Phase 4 (Orders).
- **Expected Deliverables**:
  - Migrations for `sales_invoices`, `sales_invoice_items`, `payments`, `accounts` (Chart of Accounts seed), `journal_entries`, `journal_lines`.
  - Counter POS Billing UI (barcode/SKU search, quick customer lookup, serial selection, split payments Cash/UPI/Card, instant print/PDF GST invoice).
  - Automatic GST split (`CGST + SGST` for Gujarat `24` vs. `IGST` for inter-state B2B), sequential FY invoice numbering (`DE/26-27/...`), and Credit Note returns.
  - Atomic double-entry posting on every Sales Invoice, Purchase Bill, Payment, and Credit Note.
  - Admin Accounting & GST screens: General Ledger, Trial Balance, P&L, Balance Sheet, GSTR-1 & GSTR-3B summary with CSV export.
- **Testing Requirements**:
  - Pytest financial invariant suite: assert `SUM(debit) == SUM(credit)` across all transaction types, exact `Decimal` GST rounding, Trial Balance zero-difference check, and immutability of posted invoices/journals.
  - Purchase Bill ITC + Sales Invoice Output GST reconciliation tests.
- **Completion Criteria**:
  - Every sale (POS or online) and purchase posts balanced ledger entries in the same DB transaction, generates compliant GST invoices, and reconciles cleanly in Trial Balance and GSTR-3B.

---

## Phase 6: Finance & EMI Enquiries, Notifications & Staff Governance

- **Objective**: Add EMI calculators and finance enquiry workflows, multi-channel notification dispatch, and complete staff/audit governance.
- **Modules Involved**: `finance`, `notifications`, `staff`, `settings`.
- **Dependencies**: Phase 2 (Products), Phase 5 (Sales linking when EMI converts to sale).
- **Expected Deliverables**:
  - Migrations for `emi_plans`, `emi_enquiries`, `notifications`, `audit_logs`.
  - Storefront EMI calculator widget on product pages and EMI Enquiry submission form.
  - Admin Finance/EMI Lead pipeline (`new` $\rightarrow$ `contacted` $\rightarrow$ `docs_collected` $\rightarrow$ `approved` $\rightarrow$ `converted_to_sale`) with conversion link to POS/Sales Invoice.
  - Redis + ARQ background worker for async email/SMS-adapter notifications and in-app admin alerts (low stock, new online order, new EMI lead).
  - Admin Staff Management & Audit Log viewer.
- **Testing Requirements**:
  - Pytest tests for EMI calculation accuracy, enquiry status transitions, audit log creation on sensitive admin actions, and notification queue dispatch.
- **Completion Criteria**:
  - Customers can estimate EMIs and submit enquiries; staff can track leads to sale conversion; low-stock and order notifications trigger reliably.

---

## Phase 7: Business Analytics & AI/ML Intelligence Suite

- **Objective**: Deliver interactive Recharts business analytics, the grounded Ollama AI Shopping Assistant, Scikit-learn product recommendations, and demand/inventory forecasting.
- **Modules Involved**: `analytics`, `ai.assistant`, `ai.recommendations`, `ai.forecasting`.
- **Dependencies**: Phase 3 (Inventory), Phase 4 (Orders), Phase 5 (Sales/Accounting).
- **Expected Deliverables**:
  - Migrations for `ai_chat_sessions`, `ai_chat_messages`, `product_recommendations`, `demand_forecasts`.
  - Admin Analytics Dashboard (Recharts): daily/monthly revenue, gross margin, category & brand performance, payment mode mix, dead-stock & inventory turnover.
  - `ai.assistant`: Ollama client + tool-calling/RAG pipeline querying live catalogue, prices, stock, and Morbi serviceability, exposed via floating Storefront chat widget.
  - `ai.recommendations`: Scikit-learn hybrid similarity + co-purchase batch job populating `product_recommendations`, rendered on Product Detail and Cart pages.
  - `ai.forecasting`: Scikit-learn demand prediction & reorder recommendation job visualized in Admin Inventory Intelligence.
- **Testing Requirements**:
  - Pytest tests with mocked Ollama responses verifying tool-grounded price/stock lookup, prompt-injection guardrails, and fallback behavior when Ollama is offline.
  - Unit tests for Scikit-learn recommendation & forecasting pipeline shapes/non-negative outputs.
- **Completion Criteria**:
  - Analytics charts reflect live accounting/sales totals; AI assistant answers product/delivery questions accurately from DB; recommendations and reorder forecasts render in UI.

---

## Phase 8: End-to-End QA, Hardening, CI/CD & Deployment Readiness

- **Objective**: Harden security, performance, test coverage, and documentation for capstone evaluation and real-world readiness.
- **Modules Involved**: All modules.
- **Dependencies**: Phases 1–7 complete.
- **Expected Deliverables**:
  - Full Playwright E2E suite (Customer browse $\rightarrow$ AI chat $\rightarrow$ EMI enquiry $\rightarrow$ Checkout; Admin POS sale $\rightarrow$ Purchase $\rightarrow$ GST export $\rightarrow$ Trial Balance).
  - Security audit (rate limits, CORS, secret scan, SQL injection/XSS review, dependency audit).
  - Production Dockerfiles, Nginx reverse-proxy config, backup/restore scripts for PostgreSQL & MinIO, and updated architecture/user documentation.
- **Testing Requirements**:
  - All Pytest and Playwright suites passing in CI; zero failing lint/type checks; load sanity check on catalog & checkout endpoints.
- **Completion Criteria**:
  - Clean CI green build, reproducible Docker deployment, and verified demo dataset for Dariyalal Electronics (Morbi).
