export interface PaginationMeta {
  page: number;
  page_size: number;
  total_items: number;
  total_pages: number;
}

export interface PaginatedResponse<T> {
  data: T[];
  meta: PaginationMeta;
}

export interface CategorySummary {
  id: string;
  name: string;
  slug: string;
}

export interface Category {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  parent_id: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface BrandSummary {
  id: string;
  name: string;
  slug: string;
  logo_url: string | null;
}

export interface Brand {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  logo_url: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export type ProductSortOption =
  | "newest"
  | "name_asc"
  | "name_desc"
  | "price_asc"
  | "price_desc";

export interface ProductListItem {
  id: string;
  name: string;
  slug: string;
  sku: string;
  model_number: string | null;
  category_id: string;
  brand_id: string | null;
  mrp: string;
  selling_price: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  category: CategorySummary;
  brand: BrandSummary | null;
  image_url?: string | null;
}

export interface ProductDetail extends ProductListItem {
  description: string | null;
  specifications: Record<string, unknown>;
  warranty_information: string | null;
}

export interface ProductQueryParams {
  page?: number;
  page_size?: number;
  search?: string;
  category_id?: string;
  brand_id?: string;
  min_price?: string;
  max_price?: string;
  sort?: ProductSortOption;
}
