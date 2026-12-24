import { notFound } from "next/navigation";
import { findProduct } from "@/lib/products";
import { formatCents } from "@/lib/money";

export default async function ProductPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const product = findProduct(id);
  if (!product) notFound();
  return (
    <main>
      <h1>{product.name}</h1>
      <p>{formatCents(product.priceCents)}</p>
    </main>
  );
}
