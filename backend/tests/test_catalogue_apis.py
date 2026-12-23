import uuid

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password
from app.models.user import User, UserRole

TEST_PASSWORD = "Morbi@Cat2026!"


def _auth_headers(db_url: str, *, role: UserRole, email: str) -> dict[str, str]:
    """Seed a test user in the isolated test DB and return Bearer auth headers."""
    engine = create_engine(db_url)
    try:
        with Session(engine) as session:
            user = User(
                full_name=f"{role.value.title()} User",
                email=email,
                hashed_password=hash_password(TEST_PASSWORD),
                role=role.value,
                is_active=True,
            )
            session.add(user)
            session.commit()
            session.refresh(user)
            token, _ = create_access_token(user.id, user.role)
            return {"Authorization": f"Bearer {token}"}
    finally:
        engine.dispose()


def _seed_category(
    client: TestClient,
    headers: dict[str, str],
    name: str,
    *,
    is_active: bool = True,
) -> dict:
    resp = client.post(
        "/api/v1/categories",
        headers=headers,
        json={"name": name, "description": f"{name} appliances", "is_active": is_active},
    )
    assert resp.status_code == 201
    return resp.json()


def _seed_brand(
    client: TestClient,
    headers: dict[str, str],
    name: str,
    *,
    is_active: bool = True,
) -> dict:
    resp = client.post(
        "/api/v1/brands",
        headers=headers,
        json={"name": name, "description": f"{name} official", "is_active": is_active},
    )
    assert resp.status_code == 201
    return resp.json()


def test_list_categories_and_brands_active_and_paginated(
    client: TestClient, clean_test_db: str
) -> None:
    """Public listing returns only active categories and brands with pagination."""
    admin_hdr = _auth_headers(clean_test_db, role=UserRole.ADMIN, email="catadmin@de.in")

    tv_cat = _seed_category(client, admin_hdr, "Televisions")
    _seed_category(client, admin_hdr, "Air Conditioners")
    inactive_cat = _seed_category(client, admin_hdr, "Legacy Audio", is_active=False)

    lg_brand = _seed_brand(client, admin_hdr, "LG")
    _seed_brand(client, admin_hdr, "Samsung")
    inactive_brand = _seed_brand(client, admin_hdr, "OldBrand", is_active=False)

    cats_resp = client.get("/api/v1/categories?page=1&page_size=1")
    assert cats_resp.status_code == 200
    assert cats_resp.json()["meta"]["total_items"] == 2
    assert cats_resp.json()["meta"]["total_pages"] == 2
    assert len(cats_resp.json()["data"]) == 1

    assert client.get(f"/api/v1/categories/{tv_cat['id']}").status_code == 200
    assert client.get(f"/api/v1/categories/{inactive_cat['id']}").status_code == 404
    assert client.get("/api/v1/categories?page=0").status_code == 422

    brands_resp = client.get("/api/v1/brands?page=1&page_size=10")
    assert brands_resp.status_code == 200
    assert brands_resp.json()["meta"]["total_items"] == 2
    assert client.get(f"/api/v1/brands/{lg_brand['id']}").status_code == 200
    assert client.get(f"/api/v1/brands/{inactive_brand['id']}").status_code == 404


def test_product_create_detail_search_filter_sort_and_pagination(
    client: TestClient, clean_test_db: str
) -> None:
    """Product creation, search, filtering, price range, sorting, and detail endpoints."""
    staff_hdr = _auth_headers(clean_test_db, role=UserRole.STAFF, email="staffcat@de.in")

    cat_tv = _seed_category(client, staff_hdr, "Smart TVs")
    cat_ac = _seed_category(client, staff_hdr, "Air Conditioners")
    brand_sony = _seed_brand(client, staff_hdr, "Sony")
    brand_voltas = _seed_brand(client, staff_hdr, "Voltas")

    p1 = client.post(
        "/api/v1/products",
        headers=staff_hdr,
        json={
            "name": "Sony Bravia 55 Inch 4K TV",
            "sku": "SONY-55X74L",
            "model_number": "KD-55X74L",
            "description": "4K Ultra HD Google TV",
            "category_id": cat_tv["id"],
            "brand_id": brand_sony["id"],
            "mrp": "69900.00",
            "selling_price": "54990.00",
            "specifications": {"screen_size": "55 inch", "resolution": "4K"},
            "warranty_information": "2 Years Sony India Warranty",
        },
    )
    assert p1.status_code == 201
    p1_data = p1.json()
    assert p1_data["mrp"] == "69900.00"
    assert p1_data["selling_price"] == "54990.00"
    assert p1_data["category"]["slug"] == "smart-tvs"
    assert p1_data["brand"]["slug"] == "sony"

    p2 = client.post(
        "/api/v1/products",
        headers=staff_hdr,
        json={
            "name": "Voltas 1.5 Ton Inverter AC",
            "sku": "VOL-183V-VECTRA",
            "model_number": "183V-VECTRA-PLATINA",
            "category_id": cat_ac["id"],
            "brand_id": brand_voltas["id"],
            "mrp": "45990.00",
            "selling_price": "35490.00",
            "specifications": {"capacity": "1.5 Ton", "star_rating": "3 Star"},
        },
    )
    assert p2.status_code == 201

    p3 = client.post(
        "/api/v1/products",
        headers=staff_hdr,
        json={
            "name": "Generic Stabilizer 4kVA",
            "sku": "STAB-4KVA",
            "model_number": "VG-400",
            "category_id": cat_ac["id"],
            "brand_id": None,
            "mrp": "4500.00",
            "selling_price": "3800.00",
        },
    )
    assert p3.status_code == 201

    # Inactive product must not appear in public search/list/detail
    client.post(
        "/api/v1/products",
        headers=staff_hdr,
        json={
            "name": "Discontinued Model",
            "sku": "DISC-001",
            "category_id": cat_tv["id"],
            "mrp": "10000.00",
            "selling_price": "8000.00",
            "is_active": False,
        },
    )

    # Public listing
    all_resp = client.get("/api/v1/products?page=1&page_size=2")
    assert all_resp.status_code == 200
    assert all_resp.json()["meta"]["total_items"] == 3
    assert all_resp.json()["meta"]["total_pages"] == 2
    assert len(all_resp.json()["data"]) == 2

    # Search by product name and by model number
    by_name = client.get("/api/v1/products?search=Bravia")
    assert by_name.status_code == 200
    assert [x["sku"] for x in by_name.json()["data"]] == ["SONY-55X74L"]

    by_model = client.get("/api/v1/products?search=VECTRA-PLATINA")
    assert by_model.status_code == 200
    assert [x["sku"] for x in by_model.json()["data"]] == ["VOL-183V-VECTRA"]

    # Filter by category & brand
    by_cat_brand = client.get(
        f"/api/v1/products?category_id={cat_ac['id']}&brand_id={brand_voltas['id']}"
    )
    assert by_cat_brand.status_code == 200
    assert len(by_cat_brand.json()["data"]) == 1

    # Price range filtering
    by_price = client.get("/api/v1/products?min_price=10000&max_price=40000")
    assert by_price.status_code == 200
    assert [x["sku"] for x in by_price.json()["data"]] == ["VOL-183V-VECTRA"]

    # Invalid price range
    assert (
        client.get("/api/v1/products?min_price=50000&max_price=10000").status_code
        == 400
    )

    # Sorting by price ascending
    sorted_price = client.get("/api/v1/products?sort=price_asc")
    assert sorted_price.status_code == 200
    assert [x["sku"] for x in sorted_price.json()["data"]] == [
        "STAB-4KVA",
        "VOL-183V-VECTRA",
        "SONY-55X74L",
    ]

    # Detail by ID and by slug
    by_id = client.get(f"/api/v1/products/{p1_data['id']}")
    assert by_id.status_code == 200
    assert by_id.json()["specifications"]["resolution"] == "4K"

    by_slug = client.get(f"/api/v1/products/slug/{p1_data['slug']}")
    assert by_slug.status_code == 200
    assert by_slug.json()["id"] == p1_data["id"]

    assert client.get(f"/api/v1/products/{uuid.uuid4()}").status_code == 404
    assert client.get("/api/v1/products/slug/discontinued-model").status_code == 404


def test_product_updates_validation_duplicates_and_deactivation(
    client: TestClient, clean_test_db: str
) -> None:
    """Validate update field preservation, duplicate SKU/slug, invalid FKs, and soft delete."""
    admin_hdr = _auth_headers(clean_test_db, role=UserRole.ADMIN, email="prodadmin@de.in")
    cat = _seed_category(client, admin_hdr, "Refrigerators")
    brand = _seed_brand(client, admin_hdr, "Whirlpool")

    created = client.post(
        "/api/v1/products",
        headers=admin_hdr,
        json={
            "name": "Whirlpool 265L Frost Free",
            "sku": "WHR-265L",
            "model_number": "IF-INV-278",
            "description": "Convertible double door fridge",
            "category_id": cat["id"],
            "brand_id": brand["id"],
            "mrp": "32000.00",
            "selling_price": "26990.00",
            "warranty_information": "10 Years Compressor",
        },
    ).json()

    # Duplicate SKU & slug rejected
    dup_sku = client.post(
        "/api/v1/products",
        headers=admin_hdr,
        json={
            "name": "Another Fridge",
            "sku": "WHR-265L",
            "category_id": cat["id"],
            "mrp": "20000.00",
            "selling_price": "18000.00",
        },
    )
    assert dup_sku.status_code == 409

    # Invalid category_id & brand_id rejected
    bad_cat = client.post(
        "/api/v1/products",
        headers=admin_hdr,
        json={
            "name": "Bad Cat Item",
            "sku": "BAD-CAT",
            "category_id": str(uuid.uuid4()),
            "mrp": "1000.00",
            "selling_price": "900.00",
        },
    )
    assert bad_cat.status_code == 400

    bad_brand = client.post(
        "/api/v1/products",
        headers=admin_hdr,
        json={
            "name": "Bad Brand Item",
            "sku": "BAD-BRAND",
            "category_id": cat["id"],
            "brand_id": str(uuid.uuid4()),
            "mrp": "1000.00",
            "selling_price": "900.00",
        },
    )
    assert bad_brand.status_code == 400

    # Invalid selling_price > mrp rejected
    bad_price = client.post(
        "/api/v1/products",
        headers=admin_hdr,
        json={
            "name": "Overpriced",
            "sku": "BAD-PRICE",
            "category_id": cat["id"],
            "mrp": "1000.00",
            "selling_price": "1200.00",
        },
    )
    assert bad_price.status_code == 422

    # Partial PUT preserves omitted fields (description, model_number, warranty_information)
    updated = client.put(
        f"/api/v1/products/{created['id']}",
        headers=admin_hdr,
        json={"selling_price": "25990.00"},
    )
    assert updated.status_code == 200
    assert updated.json()["selling_price"] == "25990.00"
    assert updated.json()["description"] == "Convertible double door fridge"
    assert updated.json()["model_number"] == "IF-INV-278"
    assert updated.json()["warranty_information"] == "10 Years Compressor"

    # Cannot deactivate category while active product is assigned
    blocked_cat_del = client.delete(
        f"/api/v1/categories/{cat['id']}",
        headers=admin_hdr,
    )
    assert blocked_cat_del.status_code == 409

    # Deactivating brand preserves product brand_id relationship
    deact_brand = client.delete(
        f"/api/v1/brands/{brand['id']}",
        headers=admin_hdr,
    )
    assert deact_brand.status_code == 200
    assert deact_brand.json()["is_active"] is False

    # Soft-deactivate product
    deact_prod = client.delete(
        f"/api/v1/products/{created['id']}",
        headers=admin_hdr,
    )
    assert deact_prod.status_code == 200
    assert deact_prod.json()["is_active"] is False
    assert client.get(f"/api/v1/products/{created['id']}").status_code == 404

    # Now category can be deactivated safely
    ok_cat_del = client.delete(
        f"/api/v1/categories/{cat['id']}",
        headers=admin_hdr,
    )
    assert ok_cat_del.status_code == 200
    assert ok_cat_del.json()["is_active"] is False


def test_catalogue_management_requires_admin_or_staff(
    client: TestClient, clean_test_db: str
) -> None:
    """Unauthenticated and CUSTOMER users cannot create, update, or deactivate items."""
    cust_hdr = _auth_headers(clean_test_db, role=UserRole.CUSTOMER, email="custcat@de.in")
    admin_hdr = _auth_headers(clean_test_db, role=UserRole.ADMIN, email="admcat@de.in")

    cat = _seed_category(client, admin_hdr, "Mobiles")
    brand = _seed_brand(client, admin_hdr, "Apple")
    prod = client.post(
        "/api/v1/products",
        headers=admin_hdr,
        json={
            "name": "iPhone 16",
            "sku": "IPH-16-128",
            "category_id": cat["id"],
            "brand_id": brand["id"],
            "mrp": "79900.00",
            "selling_price": "74900.00",
        },
    ).json()

    protected_calls = [
        ("post", "/api/v1/categories", {"name": "Blocked Cat"}),
        ("put", f"/api/v1/categories/{cat['id']}", {"name": "Blocked Rename"}),
        ("delete", f"/api/v1/categories/{cat['id']}", None),
        ("post", "/api/v1/brands", {"name": "Blocked Brand"}),
        ("put", f"/api/v1/brands/{brand['id']}", {"name": "Blocked Brand Rename"}),
        ("delete", f"/api/v1/brands/{brand['id']}", None),
        (
            "post",
            "/api/v1/products",
            {
                "name": "Blocked Prod",
                "sku": "BLK-1",
                "category_id": cat["id"],
                "mrp": "100.00",
                "selling_price": "90.00",
            },
        ),
        ("put", f"/api/v1/products/{prod['id']}", {"selling_price": "70000.00"}),
        ("delete", f"/api/v1/products/{prod['id']}", None),
    ]

    for method, url, payload in protected_calls:
        unauth = getattr(client, method)(url, json=payload) if payload else getattr(client, method)(url)
        assert unauth.status_code == 401

        cust = (
            getattr(client, method)(url, headers=cust_hdr, json=payload)
            if payload
            else getattr(client, method)(url, headers=cust_hdr)
        )
        assert cust.status_code == 403
