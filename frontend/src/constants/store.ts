import type { ProductSortOption } from "../types/catalogue.ts";

export const APP_NAME =
  import.meta.env.VITE_APP_NAME || "Dariyalal Electronics";

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1"
).replace(/\/+$/, "");

export const STORE_INFO = {
  name: "Dariyalal Electronics",
  tagline: "Trusted Home Appliances & Consumer Electronics in Morbi",
  city: "Morbi, Gujarat, India",
  address: "Main Showroom, Ravapar Road, Morbi - 363641, Gujarat",
  hours: "Monday – Saturday: 9:30 AM – 8:30 PM | Sunday: 10:00 AM – 2:00 PM",
  serviceAreaNote:
    "Browse our full showroom catalogue from anywhere in India. Local delivery & installation available across Morbi and nearby villages.",
  phone: "+91 2822 000 000",
  email: "support@dariyalalelectronics.in",
} as const;

export const PRODUCT_SORT_OPTIONS: ReadonlyArray<{
  value: ProductSortOption;
  label: string;
}> = [
  { value: "newest", label: "Newest Arrivals" },
  { value: "price_asc", label: "Price: Low to High" },
  { value: "price_desc", label: "Price: High to Low" },
  { value: "name_asc", label: "Name: A to Z" },
  { value: "name_desc", label: "Name: Z to A" },
];
