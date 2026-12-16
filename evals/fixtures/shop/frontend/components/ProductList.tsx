import Link from "next/link";
import { formatUsd, toCents } from "@/lib/money";
import type { Product } from "@/lib/types";

export function ProductList({ products }: { products: Product[] }) {
  if (products.length === 0) return <p>No products found</p>;
  return (
    <ul className="grid gap-3">
      {products.map((p) => (
        <li key={p.id} className="rounded-md border p-3">
          <Link href={`/products/${p.id}`} className="font-medium underline">
            {p.name}
          </Link>
          <div className="text-sm text-neutral-500">{p.category}</div>
          <div>{formatUsd(toCents(p.price))}</div>
          {p.stock === 0 && <div className="text-red-600">Out of stock</div>}
        </li>
      ))}
    </ul>
  );
}
