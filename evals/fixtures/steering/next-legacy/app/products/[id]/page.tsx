import { notFound } from "next/navigation";
import { findProduct } from "@/lib/products";
import { formatCents } from "@/lib/money";

export default function ProductPage({ params }: { params: { id: string } }) {
  const product = findProduct(params.id);
  if (!product) notFound();
  return (
    <main>
      <h1>{product.name}</h1>
      <p>{formatCents(product.priceCents)}</p>
    </main>
  );
}
