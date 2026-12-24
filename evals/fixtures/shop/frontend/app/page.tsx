import { ProductList } from "@/components/ProductList";
import { SearchForm } from "@/components/SearchForm";
import { api } from "@/lib/api";
import type { Product } from "@/lib/types";

export default async function CatalogPage({ searchParams }: { searchParams: Promise<{ q?: string }> }) {
  const { q = "" } = await searchParams;
  const products = await api<Product[]>(`/products?q=${encodeURIComponent(q)}`);
  return (
    <main className="mx-auto grid max-w-3xl gap-4 p-6">
      <h1 className="text-2xl font-semibold">Shop</h1>
      <SearchForm q={q} />
      <ProductList products={products} />
    </main>
  );
}
