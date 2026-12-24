import type { CartLine, Product, ShippingAddress } from "@/lib/types";

export const mug: Product = {
  id: 1, name: "Coffee Mug", description: "A mug", category: "Kitchen", price: "12.50", stock: 5,
};
export const teaPot: Product = {
  id: 2, name: "Tea Pot", description: "A pot", category: "Kitchen", price: "22.49", stock: 2,
};
export const jug: Product = {
  id: 3, name: "Water Jug", description: "A jug", category: "Kitchen", price: "9.00", stock: 0,
};
export const products: Product[] = [mug, teaPot, jug];

export const ada: ShippingAddress = {
  full_name: "Ada Lovelace", street: "1 Main St", city: "Springfield", postal_code: "12345", country: "US",
};

export function line(p: Product, quantity: number): CartLine {
  return { product_id: p.id, name: p.name, unit_price: p.price, quantity, stock: p.stock };
}
