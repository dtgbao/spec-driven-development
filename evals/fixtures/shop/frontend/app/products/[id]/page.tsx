import { notFound } from "next/navigation";
import { AddToCartButton } from "@/components/AddToCartButton";
import { ProductDetail } from "@/components/ProductDetail";
import { getProduct } from "@/lib/api";

export default async function ProductPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const product = await getProduct(id);
  if (product === null) notFound();
  return (
    <main className="mx-auto max-w-3xl p-6">
      <ProductDetail product={product} />
      <AddToCartButton productId={product.id} stock={product.stock} />
    </main>
  );
}
