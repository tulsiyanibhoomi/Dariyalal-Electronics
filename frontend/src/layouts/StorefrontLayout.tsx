import { useEffect, useState, type FormEvent } from "react";
import {
  Link,
  NavLink,
  Outlet,
  useLocation,
  useNavigate,
  useSearchParams,
} from "react-router-dom";
import {
  ClockIcon,
  CloseIcon,
  MapPinIcon,
  MenuIcon,
  PhoneIcon,
  SearchIcon,
} from "../components/Icons.tsx";
import { APP_NAME, STORE_INFO } from "../constants/store.ts";

export function StorefrontLayout() {
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams] = useSearchParams();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [searchInput, setSearchInput] = useState(
    () => searchParams.get("search") ?? ""
  );

  useEffect(() => {
    setSearchInput(searchParams.get("search") ?? "");
  }, [searchParams]);

  useEffect(() => {
    setMobileMenuOpen(false);
  }, [location.pathname, location.hash]);

  function handleSearchSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextParams = new URLSearchParams();
    const trimmed = searchInput.trim();
    if (trimmed) {
      nextParams.set("search", trimmed);
    }
    const query = nextParams.toString();
    navigate(query ? `/products?${query}` : "/products");
    setMobileMenuOpen(false);
  }

  function handleContactClick() {
    setMobileMenuOpen(false);
    if (location.pathname === "/") {
      const el = document.getElementById("contact");
      if (el) {
        el.scrollIntoView({ behavior: "smooth" });
        return;
      }
    }
    navigate("/#contact");
  }

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    `text-sm font-medium transition ${
      isActive ? "text-blue-700" : "text-slate-700 hover:text-blue-700"
    }`;

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-slate-900">
      {/* Top Showroom Bar */}
      <div className="bg-slate-900 text-xs text-slate-200">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2 px-4 py-2 sm:px-6 lg:px-8">
          <div className="flex items-center gap-2">
            <MapPinIcon className="h-3.5 w-3.5 text-amber-400" />
            <span>{STORE_INFO.city} — Authorised Electronics & Appliances Showroom</span>
          </div>
          <span className="hidden text-slate-300 md:inline">
            Browse All-India • Local Delivery in Morbi & Nearby Villages
          </span>
        </div>
      </div>

      {/* Main Sticky Header */}
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur-xs">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3.5 sm:px-6 lg:px-8">
          <Link to="/" className="flex shrink-0 items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-800 text-sm font-bold tracking-tight text-white">
              DE
            </span>
            <div>
              <span className="block text-base font-bold leading-tight text-slate-900 sm:text-lg">
                {APP_NAME}
              </span>
              <span className="hidden text-[11px] font-medium text-slate-500 sm:block">
                Morbi, Gujarat
              </span>
            </div>
          </Link>

          {/* Desktop Search Bar */}
          <form
            onSubmit={handleSearchSubmit}
            className="hidden max-w-md flex-1 md:flex"
            role="search"
          >
            <div className="relative flex w-full">
              <input
                type="search"
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                placeholder="Search TVs, ACs, model numbers..."
                aria-label="Search products by name or model number"
                className="w-full rounded-l-lg border border-r-0 border-slate-300 bg-slate-50 px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-600 focus:bg-white focus:outline-none"
              />
              <button
                type="submit"
                aria-label="Search products"
                className="inline-flex items-center gap-1.5 rounded-r-lg bg-blue-800 px-4 py-2 text-sm font-medium text-white transition hover:bg-blue-900"
              >
                <SearchIcon className="h-4 w-4" />
                <span className="hidden lg:inline">Search</span>
              </button>
            </div>
          </form>

          {/* Desktop Navigation */}
          <nav
            aria-label="Main navigation"
            className="hidden items-center gap-7 md:flex"
          >
            <NavLink to="/" end className={navLinkClass}>
              Home
            </NavLink>
            <NavLink to="/products" className={navLinkClass}>
              Products
            </NavLink>
            <button
              type="button"
              onClick={handleContactClick}
              className="text-sm font-medium text-slate-700 transition hover:text-blue-700"
            >
              Contact
            </button>
          </nav>

          {/* Mobile Menu Toggle */}
          <button
            type="button"
            onClick={() => setMobileMenuOpen((prev) => !prev)}
            aria-label={mobileMenuOpen ? "Close navigation menu" : "Open navigation menu"}
            aria-expanded={mobileMenuOpen}
            className="inline-flex items-center justify-center rounded-lg border border-slate-300 p-2 text-slate-700 hover:bg-slate-100 md:hidden"
          >
            {mobileMenuOpen ? (
              <CloseIcon className="h-5 w-5" />
            ) : (
              <MenuIcon className="h-5 w-5" />
            )}
          </button>
        </div>

        {/* Mobile Drawer */}
        {mobileMenuOpen && (
          <div className="border-t border-slate-200 bg-white px-4 py-4 md:hidden">
            <form onSubmit={handleSearchSubmit} className="mb-4 flex" role="search">
              <input
                type="search"
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                placeholder="Search products or models..."
                aria-label="Search products"
                className="w-full rounded-l-lg border border-r-0 border-slate-300 bg-slate-50 px-3 py-2 text-sm focus:border-blue-600 focus:bg-white focus:outline-none"
              />
              <button
                type="submit"
                aria-label="Submit search"
                className="rounded-r-lg bg-blue-800 px-3.5 py-2 text-white"
              >
                <SearchIcon className="h-4 w-4" />
              </button>
            </form>
            <nav aria-label="Mobile navigation" className="flex flex-col gap-3">
              <NavLink to="/" end className={navLinkClass}>
                Home
              </NavLink>
              <NavLink to="/products" className={navLinkClass}>
                Products
              </NavLink>
              <button
                type="button"
                onClick={handleContactClick}
                className="text-left text-sm font-medium text-slate-700 hover:text-blue-700"
              >
                Contact
              </button>
            </nav>
          </div>
        )}
      </header>

      {/* Main Content */}
      <main className="flex-1">
        <Outlet />
      </main>

      {/* Store Footer */}
      <footer className="border-t border-slate-200 bg-slate-900 text-slate-300">
        <div className="mx-auto grid max-w-7xl grid-cols-1 gap-8 px-4 py-12 sm:px-6 md:grid-cols-3 lg:px-8">
          <div>
            <div className="flex items-center gap-2.5">
              <span className="flex h-8 w-8 items-center justify-center rounded-md bg-blue-700 text-xs font-bold text-white">
                DE
              </span>
              <span className="text-base font-bold text-white">
                {STORE_INFO.name}
              </span>
            </div>
            <p className="mt-3 text-sm leading-relaxed text-slate-400">
              {STORE_INFO.serviceAreaNote}
            </p>
          </div>

          <div>
            <h3 className="text-sm font-semibold uppercase tracking-wider text-white">
              Showroom Navigation
            </h3>
            <ul className="mt-3 space-y-2 text-sm">
              <li>
                <Link to="/" className="hover:text-white">
                  Home
                </Link>
              </li>
              <li>
                <Link to="/products" className="hover:text-white">
                  Product Catalogue
                </Link>
              </li>
              <li>
                <button
                  type="button"
                  onClick={handleContactClick}
                  className="hover:text-white"
                >
                  Showroom & Contact
                </button>
              </li>
            </ul>
          </div>

          <div>
            <h3 className="text-sm font-semibold uppercase tracking-wider text-white">
              Visit Our Showroom
            </h3>
            <ul className="mt-3 space-y-2.5 text-sm text-slate-400">
              <li className="flex items-start gap-2">
                <MapPinIcon className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
                <span>{STORE_INFO.address}</span>
              </li>
              <li className="flex items-start gap-2">
                <PhoneIcon className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
                <span>{STORE_INFO.phone}</span>
              </li>
              <li className="flex items-start gap-2">
                <ClockIcon className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
                <span>{STORE_INFO.hours}</span>
              </li>
            </ul>
          </div>
        </div>

        <div className="border-t border-slate-800 px-4 py-4 text-center text-xs text-slate-500">
          © {new Date().getFullYear()} {STORE_INFO.name} — {STORE_INFO.city}. All rights reserved.
        </div>
      </footer>
    </div>
  );
}
