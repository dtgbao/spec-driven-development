export type Product = {
  id: number;
  name: string;
  description: string;
  category: string;
  price: string;
  stock: number;
};

export type CartLine = {
  product_id: number;
  name: string;
  unit_price: string;
  quantity: number;
  stock: number;
};

export type Cart = { lines: CartLine[] };

export type ShippingAddress = {
  full_name: string;
  street: string;
  city: string;
  postal_code: string;
  country: string;
};

export type OrderLine = {
  product_id: number;
  name: string;
  unit_price: string;
  quantity: number;
};

export type Order = ShippingAddress & {
  id: number;
  created_at: string;
  lines: OrderLine[];
  total: string;
};
