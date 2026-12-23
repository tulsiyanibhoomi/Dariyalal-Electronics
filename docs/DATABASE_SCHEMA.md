# Dariyalal Electronics – High-Level Database Schema

> **Status**: Incremental Implementation — **Phase 1 (Day 5B–5D)**: `categories`, `brands`, `products`, `users`, and `refresh_tokens` tables implemented and migrated; remaining domain tables remain conceptual designs for upcoming phases.

### 2.5 `refresh_tokens` (Day 5C)
- **Purpose**: Server-side session persistence for opaque refresh tokens supporting rotation, expiration, logout revocation, and family-wide reuse detection.
- **Columns**:
  - `id` (`UUID`, PK)
  - `user_id` (`UUID`, FK $\rightarrow$ `users.id` `ON DELETE CASCADE`, NOT NULL, INDEX)
  - `token_hash` (`VARCHAR(64)`, NOT NULL, UNIQUE, INDEX — SHA-256 hex digest; raw tokens are never stored)
  - `family_id` (`UUID`, NOT NULL, INDEX — groups rotated tokens belonging to the same login session)
  - `replaced_by_token_id` (`UUID`, FK $\rightarrow$ `refresh_tokens.id` `ON DELETE SET NULL`, NULL)
  - `expires_at` (`TIMESTAMPTZ`, NOT NULL, INDEX)
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `now()`)
  - `revoked_at` (`TIMESTAMPTZ`, NULL)
  - `user_agent` (`VARCHAR(255)`, NULL)
  - `ip_address` (`VARCHAR(64)`, NULL)
- **Constraints & Indexes**:
  - Unique index `ix_refresh_tokens_token_hash` on `token_hash`; indexes on `user_id`, `family_id`, `expires_at`.
  - Check constraints `ck_refresh_tokens_token_hash_sha256_len` (`char_length(token_hash) = 64`) and `ck_refresh_tokens_expires_after_created` (`expires_at > created_at`).

---

## 1. Database Design Principles

1. **PostgreSQL as Single Source of Truth**: Relational ACID storage for operational retail, e-commerce, GST, and double-entry accounting data.
2. **Primary Keys**: `UUID` (`postgresql.UUID(as_uuid=True)`, generated via `uuid.uuid4`) for core domain entities (`categories`, `brands`, `products`, `users`, `orders`, `invoices`), and `BIGINT` identity keys for high-volume append-only ledger/log tables (`inventory_movements`, `journal_lines`, `audit_logs`).
3. **Monetary & Tax Precision**: `NUMERIC(14, 2)` (`Decimal` in Python) for all prices, discounts, taxes, and accounting amounts; `NUMERIC(5, 2)` for GST rates (`5.00`, `12.00`, `18.00`, `28.00`). Floating-point types (`FLOAT`/`DOUBLE`) are strictly prohibited for money.
4. **Structured Attributes**: PostgreSQL `JSONB` for flexible electronics specifications, category attribute templates, and audit snapshots.
5. **Timestamps & Deletion Rules**: Every table uses timezone-aware UTC timestamps (`TIMESTAMPTZ` `created_at`, `updated_at`). Master entities use `is_active` for safe deactivation; parent FKs use `RESTRICT` or `SET NULL` where appropriate to protect historical records. Financial ledger and finalized invoice tables are **append-only / immutable**.
6. **Separation of Concerns**: `products` does **not** store inventory stock quantities—stock levels, movements, and serial/IMEI tracking live in the `inventory` module so multi-branch stock and atomic locking stay cleanly separated.

### 2.5 `refresh_tokens` (Day 5C)
- **Purpose**: Server-side session persistence for opaque refresh tokens supporting rotation, expiration, logout revocation, and family-wide reuse detection.
- **Columns**:
  - `id` (`UUID`, PK)
  - `user_id` (`UUID`, FK $\rightarrow$ `users.id` `ON DELETE CASCADE`, NOT NULL, INDEX)
  - `token_hash` (`VARCHAR(64)`, NOT NULL, UNIQUE, INDEX — SHA-256 hex digest; raw tokens are never stored)
  - `family_id` (`UUID`, NOT NULL, INDEX — groups rotated tokens belonging to the same login session)
  - `replaced_by_token_id` (`UUID`, FK $\rightarrow$ `refresh_tokens.id` `ON DELETE SET NULL`, NULL)
  - `expires_at` (`TIMESTAMPTZ`, NOT NULL, INDEX)
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `now()`)
  - `revoked_at` (`TIMESTAMPTZ`, NULL)
  - `user_agent` (`VARCHAR(255)`, NULL)
  - `ip_address` (`VARCHAR(64)`, NULL)
- **Constraints & Indexes**:
  - Unique index `ix_refresh_tokens_token_hash` on `token_hash`; indexes on `user_id`, `family_id`, `expires_at`.
  - Check constraints `ck_refresh_tokens_token_hash_sha256_len` (`char_length(token_hash) = 64`) and `ck_refresh_tokens_expires_after_created` (`expires_at > created_at`).

---

## 2. Implemented Models (Day 4)

### 2.1 `categories`
- **Purpose**: Hierarchical product categorization (e.g., Televisions $\rightarrow$ Smart TVs, Home Appliances $\rightarrow$ Air Conditioners).
- **Columns**:
  - `id` (`UUID`, PK)
  - `name` (`VARCHAR(120)`, NOT NULL, UNIQUE)
  - `slug` (`VARCHAR(140)`, NOT NULL, UNIQUE, INDEX)
  - `description` (`TEXT`, NULL)
  - `parent_id` (`UUID`, FK $\rightarrow$ `categories.id` `ON DELETE SET NULL`, NULL, INDEX)
  - `is_active` (`BOOLEAN`, NOT NULL, DEFAULT `true`, INDEX)
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `now()`)
  - `updated_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `now()`)
- **Constraints & Relationships**:
  - Unique constraints on `name` and `slug`.
  - Check constraint `ck_categories_no_self_parent`: `parent_id IS NULL OR parent_id <> id`.
  - Self-referential `parent` / `children` relationship and `products` one-to-many relationship.

### 2.2 `brands`
- **Purpose**: Electronics & appliance manufacturers (e.g., Samsung, LG, Sony, Voltas, Whirlpool).
- **Columns**:
  - `id` (`UUID`, PK)
  - `name` (`VARCHAR(120)`, NOT NULL, UNIQUE)
  - `slug` (`VARCHAR(140)`, NOT NULL, UNIQUE, INDEX)
  - `description` (`TEXT`, NULL)
  - `logo_url` (`VARCHAR(500)`, NULL)
  - `is_active` (`BOOLEAN`, NOT NULL, DEFAULT `true`, INDEX)
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `now()`)
  - `updated_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `now()`)
- **Constraints & Relationships**:
  - Unique constraints on `name` and `slug`.
  - One-to-many relationship to `products`.

### 2.3 `products`
- **Purpose**: Core electronics & appliance catalogue items with base MRP/selling pricing and structured technical specifications.
- **Columns**:
  - `id` (`UUID`, PK)
  - `name` (`VARCHAR(200)`, NOT NULL, INDEX)
  - `slug` (`VARCHAR(220)`, NOT NULL, UNIQUE, INDEX)
  - `sku` (`VARCHAR(64)`, NOT NULL, UNIQUE, INDEX)
  - `model_number` (`VARCHAR(100)`, NULL, INDEX)
  - `description` (`TEXT`, NULL)
  - `category_id` (`UUID`, FK $\rightarrow$ `categories.id` `ON DELETE RESTRICT`, NOT NULL, INDEX)
  - `brand_id` (`UUID`, FK $\rightarrow$ `brands.id` `ON DELETE SET NULL`, NULL, INDEX)
  - `mrp` (`NUMERIC(14, 2)`, NOT NULL)
  - `selling_price` (`NUMERIC(14, 2)`, NOT NULL)
  - `specifications` (`JSONB`, NOT NULL, DEFAULT `'{}'::jsonb`)
  - `warranty_information` (`TEXT`, NULL)
  - `is_active` (`BOOLEAN`, NOT NULL, DEFAULT `true`, INDEX)
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `now()`)
  - `updated_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `now()`)
- **Constraints & Relationships**:
  - Unique constraints on `slug` and `sku`.
  - `ck_products_mrp_non_negative`: `mrp >= 0`.
  - `ck_products_selling_price_non_negative`: `selling_price >= 0`.
  - `ck_products_selling_price_lte_mrp`: `selling_price <= mrp` (Indian Legal Metrology compliance: selling price cannot exceed printed MRP).
  - `category` (`ON DELETE RESTRICT` to prevent orphan/broken catalogue items) and `brand` (`ON DELETE SET NULL` since brand is optional).

### 2.4 `users` (Day 5A)
- **Purpose**: Core identity table for customers, store staff, and administrators.
- **Columns**:
  - `id` (`UUID`, PK)
  - `full_name` (`VARCHAR(150)`, NOT NULL)
  - `email` (`VARCHAR(320)`, NOT NULL, UNIQUE, INDEX — normalized to trimmed lowercase)
  - `phone_number` (`VARCHAR(20)`, NULL — unique when non-null)
  - `hashed_password` (`VARCHAR(255)`, NOT NULL — Argon2id hash)
  - `role` (`VARCHAR(50)`, NOT NULL, DEFAULT `'CUSTOMER'`, INDEX — initial values `CUSTOMER`, `ADMIN`, `STAFF`; stored as `VARCHAR(50)` for future role/RBAC extensibility)
  - `is_active` (`BOOLEAN`, NOT NULL, DEFAULT `true`, INDEX)
  - `is_verified` (`BOOLEAN`, NOT NULL, DEFAULT `false`)
  - `last_login_at` (`TIMESTAMPTZ`, NULL)
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `now()`)
  - `updated_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `now()`)
- **Constraints & Indexes**:
  - `ix_users_email` (unique index), `uq_users_phone_number_not_null` (PostgreSQL partial unique index `WHERE phone_number IS NOT NULL`).
  - `ck_users_full_name_not_empty`, `ck_users_email_normalized` (`email = lower(btrim(email)) AND char_length(email) > 3`), `ck_users_role_not_empty`.
  - Indexes on `is_active` and `role`.

### 2.5 `refresh_tokens` (Day 5C)
- **Purpose**: Server-side session persistence for opaque refresh tokens supporting rotation, expiration, logout revocation, and family-wide reuse detection.
- **Columns**:
  - `id` (`UUID`, PK)
  - `user_id` (`UUID`, FK $\rightarrow$ `users.id` `ON DELETE CASCADE`, NOT NULL, INDEX)
  - `token_hash` (`VARCHAR(64)`, NOT NULL, UNIQUE, INDEX — SHA-256 hex digest; raw tokens are never stored)
  - `family_id` (`UUID`, NOT NULL, INDEX — groups rotated tokens belonging to the same login session)
  - `replaced_by_token_id` (`UUID`, FK $\rightarrow$ `refresh_tokens.id` `ON DELETE SET NULL`, NULL)
  - `expires_at` (`TIMESTAMPTZ`, NOT NULL, INDEX)
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `now()`)
  - `revoked_at` (`TIMESTAMPTZ`, NULL)
  - `user_agent` (`VARCHAR(255)`, NULL)
  - `ip_address` (`VARCHAR(64)`, NULL)
- **Constraints & Indexes**:
  - Unique index `ix_refresh_tokens_token_hash` on `token_hash`; indexes on `user_id`, `family_id`, `expires_at`.
  - Check constraints `ck_refresh_tokens_token_hash_sha256_len` (`char_length(token_hash) = 64`) and `ck_refresh_tokens_expires_after_created` (`expires_at > created_at`).

---

## 3. High-Level Entity Relationship Diagram (Full Target System)

```mermaid
erDiagram
    USERS ||--o{ REFRESH_TOKENS : has
    USERS ||--o| CUSTOMERS : profile
    USERS ||--o| STAFF_PROFILES : profile
    ROLES ||--o{ STAFF_PROFILES : assigned

    CATEGORIES ||--o{ CATEGORIES : parent_of
    CATEGORIES ||--o{ PRODUCTS : contains
    BRANDS ||--o{ PRODUCTS : manufactures
    TAX_SLABS ||--o{ PRODUCTS : taxes
    PRODUCTS ||--o{ PRODUCT_IMAGES : has
    PRODUCTS ||--o{ PRODUCT_VARIANTS : has

    BRANCHES ||--o{ INVENTORY_BALANCES : stores
    PRODUCTS ||--o{ INVENTORY_BALANCES : tracked_in
    PRODUCTS ||--o{ INVENTORY_MOVEMENTS : logs
    PRODUCTS ||--o{ SERIAL_NUMBERS : tracks

    SUPPLIERS ||--o{ PURCHASE_ORDERS : receives
    PURCHASE_ORDERS ||--o{ PURCHASE_BILLS : billed_by
    PURCHASE_BILLS ||--o{ PURCHASE_BILL_ITEMS : contains

    CUSTOMERS ||--o{ CUSTOMER_ADDRESSES : has
    SERVICEABLE_LOCATIONS ||--o{ CUSTOMER_ADDRESSES : validates
    CUSTOMERS ||--o{ ORDERS : places
    ORDERS ||--o{ ORDER_ITEMS : contains
    ORDERS ||--o| DELIVERIES : fulfilled_by
    ORDERS ||--o| SALES_INVOICES : generates

    CUSTOMERS ||--o{ SALES_INVOICES : billed_to
    SALES_INVOICES ||--o{ SALES_INVOICE_ITEMS : contains
    SALES_INVOICES ||--o{ PAYMENTS : paid_by
    CUSTOMERS ||--o{ EMI_ENQUIRIES : submits
    PRODUCTS ||--o{ EMI_ENQUIRIES : for_product

    ACCOUNTS ||--o{ JOURNAL_LINES : categorized_by
    JOURNAL_ENTRIES ||--o{ JOURNAL_LINES : comprises
    SALES_INVOICES ||--o| JOURNAL_ENTRIES : posts
    PURCHASE_BILLS ||--o| JOURNAL_ENTRIES : posts
    PAYMENTS ||--o| JOURNAL_ENTRIES : posts
```

### 2.5 `refresh_tokens` (Day 5C)
- **Purpose**: Server-side session persistence for opaque refresh tokens supporting rotation, expiration, logout revocation, and family-wide reuse detection.
- **Columns**:
  - `id` (`UUID`, PK)
  - `user_id` (`UUID`, FK $\rightarrow$ `users.id` `ON DELETE CASCADE`, NOT NULL, INDEX)
  - `token_hash` (`VARCHAR(64)`, NOT NULL, UNIQUE, INDEX — SHA-256 hex digest; raw tokens are never stored)
  - `family_id` (`UUID`, NOT NULL, INDEX — groups rotated tokens belonging to the same login session)
  - `replaced_by_token_id` (`UUID`, FK $\rightarrow$ `refresh_tokens.id` `ON DELETE SET NULL`, NULL)
  - `expires_at` (`TIMESTAMPTZ`, NOT NULL, INDEX)
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `now()`)
  - `revoked_at` (`TIMESTAMPTZ`, NULL)
  - `user_agent` (`VARCHAR(255)`, NULL)
  - `ip_address` (`VARCHAR(64)`, NULL)
- **Constraints & Indexes**:
  - Unique index `ix_refresh_tokens_token_hash` on `token_hash`; indexes on `user_id`, `family_id`, `expires_at`.
  - Check constraints `ck_refresh_tokens_token_hash_sha256_len` (`char_length(token_hash) = 64`) and `ck_refresh_tokens_expires_after_created` (`expires_at > created_at`).

---

## 4. Planned Domain Entities (Upcoming Phases)

### 4.1 Identity, Auth & Staff (Remaining Tables)
- **`roles`, `permissions`, `role_permissions`**: `id`, `name` (`super_admin`, `store_manager`, `cashier`, `inventory_clerk`, `accountant`, `delivery_staff`), `permission_code` (`pos:create`, `accounting:read`, etc.).
- **`staff_profiles`**: `id`, `user_id` (FK), `role_id` (FK), `branch_id` (FK), `employee_code`, `designation`, `joined_at`, timestamps.
- **`audit_logs`**: `id` (`BIGINT`), `actor_user_id` (FK), `action`, `entity_type`, `entity_id`, `before_json` (`JSONB`), `after_json` (`JSONB`), `created_at`.

### 4.2 Store Settings & Geography
- **`branches`**: `id`, `name`, `code`, `address`, `city` (`Morbi`), `state_code` (`24`), `gstin`, `latitude`, `longitude`, `is_default`, timestamps.
- **`serviceable_locations`**: `id`, `pincode`, `area_or_village_name`, `taluka`, `district` (`Morbi`), `latitude`, `longitude`, `delivery_fee`, `min_order_for_free_delivery`, `estimated_hours`, `cod_allowed`, `is_active`, timestamps.
- **`system_settings`**: `key` (PK), `value_json` (`JSONB`), `category` (`store`, `invoice`, `gst`, `ai`, `notifications`), `updated_by`, `updated_at`.

### 4.3 Catalogue Extensions & Tax (Phase 2)
- **`tax_slabs`**: `id`, `hsn_code` (unique), `description`, `gst_rate` (`5.00`, `12.00`, `18.00`, `28.00`), `cgst_rate`, `sgst_rate`, `igst_rate`, `is_active`, timestamps. *(Linked from `products.tax_slab_id` when GST module is added).*
- **`product_images`**: `id`, `product_id` (FK $\rightarrow$ `products.id` `ON DELETE CASCADE`), `object_key`, `url`, `is_primary`, `sort_order`, `created_at`.
- **`product_variants`** *(optional Phase 2/3 extension if SKU-level variants are separated from base `products`)*: `id`, `product_id` (FK), `variant_name`, `sku`, `barcode`, `mrp`, `selling_price`, `cost_price`, `is_active`.

### 4.4 Inventory & Serial Tracking (Phase 3)
- **`inventory_balances`**: `id`, `branch_id` (FK), `product_id` (FK $\rightarrow$ `products.id` `ON DELETE RESTRICT`), `quantity_on_hand`, `quantity_reserved`, `min_stock_threshold`, `updated_at` (Unique `(branch_id, product_id)`).
- **`inventory_movements`**: `id` (`BIGINT`), `branch_id` (FK), `product_id` (FK), `movement_type` (`purchase_in`, `sale_out`, `online_reserve`, `online_release`, `return_in`, `adjustment_in`, `adjustment_out`), `quantity_delta`, `unit_cost`, `reference_type`, `reference_id`, `created_by`, `created_at`.
- **`serial_numbers`**: `id`, `product_id` (FK), `branch_id` (FK), `serial_or_imei` (unique), `status` (`in_stock`, `reserved`, `sold`, `returned`, `defective`), `purchase_bill_item_id`, `sales_invoice_item_id`, `warranty_expires_at`, timestamps.

### 4.5 Customers, Suppliers & Purchases
- **`customers`**: `id`, `user_id` (nullable FK for walk-in POS customers), `full_name`, `phone`, `email`, `gstin` (optional for B2B), `loyalty_points`, `credit_balance`, timestamps.
- **`customer_addresses`**: `id`, `customer_id` (FK), `label`, `recipient_name`, `phone`, `address_line1`, `address_line2`, `village_or_area`, `pincode`, `serviceable_location_id` (nullable FK), `latitude`, `longitude`, `is_default`, timestamps.
- **`suppliers`**: `id`, `name`, `contact_person`, `phone`, `email`, `gstin`, `state_code`, `address`, `payment_terms_days`, `is_active`, timestamps.
- **`purchase_orders`**: `id`, `po_number`, `supplier_id` (FK), `branch_id` (FK), `status` (`draft`, `sent`, `partially_received`, `received`, `cancelled`), `expected_date`, `subtotal`, `tax_total`, `grand_total`, timestamps.
- **`purchase_bills`**: `id`, `bill_number`, `supplier_invoice_no`, `supplier_id` (FK), `purchase_order_id` (nullable FK), `branch_id` (FK), `bill_date`, `is_igst`, `subtotal`, `cgst_total`, `sgst_total`, `igst_total`, `grand_total`, `payment_status`, `journal_entry_id` (FK), timestamps.
- **`purchase_bill_items`**: `id`, `purchase_bill_id` (FK), `product_id` (FK), `quantity`, `unit_cost`, `hsn_code`, `gst_rate`, `tax_amount`, `line_total`.

### 4.6 Orders, Offers, Sales Billing & Delivery
- **`offers_coupons`**: `id`, `code` (unique), `title`, `discount_type` (`percentage`, `flat`), `discount_value`, `min_order_amount`, `max_discount_amount`, `applicable_category_id` (nullable FK), `applicable_brand_id` (nullable FK), `starts_at`, `ends_at`, `usage_limit`, `used_count`, `is_active`, timestamps.
- **`carts` & `cart_items`**: `id`, `customer_id` (nullable FK), `session_token`, `product_id` (FK), `quantity`, timestamps.
- **`orders`**: `id`, `order_number` (unique), `customer_id` (FK), `branch_id` (FK), `address_snapshot_json` (`JSONB`), `serviceable_location_id` (FK), `fulfillment_type` (`local_delivery`, `store_pickup`), `status`, `payment_method`, `payment_status`, `coupon_id` (nullable FK), `subtotal`, `discount_total`, `delivery_fee`, `tax_total`, `grand_total`, timestamps.
- **`order_items`**: `id`, `order_id` (FK), `product_id` (FK), `quantity`, `unit_price`, `discount_amount`, `gst_rate`, `tax_amount`, `line_total`.
- **`sales_invoices`**: `id`, `invoice_number` (unique per FY, e.g., `DE/26-27/0001`), `channel` (`pos_counter`, `online_order`), `order_id` (nullable FK), `customer_id` (FK), `branch_id` (FK), `invoice_date`, `customer_gstin`, `place_of_supply_state_code`, `is_igst`, `taxable_amount`, `cgst_total`, `sgst_total`, `igst_total`, `round_off`, `grand_total`, `status` (`finalized`, `credit_note_issued`), `pdf_object_key`, `journal_entry_id` (FK), `created_by`, `created_at`.
- **`sales_invoice_items`**: `id`, `invoice_id` (FK), `product_id` (FK), `hsn_code`, `quantity`, `unit_price`, `discount_amount`, `taxable_value`, `gst_rate`, `cgst_amount`, `sgst_amount`, `igst_amount`, `line_total`.
- **`payments`**: `id`, `reference_type` (`sales_invoice`, `purchase_bill`), `reference_id`, `party_type` (`customer`, `supplier`), `party_id`, `payment_mode`, `amount`, `transaction_ref`, `paid_at`, `journal_entry_id` (FK).
- **`deliveries`**: `id`, `order_id` (FK), `assigned_staff_id` (nullable FK), `delivery_slot`, `status`, `dispatched_at`, `delivered_at`, `cod_collected_amount`, `cod_settled`, `notes`, timestamps.

### 4.7 Finance & EMI Enquiries
- **`emi_plans`**: `id`, `lender_name`, `tenure_months`, `interest_rate_annual`, `min_amount`, `processing_fee`, `is_active`, timestamps.
- **`emi_enquiries`**: `id`, `enquiry_number` (unique), `customer_id` (nullable FK), `applicant_name`, `phone`, `village_or_city`, `product_id` (FK), `emi_plan_id` (nullable FK), `product_price`, `down_payment`, `tenure_months`, `status`, `assigned_staff_id`, `remarks`, timestamps.

### 4.8 Double-Entry Accounting & GST
- **`accounts` (Chart of Accounts)**: `id`, `code` (unique), `name`, `account_type` (`asset`, `liability`, `equity`, `income`, `expense`), `parent_id`, `is_system`, timestamps.
- **`journal_entries`**: `id`, `entry_number` (unique), `entry_date`, `source_type`, `source_id`, `narration`, `is_posted`, `created_by`, `created_at`.
- **`journal_lines`**: `id` (`BIGINT`), `journal_entry_id` (FK), `account_id` (FK), `debit_amount`, `credit_amount`, `party_type`, `party_id`. (Invariant: `SUM(debit_amount) == SUM(credit_amount)`).

### 4.9 AI, Forecasting & Notifications
- **`ai_chat_sessions` & `ai_chat_messages`**: `id`, `user_id` (nullable), `session_token`, `role`, `content`, `referenced_product_ids_json` (`JSONB`), `created_at`.
- **`product_recommendations`**: `source_product_id` (FK), `recommended_product_id` (FK), `score`, `reason_type`, `computed_at`.
- **`demand_forecasts`**: `id`, `product_id` (FK), `branch_id` (FK), `forecast_date`, `horizon_days`, `predicted_units`, `suggested_reorder_qty`, `confidence_score`, `model_version`, `generated_at`.
- **`notifications`**: `id`, `recipient_user_id` (FK), `channel`, `title`, `body`, `entity_type`, `entity_id`, `is_read`, `sent_at`.
