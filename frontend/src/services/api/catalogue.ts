import type {
  Brand,
  Category,
  PaginatedResponse,
  ProductDetail,
  ProductListItem,
  ProductQueryParams,
} from "../../types/catalogue.ts";
import { apiGet } from "./client.ts";

export async function fetchCategories(
  page = 1,
  pageSize = 20,
  signal?: AbortSignal
): Promise<PaginatedResponse<Category>> {
  return apiGet<PaginatedResponse<Category>>(
    "/categories",
    { page, page_size: pageSize },
    signal
  );
}

export async function fetchBrands(
  page = 1,
  pageSize = 50,
  signal?: AbortSignal
): Promise<PaginatedResponse<Brand>> {
  return apiGet<PaginatedResponse<Brand>>(
    "/brands",
    { page, page_size: pageSize },
    signal
  );
}

export async function fetchProducts(
  params: ProductQueryParams = {},
  signal?: AbortSignal
): Promise<PaginatedResponse<ProductListItem>> {
  return apiGet<PaginatedResponse<ProductListItem>>(
    "/products",
    {
      page: params.page,
      page_size: params.page_size,
      search: params.search,
      category_id: params.category_id,
      brand_id: params.brand_id,
      min_price: params.min_price,
      max_price: params.max_price,
      sort: params.sort,
    },
    signal
  );
}

export async function fetchProductById(
  productId: string,
  signal?: AbortSignal
): Promise<ProductDetail> {
  return apiGet<ProductDetail>(
    `/products/${encodeURIComponent(productId)}`,
    undefined,
    signal
  );
}

export async function fetchProductBySlug(
  slug: string,
  signal?: AbortSignal
): Promise<ProductDetail> {
  return apiGet<ProductDetail>(
    `/products/slug/${encodeURIComponent(slug)}`,
    undefined,
    signal
  );
}
