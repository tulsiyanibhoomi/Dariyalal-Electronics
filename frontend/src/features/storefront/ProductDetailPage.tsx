import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ChevronLeftIcon,
  MapPinIcon,
  PackageIcon,
  ShieldCheckIcon,
} from "../../components/Icons.tsx";
import { ErrorBanner } from "../../components/StateFeedback.tsx";
import { STORE_INFO } from "../../constants/store.ts";
import {
  fetchProductById,
  fetchProductBySlug,
} from "../../services/api/catalogue.ts";
import { ApiError } from "../../services/api/client.ts";
import type { ProductDetail } from "../../types/catalogue.ts";
import {
  calculateDiscountPercent,
  formatINR,
  formatSpecKey,
  formatSpecValue,
  parseNumericString,
} from "../../utils/format.ts";

export function ProductDetailPage() {
  const { productId, slug } = useParams<{
    productId?: string;
    slug?: string;
  }>();

  const [product, setProduct] = useState<ProductDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notFound, setNotFound] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    setNotFound(false);

    const request = slug
      ? fetchProductBySlug(slug, controller.signal)
      : productId
        ? fetchProductById(productId, controller.signal)
        : Promise.reject(new ApiError("Product identifier is missing.", 404));

    request
      .then((res) => {
        setProduct(res);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        if (err instanceof ApiError && (err.status === 404 || err.status === 422)) {
          setNotFound(true);
          setError(
            "This product is unavailable or could not be found in our catalogue."
          );
          return;
        }
        setError(
          err instanceof Error ? err.message : "Failed to load product details."
        );
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });

    return () => controller.abort();
  }, [productId, slug]);

  if (loading) {
    return (
      <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="animate-pulse space-y-6">
          <div className="h-4 w-56 rounded bg-slate-200" />
          <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
            <div className="h-80 rounded-2xl bg-slate-200" />
            <div className="space-y-4">
              <div className="h-5 w-32 rounded bg-slate-200" />
              <div className="h-8 w-4/5 rounded bg-slate-200" />
              <div className="h-7 w-40 rounded bg-slate-200" />
              <div className="h-24 w-full rounded bg-slate-200" />
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (notFound || error || !product) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-14 sm:px-6 lg:px-8">
        <ErrorBanner
          title={notFound ? "Product Not Found" : "Unable to Load Product"}
          message={error || "The requested product is currently unavailable."}
        />
        <div className="mt-6">
          <Link
            to="/products"
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-800"
          >
            <ChevronLeftIcon className="h-4 w-4" />
            Back to Product Catalogue
          </Link>
        </div>
      </div>
    );
  }

  const discountPercent = calculateDiscountPercent(
    product.mrp,
    product.selling_price
  );
  const mrpNum = parseNumericString(product.mrp);
  const sellingNum = parseNumericString(product.selling_price);
  const showMrp =
    mrpNum !== null && sellingNum !== null && mrpNum > sellingNum;
  const specEntries = Object.entries(product.specifications || {});

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
      {/* Breadcrumb */}
      <nav aria-label="Breadcrumb" className="mb-6 flex flex-wrap items-center gap-2 text-xs text-slate-500 sm:text-sm">
        <Link to="/" className="hover:text-blue-700">
          Home
        </Link>
        <span>/</span>
        <Link to="/products" className="hover:text-blue-700">
          Products
        </Link>
        <span>/</span>
        <Link
          to={`/products?category_id=${product.category.id}`}
          className="hover:text-blue-700"
        >
          {product.category.name}
        </Link>
        <span>/</span>
        <span className="font-medium text-slate-900">{product.name}</span>
      </nav>

      {/* Top Product Overview */}
      <div className="grid grid-cols-1 gap-8 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8 lg:grid-cols-12">
        {/* Image / Showroom Frame */}
        <div className="lg:col-span-5">
          {product.image_url ? (
            <div className="overflow-hidden rounded-xl border border-slate-200 bg-slate-50 p-4">
              <img
                src={product.image_url}
                alt={product.name}
                className="h-80 w-full object-contain"
              />
            </div>
          ) : (
            <div className="flex h-80 flex-col items-center justify-center rounded-xl border border-slate-200 bg-gradient-to-br from-slate-100 to-slate-200/60 p-6 text-center">
              <PackageIcon className="h-14 w-14 text-slate-400" />
              <p className="mt-3 text-sm font-semibold text-slate-700">
                {product.brand?.name || product.category.name}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Product image not yet uploaded
              </p>
            </div>
          )}
        </div>

        {/* Core Product Details */}
        <div className="flex flex-col justify-between lg:col-span-7">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <Link
                to={`/products?category_id=${product.category.id}`}
                className="rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-800 hover:bg-blue-100"
              >
                {product.category.name}
              </Link>
              {product.brand && (
                <Link
                  to={`/products?brand_id=${product.brand.id}`}
                  className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-200"
                >
                  {product.brand.name}
                </Link>
              )}
            </div>

            <h1 className="mt-4 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
              {product.name}
            </h1>

            <div className="mt-2 flex flex-wrap gap-x-5 gap-y-1 text-xs text-slate-500 sm:text-sm">
              <span>
                SKU: <strong className="text-slate-800">{product.sku}</strong>
              </span>
              {product.model_number && (
                <span>
                  Model:{" "}
                  <strong className="text-slate-800">
                    {product.model_number}
                  </strong>
                </span>
              )}
            </div>

            {/* Pricing Block */}
            <div className="mt-6 rounded-xl border border-slate-200 bg-slate-50 p-4">
              <div className="flex flex-wrap items-baseline gap-3">
                <span className="text-3xl font-bold text-slate-900">
                  {formatINR(product.selling_price)}
                </span>
                {showMrp && (
                  <span className="text-base text-slate-400 line-through">
                    MRP {formatINR(product.mrp)}
                  </span>
                )}
                {discountPercent !== null && (
                  <span className="rounded-md bg-amber-100 px-2.5 py-0.5 text-xs font-bold text-amber-800">
                    Save {discountPercent}%
                  </span>
                )}
              </div>
              <p className="mt-1 text-xs text-slate-500">
                Inclusive of applicable showroom GST pricing.
              </p>
            </div>

            {/* Description */}
            <div className="mt-6">
              <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-700">
                Overview
              </h2>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">
                {product.description ||
                  "Detailed description is available at our Morbi showroom."}
              </p>
            </div>
          </div>

          {/* Warranty & Showroom Note */}
          <div className="mt-6 grid grid-cols-1 gap-3 border-t border-slate-100 pt-5 sm:grid-cols-2">
            <div className="flex items-start gap-2.5 rounded-lg bg-emerald-50/70 p-3 text-xs text-emerald-950">
              <ShieldCheckIcon className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" />
              <div>
                <span className="block font-semibold">Warranty</span>
                <span className="text-emerald-800">
                  {product.warranty_information ||
                    "Standard manufacturer warranty applies"}
                </span>
              </div>
            </div>

            <div className="flex items-start gap-2.5 rounded-lg bg-blue-50/70 p-3 text-xs text-blue-950">
              <MapPinIcon className="mt-0.5 h-4 w-4 shrink-0 text-blue-700" />
              <div>
                <span className="block font-semibold">Showroom Availability</span>
                <span className="text-blue-800">
                  {STORE_INFO.city} • Local delivery in Morbi & nearby villages
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Technical Specifications */}
      <section className="mt-8 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8">
        <h2 className="text-lg font-bold text-slate-900">
          Technical Specifications
        </h2>
        {specEntries.length === 0 ? (
          <p className="mt-3 text-sm text-slate-500">
            No structured specifications recorded for this product yet.
          </p>
        ) : (
          <div className="mt-4 overflow-hidden rounded-xl border border-slate-200">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <tbody className="divide-y divide-slate-200">
                {specEntries.map(([key, val]) => (
                  <tr key={key} className="even:bg-slate-50">
                    <th
                      scope="row"
                      className="w-1/3 px-4 py-3 text-left font-semibold text-slate-700"
                    >
                      {formatSpecKey(key)}
                    </th>
                    <td className="px-4 py-3 text-slate-600">
                      {formatSpecValue(val)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <div className="mt-8">
        <Link
          to="/products"
          className="inline-flex items-center gap-1.5 text-sm font-semibold text-blue-700 hover:text-blue-900"
        >
          <ChevronLeftIcon className="h-4 w-4" />
          Back to all products
        </Link>
      </div>
    </div>
  );
}
