import { BrowserRouter, Link, Route, Routes } from "react-router-dom";
import { HomePage } from "./features/storefront/HomePage.tsx";
import { ProductDetailPage } from "./features/storefront/ProductDetailPage.tsx";
import { ProductsPage } from "./features/storefront/ProductsPage.tsx";
import { StorefrontLayout } from "./layouts/StorefrontLayout.tsx";

function NotFoundPage() {
  return (
    <div className="mx-auto max-w-xl px-4 py-20 text-center">
      <h1 className="text-3xl font-bold text-slate-900">Page Not Found</h1>
      <p className="mt-2 text-sm text-slate-600">
        The page you requested does not exist on Dariyalal Electronics.
      </p>
      <div className="mt-6 flex justify-center gap-3">
        <Link
          to="/"
          className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-800"
        >
          Go Home
        </Link>
        <Link
          to="/products"
          className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
        >
          Browse Products
        </Link>
      </div>
    </div>
  );
}

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<StorefrontLayout />}>
          <Route path="/" element={<HomePage />} />
          <Route path="/products" element={<ProductsPage />} />
          <Route path="/products/slug/:slug" element={<ProductDetailPage />} />
          <Route path="/products/:productId" element={<ProductDetailPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
