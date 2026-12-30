"""Idempotent development/test database seed script for Dariyalal Electronics.

IMPORTANT:
    All categories, brands, products, prices, and specifications defined in
    this script are FICTIONAL SAMPLE DATA for local development and testing
    only. They do not represent actual Dariyalal Electronics showroom inventory.

Usage (from backend/ using the project virtual environment):
    .\\.venv\\Scripts\\python.exe ..\\scripts\\seed_dev_data.py
"""

from __future__ import annotations

import asyncio
from decimal import Decimal
import os
from pathlib import Path
import sys
from typing import Any

from dotenv import load_dotenv
from sqlalchemy import func, or_, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import selectinload

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

load_dotenv(BACKEND_DIR / ".env", override=False)

from app.core.database import dispose_engine, get_session_factory  # noqa: E402
from app.core.security import PasswordValidationError, hash_password  # noqa: E402
from app.models import Brand, Category, Product, User, UserRole  # noqa: E402

SAMPLE_CATEGORIES: list[dict[str, Any]] = [
    {
        "name": "Televisions",
        "slug": "televisions",
        "description": "[Sample Dev Data] 4K Ultra HD, QLED, and Smart Android/Google TVs.",
    },
    {
        "name": "Refrigerators",
        "slug": "refrigerators",
        "description": "[Sample Dev Data] Double-door, triple-door, and frost-free refrigerators.",
    },
    {
        "name": "Washing Machines",
        "slug": "washing-machines",
        "description": "[Sample Dev Data] Front-load and top-load automatic washing machines.",
    },
    {
        "name": "Air Conditioners",
        "slug": "air-conditioners",
        "description": "[Sample Dev Data] Energy-efficient inverter split air conditioners.",
    },
    {
        "name": "Kitchen Appliances",
        "slug": "kitchen-appliances",
        "description": "[Sample Dev Data] Microwave ovens, mixer grinders, and everyday kitchen appliances.",
    },
]

SAMPLE_BRANDS: list[dict[str, Any]] = [
    {
        "name": "Samsung",
        "slug": "samsung",
        "description": "[Sample Dev Data] Consumer electronics and home appliances.",
    },
    {
        "name": "LG",
        "slug": "lg",
        "description": "[Sample Dev Data] Smart TVs, Dual Inverter ACs, and home appliances.",
    },
    {
        "name": "Sony",
        "slug": "sony",
        "description": "[Sample Dev Data] Bravia televisions and home entertainment systems.",
    },
    {
        "name": "Whirlpool",
        "slug": "whirlpool",
        "description": "[Sample Dev Data] Refrigerators, cooling systems, and laundry appliances.",
    },
    {
        "name": "Bosch",
        "slug": "bosch",
        "description": "[Sample Dev Data] Precision front-load washers and kitchen appliances.",
    },
]

SAMPLE_PRODUCTS: list[dict[str, Any]] = [
    {
        "name": "Samsung Crystal 4K UHD 55-Inch Smart TV",
        "slug": "samsung-crystal-4k-uhd-55-inch-smart-tv",
        "sku": "DEV-SAM-TV55-001",
        "model_number": "UA55DUE70BKLXL",
        "description": "[Sample Dev Data] 55-inch 4K Crystal Processor Smart LED TV with HDR10+ support and sleek bezel-less design.",
        "category_slug": "televisions",
        "brand_slug": "samsung",
        "mrp": Decimal("64900.00"),
        "selling_price": Decimal("46990.00"),
        "specifications": {
            "screen_size": "55 Inch",
            "resolution": "4K Ultra HD (3840 x 2160)",
            "display_type": "LED",
            "refresh_rate": "50 Hz",
            "smart_platform": "Tizen OS",
            "hdmi_ports": 3,
        },
        "warranty_information": "1 Year Comprehensive + 1 Year Additional Panel Warranty (Sample)",
        "is_active": True,
    },
    {
        "name": "Sony Bravia 43-Inch 4K Ultra HD Google TV",
        "slug": "sony-bravia-43-inch-4k-ultra-hd-google-tv",
        "sku": "DEV-SON-TV43-002",
        "model_number": "KD-43X64L",
        "description": "[Sample Dev Data] 43-inch 4K HDR Google TV powered by X1 Processor with Dolby Audio and Apple AirPlay.",
        "category_slug": "televisions",
        "brand_slug": "sony",
        "mrp": Decimal("59900.00"),
        "selling_price": Decimal("42990.00"),
        "specifications": {
            "screen_size": "43 Inch",
            "resolution": "4K Ultra HD (3840 x 2160)",
            "processor": "X1 4K Processor",
            "audio_output": "20W Open Baffle Speaker",
            "smart_platform": "Google TV",
            "hdmi_ports": 3,
        },
        "warranty_information": "2 Years Manufacturer Warranty (Sample)",
        "is_active": True,
    },
    {
        "name": "LG 272L 3-Star Frost-Free Double Door Refrigerator",
        "slug": "lg-272l-3-star-frost-free-double-door-refrigerator",
        "sku": "DEV-LG-REF272-003",
        "model_number": "GL-S312SPZX",
        "description": "[Sample Dev Data] 272-litre convertible double-door refrigerator with Smart Inverter Compressor and Multi Air Flow.",
        "category_slug": "refrigerators",
        "brand_slug": "lg",
        "mrp": Decimal("36490.00"),
        "selling_price": Decimal("28990.00"),
        "specifications": {
            "capacity_litres": 272,
            "energy_rating": "3 Star",
            "defrost_type": "Frost Free",
            "compressor": "Smart Inverter",
            "convertible": True,
            "finish": "Shiny Steel",
        },
        "warranty_information": "1 Year Product + 10 Years Compressor Warranty (Sample)",
        "is_active": True,
    },
    {
        "name": "Whirlpool 240L Triple-Door Frost-Free Refrigerator",
        "slug": "whirlpool-240l-triple-door-frost-free-refrigerator",
        "sku": "DEV-WHR-REF240-004",
        "model_number": "FP-263D-PROTTON",
        "description": "[Sample Dev Data] 240-litre three-door refrigerator with dedicated Active Fresh Zone for fruits and vegetables.",
        "category_slug": "refrigerators",
        "brand_slug": "whirlpool",
        "mrp": Decimal("32950.00"),
        "selling_price": Decimal("25490.00"),
        "specifications": {
            "capacity_litres": 240,
            "configuration": "Triple Door",
            "defrost_type": "Frost Free",
            "shelf_material": "Toughened Glass",
            "stabilizer_free_operation": "160V - 300V",
        },
        "warranty_information": "1 Year Product + 10 Years Compressor Warranty (Sample)",
        "is_active": True,
    },
    {
        "name": "Bosch 8kg 5-Star Front Load Washing Machine",
        "slug": "bosch-8kg-5-star-front-load-washing-machine",
        "sku": "DEV-BOS-WM8-005",
        "model_number": "WAJ28262IN",
        "description": "[Sample Dev Data] 8 kg fully automatic front-load washer with EcoSilence Drive motor and inbuilt heater.",
        "category_slug": "washing-machines",
        "brand_slug": "bosch",
        "mrp": Decimal("48490.00"),
        "selling_price": Decimal("36990.00"),
        "specifications": {
            "capacity_kg": 8,
            "load_type": "Front Load",
            "energy_rating": "5 Star",
            "max_spin_rpm": 1200,
            "inbuilt_heater": True,
            "motor": "EcoSilence Drive",
        },
        "warranty_information": "2 Years Product + 12 Years Motor Warranty (Sample)",
        "is_active": True,
    },
    {
        "name": "Samsung 7kg EcoBubble Top Load Washing Machine",
        "slug": "samsung-7kg-ecobubble-top-load-washing-machine",
        "sku": "DEV-SAM-WM7-006",
        "model_number": "WA70BG4441YYTL",
        "description": "[Sample Dev Data] 7 kg Digital Inverter top-load washer featuring EcoBubble wash and Soft Closing Door.",
        "category_slug": "washing-machines",
        "brand_slug": "samsung",
        "mrp": Decimal("22500.00"),
        "selling_price": Decimal("17990.00"),
        "specifications": {
            "capacity_kg": 7,
            "load_type": "Top Load",
            "energy_rating": "5 Star",
            "max_spin_rpm": 700,
            "drum_type": "Diamond Drum",
            "motor": "Digital Inverter",
        },
        "warranty_information": "2 Years Product + 20 Years Digital Inverter Motor Warranty (Sample)",
        "is_active": True,
    },
    {
        "name": "LG 1.5 Ton 5-Star Dual Inverter Split AC",
        "slug": "lg-1-5-ton-5-star-dual-inverter-split-ac",
        "sku": "DEV-LG-AC15-007",
        "model_number": "TS-Q19YNZE",
        "description": "[Sample Dev Data] 1.5 Ton AI Convertible 6-in-1 Dual Inverter Split AC with copper condenser and anti-virus HD filter.",
        "category_slug": "air-conditioners",
        "brand_slug": "lg",
        "mrp": Decimal("75990.00"),
        "selling_price": Decimal("46490.00"),
        "specifications": {
            "capacity_ton": "1.5 Ton",
            "energy_rating": "5 Star",
            "compressor": "Dual Inverter",
            "condenser_coil": "100% Copper with Ocean Black Protection",
            "refrigerant": "R32",
            "convertible_modes": "6-in-1",
        },
        "warranty_information": "1 Year Product + 5 Years PCB + 10 Years Compressor Warranty (Sample)",
        "is_active": True,
    },
    {
        "name": "Whirlpool 1.5 Ton 3-Star Inverter Split AC",
        "slug": "whirlpool-1-5-ton-3-star-inverter-split-ac",
        "sku": "DEV-WHR-AC15-008",
        "model_number": "SAI18P34MC0",
        "description": "[Sample Dev Data] 1.5 Ton 3D Cool Inverter Split AC engineered for high ambient summer temperatures up to 52°C.",
        "category_slug": "air-conditioners",
        "brand_slug": "whirlpool",
        "mrp": Decimal("56200.00"),
        "selling_price": Decimal("34990.00"),
        "specifications": {
            "capacity_ton": "1.5 Ton",
            "energy_rating": "3 Star",
            "compressor": "Intellisense Inverter",
            "condenser_coil": "100% Copper",
            "refrigerant": "R32",
            "ambient_cooling": "Up to 52°C",
        },
        "warranty_information": "1 Year Product + 10 Years Compressor Warranty (Sample)",
        "is_active": True,
    },
    {
        "name": "Bosch TrueMixx Pro 1000W Mixer Grinder",
        "slug": "bosch-truemixx-pro-1000w-mixer-grinder",
        "sku": "DEV-BOS-MG1000-009",
        "model_number": "MGM8842MIN",
        "description": "[Sample Dev Data] Heavy-duty 1000W mixer grinder with Stone Pounding Technology and 4 stainless-steel jars.",
        "category_slug": "kitchen-appliances",
        "brand_slug": "bosch",
        "mrp": Decimal("10290.00"),
        "selling_price": Decimal("6990.00"),
        "specifications": {
            "power_watts": 1000,
            "jars_included": 4,
            "blade_material": "Stainless Steel",
            "speed_settings": "3 Speed + Pulse",
            "overload_protection": True,
        },
        "warranty_information": "2 Years Product Warranty (Sample)",
        "is_active": True,
    },
    {
        "name": "Samsung 28L SlimFry Convection Microwave Oven",
        "slug": "samsung-28l-slimfry-convection-microwave-oven",
        "sku": "DEV-SAM-MW28-010",
        "model_number": "CE1041DSB3",
        "description": "[Sample Dev Data] 28-litre convection microwave oven with Ceramic Enamel cavity, SlimFry mode, and Tandoor Auto Cook.",
        "category_slug": "kitchen-appliances",
        "brand_slug": "samsung",
        "mrp": Decimal("19500.00"),
        "selling_price": Decimal("14990.00"),
        "specifications": {
            "capacity_litres": 28,
            "type": "Convection",
            "cavity_material": "Ceramic Enamel",
            "turntable_diameter_mm": 318,
            "child_safety_lock": True,
        },
        "warranty_information": "1 Year Product + 10 Years Ceramic Cavity Warranty (Sample)",
        "is_active": True,
    },
]


async def seed_database() -> None:
    """Insert development categories, brands, products, and initial admin idempotently."""
    session_factory = get_session_factory()

    stats: dict[str, dict[str, int]] = {
        "categories": {"inserted": 0, "existing": 0},
        "brands": {"inserted": 0, "existing": 0},
        "products": {"inserted": 0, "existing": 0},
        "admin_users": {"inserted": 0, "existing": 0},
    }

    async with session_factory() as session:
        try:
            # 1. Seed Categories (preserve existing records)
            category_by_slug: dict[str, Category] = {}
            for item in SAMPLE_CATEGORIES:
                existing_cat = await session.scalar(
                    select(Category).where(
                        or_(
                            Category.slug == item["slug"],
                            func.lower(Category.name) == item["name"].lower(),
                        )
                    )
                )
                if existing_cat is not None:
                    category_by_slug[item["slug"]] = existing_cat
                    stats["categories"]["existing"] += 1
                    continue

                cat = Category(
                    name=item["name"],
                    slug=item["slug"],
                    description=item["description"],
                    is_active=True,
                )
                session.add(cat)
                await session.flush()
                category_by_slug[item["slug"]] = cat
                stats["categories"]["inserted"] += 1

            # 2. Seed Brands (preserve existing records)
            brand_by_slug: dict[str, Brand] = {}
            for item in SAMPLE_BRANDS:
                existing_brand = await session.scalar(
                    select(Brand).where(
                        or_(
                            Brand.slug == item["slug"],
                            func.lower(Brand.name) == item["name"].lower(),
                        )
                    )
                )
                if existing_brand is not None:
                    brand_by_slug[item["slug"]] = existing_brand
                    stats["brands"]["existing"] += 1
                    continue

                brand = Brand(
                    name=item["name"],
                    slug=item["slug"],
                    description=item["description"],
                    is_active=True,
                )
                session.add(brand)
                await session.flush()
                brand_by_slug[item["slug"]] = brand
                stats["brands"]["inserted"] += 1

            # 3. Seed Products (preserve existing records)
            for item in SAMPLE_PRODUCTS:
                existing_prod = await session.scalar(
                    select(Product).where(
                        or_(
                            Product.sku == item["sku"],
                            Product.slug == item["slug"],
                        )
                    )
                )
                if existing_prod is not None:
                    stats["products"]["existing"] += 1
                    continue

                category = category_by_slug[item["category_slug"]]
                brand = brand_by_slug[item["brand_slug"]]

                product = Product(
                    name=item["name"],
                    slug=item["slug"],
                    sku=item["sku"],
                    model_number=item["model_number"],
                    description=item["description"],
                    category_id=category.id,
                    brand_id=brand.id,
                    mrp=item["mrp"],
                    selling_price=item["selling_price"],
                    specifications=item["specifications"],
                    warranty_information=item["warranty_information"],
                    is_active=item["is_active"],
                )
                session.add(product)
                stats["products"]["inserted"] += 1

            # 4. Seed initial development ADMIN user if none exists
            existing_admin = await session.scalar(
                select(User).where(User.role == UserRole.ADMIN.value).limit(1)
            )
            if existing_admin is not None:
                stats["admin_users"]["existing"] += 1
            else:
                admin_email = os.getenv("SEED_ADMIN_EMAIL", "").strip().lower()
                admin_password = os.getenv("SEED_ADMIN_PASSWORD", "")
                admin_name = (
                    os.getenv("SEED_ADMIN_FULL_NAME", "Dariyalal Dev Admin").strip()
                    or "Dariyalal Dev Admin"
                )
                admin_phone = os.getenv("SEED_ADMIN_PHONE", "").strip() or None

                if (
                    not admin_email
                    or not admin_password
                    or "CHANGE_ME" in admin_password
                ):
                    raise RuntimeError(
                        "No ADMIN user exists, and SEED_ADMIN_EMAIL / "
                        "SEED_ADMIN_PASSWORD are not configured in environment "
                        "variables (backend/.env)."
                    )

                existing_email = await session.scalar(
                    select(User.id).where(User.email == admin_email)
                )
                if existing_email is not None:
                    raise RuntimeError(
                        f"Cannot create ADMIN user: email {admin_email!r} is already registered."
                    )

                admin_user = User(
                    full_name=admin_name,
                    email=admin_email,
                    phone_number=admin_phone,
                    hashed_password=hash_password(admin_password, validate=True),
                    role=UserRole.ADMIN.value,
                    is_active=True,
                    is_verified=True,
                )
                session.add(admin_user)
                stats["admin_users"]["inserted"] += 1

            await session.commit()
        except (SQLAlchemyError, PasswordValidationError, ValueError, RuntimeError):
            await session.rollback()
            raise

        # 5. Verify final database totals & relationships
        total_categories = int(
            await session.scalar(select(func.count(Category.id))) or 0
        )
        total_brands = int(await session.scalar(select(func.count(Brand.id))) or 0)
        total_products = int(
            await session.scalar(select(func.count(Product.id))) or 0
        )
        total_admins = int(
            await session.scalar(
                select(func.count(User.id)).where(User.role == UserRole.ADMIN.value)
            )
            or 0
        )

        products_with_links = list(
            (
                await session.scalars(
                    select(Product)
                    .options(selectinload(Product.category), selectinload(Product.brand))
                    .order_by(Product.sku.asc())
                )
            ).all()
        )
        for p in products_with_links:
            if p.category is None:
                raise RuntimeError(f"Product {p.sku} is missing a category link.")
            if p.brand_id is not None and p.brand is None:
                raise RuntimeError(f"Product {p.sku} is missing a brand link.")

    print("=== Dariyalal Electronics Development Seed Summary ===")
    for entity, counts in stats.items():
        print(
            f"- {entity}: inserted={counts['inserted']}, "
            f"already_present={counts['existing']}"
        )
    print(
        f"Database totals -> categories={total_categories}, "
        f"brands={total_brands}, products={total_products}, admin_users={total_admins}"
    )
    print(
        f"Verified relationships across {len(products_with_links)} product records."
    )


async def main() -> None:
    try:
        await seed_database()
    finally:
        await dispose_engine()


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    try:
        asyncio.run(main())
    except Exception as exc:
        print(f"Seed failed: {exc}", file=sys.stderr)
        sys.exit(1)
