import { useCallback, useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import {
  ArrowRightIcon,
  ClockIcon,
  MapPinIcon,
  PhoneIcon,
  ShieldCheckIcon,
} from "../../components/Icons.tsx";
import { ProductCard } from "../../components/ProductCard.tsx";
import {
  CategoryGridSkeleton,
  EmptyState,
  ErrorBanner,
  ProductGridSkeleton,
} from "../../components/StateFeedback.tsx";
import { STORE_INFO } from "../../constants/store.ts";
import { fetchCategories, fetchProducts } from "../../services/api/catalogue.ts";
import type { Category, ProductListItem } from "../../types/catalogue.ts";

export function HomePage() {
  const location = useLocation();
  const [categories, setCategories] = useState<Category[]>([]);
  const [categoriesLoading, setCategoriesLoading] = useState(true);
  const [categoriesError, setCategoriesError] = useState<string | null>(null);

  const [featuredProducts, setFeaturedProducts] = useState<ProductListItem[]>([]);
  const [productsLoading, setProductsLoading] = useState(true);
  const [productsError, setProductsError] = useState<string | null>(null);

  const [reloadToken, setReloadToken] = useState(0);

  const retryLoad = useCallback(() => {
    setReloadToken((prev) => prev + 1);
  }, []);

  useEffect(() => {
    if (location.hash === "#contact") {
      const el = document.getElementById("contact");
      if (el) {
        el.scrollIntoView({ behavior: "smooth" });
      }
    }
  }, [location.hash]);

  useEffect(() => {
    const controller = new AbortController();

    setCategoriesLoading(true);
    setCategoriesError(null);
    fetchCategories(1, 8, controller.signal)
      .then((res) => {
        setCategories(res.data);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setCategoriesError(
          err instanceof Error ? err.message : "Failed to load categories."
        );
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setCategoriesLoading(false);
        }
      });

    setProductsLoading(true);
    setProductsError(null);
    fetchProducts({ page: 1, page_size: 4, sort: "newest" }, controller.signal)
      .then((res) => {
        setFeaturedProducts(res.data);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setProductsError(
          err instanceof Error ? err.message : "Failed to load products."
        );
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setProductsLoading(false);
        }
      });

    return () => controller.abort();
  }, [reloadToken]);

  return (
    <div>
      {/* Hero Section */}
      <section className="bg-gradient-to-br from-slate-900 via-blue-950 to-slate-900 text-white">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 sm:py-20 lg:px-8">
          <div className="max-w-3xl">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-blue-400/30 bg-blue-500/15 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-blue-200">
              <ShieldCheckIcon className="h-4 w-4 text-amber-400" />
              {STORE_INFO.city} Showroom
            </span>

            <h1 className="mt-5 text-3xl font-bold tracking-tight sm:text-5xl">
              {STORE_INFO.name}
            </h1>
            <p className="mt-4 text-base leading-relaxed text-slate-200 sm:text-lg">
              {STORE_INFO.tagline}. Explore Smart TVs, Inverter ACs,
              Refrigerators, Washing Machines, and Home Appliances with
              transparent showroom pricing and genuine brand warranties.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-4">
              <Link
                to="/products"
                className="inline-flex items-center gap-2 rounded-lg bg-amber-500 px-6 py-3 text-sm font-semibold text-slate-950 shadow-sm transition hover:bg-amber-400"
              >
                Shop Now
                <ArrowRightIcon className="h-4 w-4" />
              </Link>
              <a
                href="#contact"
                className="inline-flex items-center rounded-lg border border-slate-600 px-6 py-3 text-sm font-semibold text-white transition hover:border-slate-400 hover:bg-white/5"
              >
                Showroom Info
              </a>
            </div>
          </div>

          <div className="mt-12 grid grid-cols-1 gap-4 border-t border-white/10 pt-8 sm:grid-cols-3">
            <div className="rounded-lg bg-white/5 p-4">
              <h2 className="text-sm font-semibold text-white">
                Genuine Brand Warranty
              </h2>
              <p className="mt-1 text-xs text-slate-300">
                100% authentic electronics backed by official manufacturer service.
              </p>
            </div>
            <div className="rounded-lg bg-white/5 p-4">
              <h2 className="text-sm font-semibold text-white">
                Morbi & Nearby Village Delivery
              </h2>
              <p className="mt-1 text-xs text-slate-300">
                Browse from anywhere in India; fast local delivery around Morbi.
              </p>
            </div>
            <div className="rounded-lg bg-white/5 p-4">
              <h2 className="text-sm font-semibold text-white">
                Showroom Expert Guidance
              </h2>
              <p className="mt-1 text-xs text-slate-300">
                Compare verified specifications and transparent MRP vs. store prices.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Categories Section */}
      <section className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
        <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
          <div>
            <h2 className="text-2xl font-bold tracking-tight text-slate-900">
              Shop by Category
            </h2>
            <p className="mt-1 text-sm text-slate-600">
              Browse active electronics and home appliance categories in our catalogue.
            </p>
          </div>
          <Link
            to="/products"
            className="inline-flex items-center gap-1 text-sm font-semibold text-blue-700 hover:text-blue-900"
          >
            View all products
            <ArrowRightIcon className="h-4 w-4" />
          </Link>
        </div>

        {categoriesLoading ? (
          <CategoryGridSkeleton count={4} />
        ) : categoriesError ? (
          <ErrorBanner
            title="Could not load categories"
            message={categoriesError}
            onRetry={retryLoad}
          />
        ) : categories.length === 0 ? (
          <EmptyState
            title="No categories published yet"
            description="Categories added to the showroom catalogue will appear here automatically."
          />
        ) : (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {categories.map((category) => (
              <Link
                key={category.id}
                to={`/products?category_id=${category.id}`}
                className="group rounded-xl border border-slate-200 bg-white p-5 transition hover:border-blue-300 hover:shadow-md"
              >
                <div className="flex items-center justify-between gap-2">
                  <h3 className="text-base font-semibold text-slate-900 group-hover:text-blue-700">
                    {category.name}
                  </h3>
                  <ArrowRightIcon className="h-4 w-4 text-slate-400 transition group-hover:translate-x-0.5 group-hover:text-blue-700" />
                </div>
                <p className="mt-2 line-clamp-2 text-sm text-slate-600">
                  {category.description || `Explore ${category.name} appliances`}
                </p>
              </Link>
            ))}
          </div>
        )}
      </section>

      {/* Featured Products Section */}
      <section className="border-y border-slate-200 bg-white">
        <div className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
          <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
            <div>
              <h2 className="text-2xl font-bold tracking-tight text-slate-900">
                Featured Arrivals
              </h2>
              <p className="mt-1 text-sm text-slate-600">
                Latest products available in our live showroom catalogue.
              </p>
            </div>
            <Link
              to="/products"
              className="inline-flex items-center gap-1 text-sm font-semibold text-blue-700 hover:text-blue-900"
            >
              Explore full catalogue
              <ArrowRightIcon className="h-4 w-4" />
            </Link>
          </div>

          {productsLoading ? (
            <ProductGridSkeleton count={4} />
          ) : productsError ? (
            <ErrorBanner
              title="Could not load featured products"
              message={productsError}
              onRetry={retryLoad}
            />
          ) : featuredProducts.length === 0 ? (
            <EmptyState
              title="No products available yet"
              description="Once products are published in the catalogue, the newest arrivals will appear here."
              action={
                <Link
                  to="/products"
                  className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-blue-800"
                >
                  Open Catalogue
                </Link>
              }
            />
          ) : (
            <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
              {featuredProducts.map((product) => (
                <ProductCard key={product.id} product={product} />
              ))}
            </div>
          )}
        </div>
      </section>

      {/* Contact & Store Information Section */}
      <section
        id="contact"
        className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8"
      >
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs">
          <div className="grid grid-cols-1 lg:grid-cols-2">
            <div className="p-8 sm:p-10">
              <span className="text-xs font-semibold uppercase tracking-wider text-blue-700">
                Contact & Showroom
              </span>
              <h2 className="mt-2 text-2xl font-bold text-slate-900">
                Visit {STORE_INFO.name}
              </h2>
              <p className="mt-3 text-sm leading-relaxed text-slate-600">
                {STORE_INFO.serviceAreaNote}
              </p>

              <dl className="mt-6 space-y-4 text-sm">
                <div className="flex items-start gap-3">
                  <MapPinIcon className="mt-0.5 h-5 w-5 shrink-0 text-blue-700" />
                  <div>
                    <dt className="font-semibold text-slate-900">Address</dt>
                    <dd className="text-slate-600">{STORE_INFO.address}</dd>
                  </div>
                </div>
                <div className="flex items-start gap-3">
                  <PhoneIcon className="mt-0.5 h-5 w-5 shrink-0 text-blue-700" />
                  <div>
                    <dt className="font-semibold text-slate-900">Phone & Email</dt>
                    <dd className="text-slate-600">
                      {STORE_INFO.phone} • {STORE_INFO.email}
                    </dd>
                  </div>
                </div>
                <div className="flex items-start gap-3">
                  <ClockIcon className="mt-0.5 h-5 w-5 shrink-0 text-blue-700" />
                  <div>
                    <dt className="font-semibold text-slate-900">Showroom Hours</dt>
                    <dd className="text-slate-600">{STORE_INFO.hours}</dd>
                  </div>
                </div>
              </dl>
            </div>

            <div className="flex flex-col justify-between bg-slate-900 p-8 text-white sm:p-10">
              <div>
                <h3 className="text-lg font-semibold">
                  Looking for a specific model or appliance?
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-300">
                  Search our complete live inventory by brand, category, price
                  range, or exact model number in the product catalogue.
                </p>
              </div>
              <div className="mt-8">
                <Link
                  to="/products"
                  className="inline-flex items-center gap-2 rounded-lg bg-amber-500 px-5 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-amber-400"
                >
                  Browse Product Catalogue
                  <ArrowRightIcon className="h-4 w-4" />
                </Link>
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
