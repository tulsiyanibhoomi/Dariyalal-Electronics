import { Link } from "react-router-dom";
import type { ProductListItem } from "../types/catalogue.ts";
import {
  calculateDiscountPercent,
  formatINR,
  parseNumericString,
} from "../utils/format.ts";
import { ArrowRightIcon, PackageIcon } from "./Icons.tsx";

interface ProductCardProps {
  product: ProductListItem;
}

export function ProductCard({ product }: ProductCardProps) {
  const discountPercent = calculateDiscountPercent(
    product.mrp,
    product.selling_price
  );
  const mrpNum = parseNumericString(product.mrp);
  const sellingNum = parseNumericString(product.selling_price);
  const showMrp =
    mrpNum !== null && sellingNum !== null && mrpNum > sellingNum;

  return (
    <article className="group flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-xs transition hover:border-blue-300 hover:shadow-md">
      <div>
        <Link
          to={`/products/${product.id}`}
          className="mb-4 block overflow-hidden rounded-lg bg-slate-100"
        >
          {product.image_url ? (
            <img
              src={product.image_url}
              alt={product.name}
              className="h-44 w-full object-contain p-3 transition group-hover:scale-[1.02]"
              loading="lazy"
            />
          ) : (
            <div className="flex h-44 flex-col items-center justify-center gap-2 bg-gradient-to-br from-slate-100 to-slate-200/70 px-4 text-center">
              <PackageIcon className="h-10 w-10 text-slate-400" />
              <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
                {product.brand?.name || product.category.name}
              </span>
            </div>
          )}
        </Link>

        <div className="mb-2 flex flex-wrap items-center gap-2">
          <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-medium text-blue-800">
            {product.category.name}
          </span>
          {product.brand && (
            <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              {product.brand.name}
            </span>
          )}
        </div>

        <Link to={`/products/${product.id}`} className="block">
          <h3 className="line-clamp-2 text-base font-semibold text-slate-900 transition group-hover:text-blue-700">
            {product.name}
          </h3>
        </Link>

        {product.model_number && (
          <p className="mt-1 text-xs text-slate-500">
            Model: <span className="font-medium text-slate-700">{product.model_number}</span>
          </p>
        )}
      </div>

      <div className="mt-4 border-t border-slate-100 pt-4">
        <div className="flex flex-wrap items-baseline gap-2">
          <span className="text-lg font-bold text-slate-900">
            {formatINR(product.selling_price)}
          </span>
          {showMrp && (
            <span className="text-sm text-slate-400 line-through">
              {formatINR(product.mrp)}
            </span>
          )}
          {discountPercent !== null && (
            <span className="rounded bg-amber-100 px-1.5 py-0.5 text-xs font-semibold text-amber-800">
              {discountPercent}% off
            </span>
          )}
        </div>

        <Link
          to={`/products/${product.id}`}
          className="mt-3 inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-blue-800"
        >
          View Details
          <ArrowRightIcon className="h-4 w-4" />
        </Link>
      </div>
    </article>
  );
}
