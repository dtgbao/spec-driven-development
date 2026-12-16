export type Product = { id: string; name: string; priceCents: number };

const PRODUCTS: Product[] = [
  { id: "p1", name: "Desk lamp", priceCents: 2499 },
  { id: "p2", name: "Notebook", priceCents: 399 },
];

export function findProduct(id: string): Product | undefined {
  return PRODUCTS.find((p) => p.id === id);
}
