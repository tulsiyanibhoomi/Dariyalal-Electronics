import { useCallback, useEffect, useState, type FormEvent } from "react";
import { useSearchParams } from "react-router-dom";
import { SearchIcon, SlidersIcon } from "../../components/Icons.tsx";
import { Pagination } from "../../components/Pagination.tsx";
import { ProductCard } from "../../components/ProductCard.tsx";
import {
  EmptyState,
  ErrorBanner,
  ProductGridSkeleton,
} from "../../components/StateFeedback.tsx";
import { PRODUCT_SORT_OPTIONS } from "../../constants/store.ts";
import {
  fetchBrands,
  fetchCategories,
  fetchProducts,
} from "../../services/api/catalogue.ts";
import type {
  Brand,
  Category,
  PaginationMeta,
  ProductListItem,
  ProductSortOption,
} from "../../types/catalogue.ts";

const PAGE_SIZE = 12;

function parseSortOption(raw: string | null): ProductSortOption {
  const valid = PRODUCT_SORT_OPTIONS.some((opt) => opt.value === raw);
  return valid ? (raw as ProductSortOption) : "newest";
}

function parsePositivePage(raw: string | null): number {
  const parsed = Number(raw);
  return Number.isInteger(parsed) && parsed >= 1 ? parsed : 1;
}

export function ProductsPage() {
  const [searchParams, setSearchParams] = useSearchParams();

  const searchQuery = searchParams.get("search") ?? "";
  const categoryId = searchParams.get("category_id") ?? "";
  const brandId = searchParams.get("brand_id") ?? "";
  const minPrice = searchParams.get("min_price") ?? "";
  const maxPrice = searchParams.get("max_price") ?? "";
  const sort = parseSortOption(searchParams.get("sort"));
  const page = parsePositivePage(searchParams.get("page"));

  const [localSearch, setLocalSearch] = useState(searchQuery);
  const [localMinPrice, setLocalMinPrice] = useState(minPrice);
  const [localMaxPrice, setLocalMaxPrice] = useState(maxPrice);
  const [mobileFiltersOpen, setMobileFiltersOpen] = useState(false);

  const [categories, setCategories] = useState<Category[]>([]);
  const [brands, setBrands] = useState<Brand[]>([]);
  const [products, setProducts] = useState<ProductListItem[]>([]);
  const [meta, setMeta] = useState<PaginationMeta>({
    page: 1,
    page_size: PAGE_SIZE,
    total_items: 0,
    total_pages: 0,
  });

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [priceValidationError, setPriceValidationError] = useState<string | null>(
    null
  );
  const [reloadToken, setReloadToken] = useState(0);

  useEffect(() => {
    setLocalSearch(searchQuery);
    setLocalMinPrice(minPrice);
    setLocalMaxPrice(maxPrice);
  }, [searchQuery, minPrice, maxPrice]);

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      fetchCategories(1, 100, controller.signal),
      fetchBrands(1, 100, controller.signal),
    ])
      .then(([catsRes, brandsRes]) => {
        setCategories(catsRes.data);
        setBrands(brandsRes.data);
      })
      .catch(() => {
        // Non-fatal; product listing still surfaces API connectivity errors if any.
      });

    return () => controller.abort();
  }, []);

  useEffect(() => {
    const minNum = minPrice !== "" ? Number(minPrice) : null;
    const maxNum = maxPrice !== "" ? Number(maxPrice) : null;
    if (
      (minNum !== null && (!Number.isFinite(minNum) || minNum < 0)) ||
      (maxNum !== null && (!Number.isFinite(maxNum) || maxNum < 0))
    ) {
      setPriceValidationError("Prices must be zero or positive numbers.");
      setLoading(false);
      return;
    }
    if (minNum !== null && maxNum !== null && minNum > maxNum) {
      setPriceValidationError("Minimum price cannot exceed maximum price.");
      setLoading(false);
      return;
    }

    setPriceValidationError(null);
    const controller = new AbortController();
    setLoading(true);
    setError(null);

    fetchProducts(
      {
        page,
        page_size: PAGE_SIZE,
        search: searchQuery || undefined,
        category_id: categoryId || undefined,
        brand_id: brandId || undefined,
        min_price: minPrice || undefined,
        max_price: maxPrice || undefined,
        sort,
      },
      controller.signal
    )
      .then((res) => {
        setProducts(res.data);
        setMeta(res.meta);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setError(
          err instanceof Error ? err.message : "Failed to load products."
        );
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });

    return () => controller.abort();
  }, [
    page,
    searchQuery,
    categoryId,
    brandId,
    minPrice,
    maxPrice,
    sort,
    reloadToken,
  ]);

  const updateParams = useCallback(
    (updates: Record<string, string | null>, resetPage = true) => {
      const next = new URLSearchParams(searchParams);
      Object.entries(updates).forEach(([key, value]) => {
        if (value === null || value.trim() === "") {
          next.delete(key);
        } else {
          next.set(key, value.trim());
        }
      });
      if (resetPage) {
        next.delete("page");
      }
      setSearchParams(next);
    },
    [searchParams, setSearchParams]
  );

  function handleSearchAndPriceSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    updateParams({
      search: localSearch || null,
      min_price: localMinPrice || null,
      max_price: localMaxPrice || null,
    });
  }

  function handleResetFilters() {
    setLocalSearch("");
    setLocalMinPrice("");
    setLocalMaxPrice("");
    setPriceValidationError(null);
    setSearchParams(new URLSearchParams());
  }

  const hasActiveFilters = Boolean(
    searchQuery || categoryId || brandId || minPrice || maxPrice || sort !== "newest"
  );

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      {/* Page Header */}
      <div className="flex flex-col justify-between gap-4 border-b border-slate-200 pb-6 md:flex-row md:items-end">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            Product Catalogue
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Search by product name or model number, filter by brand and category, or sort by price.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={() => setMobileFiltersOpen((prev) => !prev)}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 lg:hidden"
          >
            <SlidersIcon className="h-4 w-4" />
            {mobileFiltersOpen ? "Hide Filters" : "Show Filters"}
          </button>

          <label className="flex items-center gap-2 text-sm text-slate-700">
            <span className="font-medium">Sort:</span>
            <select
              value={sort}
              onChange={(e) => updateParams({ sort: e.target.value })}
              aria-label="Sort products"
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
            >
              {PRODUCT_SORT_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>

      <div className="mt-8 grid grid-cols-1 gap-8 lg:grid-cols-12">
        {/* Filters Sidebar */}
        <aside
          className={`lg:col-span-3 ${
            mobileFiltersOpen ? "block" : "hidden lg:block"
          }`}
        >
          <form
            onSubmit={handleSearchAndPriceSubmit}
            className="sticky top-24 space-y-6 rounded-xl border border-slate-200 bg-white p-5 shadow-xs"
          >
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-slate-900">Filters</h2>
              {hasActiveFilters && (
                <button
                  type="button"
                  onClick={handleResetFilters}
                  className="text-xs font-semibold text-blue-700 hover:text-blue-900"
                >
                  Clear all
                </button>
              )}
            </div>

            {/* Search */}
            <div>
              <label
                htmlFor="catalogue-search"
                className="block text-xs font-semibold uppercase tracking-wide text-slate-600"
              >
                Search Name / Model
              </label>
              <div className="relative mt-2">
                <input
                  id="catalogue-search"
                  type="search"
                  value={localSearch}
                  onChange={(e) => setLocalSearch(e.target.value)}
                  placeholder="e.g. Bravia or KD-55X74L"
                  className="w-full rounded-lg border border-slate-300 bg-slate-50 py-2 pr-9 pl-3 text-sm focus:border-blue-600 focus:bg-white focus:outline-none"
                />
                <SearchIcon className="pointer-events-none absolute top-2.5 right-3 h-4 w-4 text-slate-400" />
              </div>
            </div>

            {/* Category Filter */}
            <div>
              <label
                htmlFor="catalogue-category"
                className="block text-xs font-semibold uppercase tracking-wide text-slate-600"
              >
                Category
              </label>
              <select
                id="catalogue-category"
                value={categoryId}
                onChange={(e) =>
                  updateParams({ category_id: e.target.value || null })
                }
                className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
              >
                <option value="">All Categories</option>
                {categories.map((cat) => (
                  <option key={cat.id} value={cat.id}>
                    {cat.name}
                  </option>
                ))}
              </select>
            </div>

            {/* Brand Filter */}
            <div>
              <label
                htmlFor="catalogue-brand"
                className="block text-xs font-semibold uppercase tracking-wide text-slate-600"
              >
                Brand
              </label>
              <select
                id="catalogue-brand"
                value={brandId}
                onChange={(e) =>
                  updateParams({ brand_id: e.target.value || null })
                }
                className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
              >
                <option value="">All Brands</option>
                {brands.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.name}
                  </option>
                ))}
              </select>
            </div>

            {/* Price Range */}
            <div>
              <span className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
                Selling Price Range (INR)
              </span>
              <div className="mt-2 grid grid-cols-2 gap-2.5">
                <div>
                  <label htmlFor="min-price" className="sr-only">
                    Minimum price
                  </label>
                  <input
                    id="min-price"
                    type="number"
                    min="0"
                    step="1"
                    value={localMinPrice}
                    onChange={(e) => setLocalMinPrice(e.target.value)}
                    placeholder="Min ₹"
                    className="w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-sm focus:border-blue-600 focus:bg-white focus:outline-none"
                  />
                </div>
                <div>
                  <label htmlFor="max-price" className="sr-only">
                    Maximum price
                  </label>
                  <input
                    id="max-price"
                    type="number"
                    min="0"
                    step="1"
                    value={localMaxPrice}
                    onChange={(e) => setLocalMaxPrice(e.target.value)}
                    placeholder="Max ₹"
                    className="w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-sm focus:border-blue-600 focus:bg-white focus:outline-none"
                  />
                </div>
              </div>
            </div>

            {priceValidationError && (
              <p className="text-xs font-medium text-red-600">
                {priceValidationError}
              </p>
            )}

            <button
              type="submit"
              className="w-full rounded-lg bg-blue-800 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-900"
            >
              Apply Filters
            </button>
          </form>
        </aside>

        {/* Product Results Area */}
        <section className="lg:col-span-9">
          {!loading && !error && !priceValidationError && (
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2 text-sm text-slate-600">
              <span>
                Showing{" "}
                <strong className="text-slate-900">{products.length}</strong> of{" "}
                <strong className="text-slate-900">{meta.total_items}</strong>{" "}
                {meta.total_items === 1 ? "product" : "products"}
              </span>
              {searchQuery && (
                <span>
                  Search results for{" "}
                  <strong className="text-slate-900">"{searchQuery}"</strong>
                </span>
              )}
            </div>
          )}

          {loading ? (
            <ProductGridSkeleton count={6} />
          ) : error ? (
            <ErrorBanner
              title="Could not load catalogue products"
              message={error}
              onRetry={() => setReloadToken((prev) => prev + 1)}
            />
          ) : products.length === 0 ? (
            <EmptyState
              title="No matching products found"
              description={
                hasActiveFilters
                  ? "No active products matched your current search or filter criteria. Try clearing or adjusting your filters."
                  : "There are currently no active products in the showroom catalogue."
              }
              action={
                hasActiveFilters ? (
                  <button
                    type="button"
                    onClick={handleResetFilters}
                    className="rounded-lg bg-blue-800 px-4 py-2 text-sm font-semibold text-white transition hover:bg-blue-900"
                  >
                    Clear All Filters
                  </button>
                ) : undefined
              }
            />
          ) : (
            <>
              <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
                {products.map((product) => (
                  <ProductCard key={product.id} product={product} />
                ))}
              </div>
              <Pagination
                meta={meta}
                onPageChange={(nextPage) => {
                  updateParams({ page: String(nextPage) }, false);
                  window.scrollTo({ top: 0, behavior: "smooth" });
                }}
              />
            </>
          )}
        </section>
      </div>
    </div>
  );
}
