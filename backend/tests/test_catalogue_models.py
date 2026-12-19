from decimal import Decimal
from pathlib import Path
import uuid

from alembic.config import Config
from alembic.script import ScriptDirectory
import pytest
from sqlalchemy import Numeric, create_engine, inspect

from app.core.config import get_settings
from app.models import Base, Brand, Category, Product


def test_models_registered_in_metadata() -> None:
    """All three Phase 1 catalogue tables must be registered on Base.metadata."""
    assert {"categories", "brands", "products"}.issubset(
        Base.metadata.tables.keys()
    )


def test_category_self_referential_and_product_relationships() -> None:
    """Category supports parent-child hierarchy and links to Product."""
    categories_table = Base.metadata.tables["categories"]
    parent_fk = next(iter(categories_table.c.parent_id.foreign_keys))
    assert parent_fk.column.table.name == "categories"
    assert parent_fk.ondelete == "SET NULL"

    parent = Category(id=uuid.uuid4(), name="Televisions", slug="televisions")
    child = Category(
        id=uuid.uuid4(),
        name="Smart TVs",
        slug="smart-tvs",
        parent=parent,
    )
    assert child.parent is parent
    assert parent.children == [child]
    assert "products" in Category.__mapper__.relationships


def test_brand_relationship_and_constraints() -> None:
    """Brand enforces unique name/slug and relates to multiple products."""
    brands_table = Base.metadata.tables["brands"]
    unique_cols = {
        col.name
        for uc in brands_table.constraints
        if uc.__class__.__name__ == "UniqueConstraint"
        for col in uc.columns
    }
    unique_idx_cols = {
        col.name
        for idx in brands_table.indexes
        if idx.unique
        for col in idx.columns
    }
    assert "name" in unique_cols
    assert "slug" in unique_idx_cols
    assert "products" in Brand.__mapper__.relationships


def test_product_foreign_keys_and_no_inventory_columns() -> None:
    """Product FKs have expected targets/delete rules and no stock quantity column."""
    products_table = Base.metadata.tables["products"]

    assert "stock_quantity" not in products_table.c
    assert "quantity_on_hand" not in products_table.c

    category_fk = next(iter(products_table.c.category_id.foreign_keys))
    assert category_fk.column.table.name == "categories"
    assert category_fk.ondelete == "RESTRICT"
    assert products_table.c.category_id.nullable is False

    brand_fk = next(iter(products_table.c.brand_id.foreign_keys))
    assert brand_fk.column.table.name == "brands"
    assert brand_fk.ondelete == "SET NULL"
    assert products_table.c.brand_id.nullable is True

    category = Category(id=uuid.uuid4(), name="Appliances", slug="appliances")
    brand = Brand(id=uuid.uuid4(), name="Voltas", slug="voltas")
    product = Product(
        name="Split AC",
        slug="voltas-split-ac",
        sku="VOL-AC-001",
        category=category,
        brand=brand,
        mrp=Decimal("42000.00"),
        selling_price=Decimal("36500.00"),
        specifications={"capacity_ton": "1.5"},
    )
    assert product.category is category
    assert product.brand is brand


def test_product_monetary_precision_and_validation() -> None:
    """Monetary columns use Numeric(14, 2) and reject float/negative/above-MRP values."""
    products_table = Base.metadata.tables["products"]
    for col_name in ("mrp", "selling_price"):
        col_type = products_table.c[col_name].type
        assert isinstance(col_type, Numeric)
        assert col_type.precision == 14
        assert col_type.scale == 2
        assert col_type.asdecimal is True

    check_names = {
        c.name
        for c in products_table.constraints
        if c.__class__.__name__ == "CheckConstraint"
    }
    assert {
        "ck_products_mrp_non_negative",
        "ck_products_selling_price_non_negative",
        "ck_products_selling_price_lte_mrp",
    }.issubset(check_names)

    with pytest.raises(TypeError):
        Product(
            name="Test",
            slug="test",
            sku="TEST-FLOAT",
            category_id=uuid.uuid4(),
            mrp=1000.50,  # type: ignore[arg-type]
            selling_price=Decimal("900.00"),
        )

    with pytest.raises(ValueError):
        Product(
            name="Test",
            slug="test",
            sku="TEST-NEG",
            category_id=uuid.uuid4(),
            mrp=Decimal("-1.00"),
            selling_price=Decimal("0.00"),
        )

    bad_product = Product(
        name="Test",
        slug="test",
        sku="TEST-MRP",
        category_id=uuid.uuid4(),
        mrp=Decimal("1000.00"),
        selling_price=Decimal("1200.00"),
    )
    with pytest.raises(ValueError, match="selling_price cannot exceed mrp"):
        bad_product.validate_pricing()


def test_alembic_script_directory_has_single_head() -> None:
    """Alembic migration directory loads cleanly with one head revision."""
    backend_dir = Path(__file__).resolve().parents[1]
    alembic_cfg = Config(str(backend_dir / "alembic.ini"))
    script = ScriptDirectory.from_config(alembic_cfg)
    heads = script.get_heads()
    revisions = {rev.revision for rev in script.walk_revisions()}
    assert len(heads) == 1
    assert "7a62ca1dc180" in revisions


def test_postgresql_migrated_schema_matches_models() -> None:
    """Read-only inspection of live PostgreSQL tables when DATABASE_URL is configured."""
    settings = get_settings()
    if not settings.is_database_configured or not settings.database_url:
        pytest.skip("DATABASE_URL is not configured.")

    engine = create_engine(settings.database_url)
    try:
        with engine.connect() as conn:
            inspector = inspect(conn)
            tables = set(inspector.get_table_names())
            assert {"categories", "brands", "products", "alembic_version"}.issubset(
                tables
            )

            product_fks = {
                tuple(fk["constrained_columns"]): fk["referred_table"]
                for fk in inspector.get_foreign_keys("products")
            }
            assert product_fks == {
                ("category_id",): "categories",
                ("brand_id",): "brands",
            }
    finally:
        engine.dispose()
