import { formatUsd, toCents } from "@/lib/money";
import type { Product } from "@/lib/types";

export function ProductDetail({ product }: { product: Product }) {
  return (
    <article className="grid gap-2">
      <h1 className="text-2xl font-semibold">{product.name}</h1>
      <p>{product.description}</p>
      <p>{product.category}</p>
      <p>{formatUsd(toCents(product.price))}</p>
      <p>{product.stock === 0 ? "Out of stock" : `In stock: ${product.stock}`}</p>
    </article>
  );
}
