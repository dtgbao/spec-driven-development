import { toCents } from "@/lib/money";
import type { CartLine } from "@/lib/types";

export const lineSubtotal = (line: CartLine) => toCents(line.unit_price) * line.quantity;
export const cartTotal = (lines: CartLine[]) => lines.reduce((sum, l) => sum + lineSubtotal(l), 0);
