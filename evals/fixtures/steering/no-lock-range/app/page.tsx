import { formatCents } from "@/lib/money";

export default function Home() {
  return <p>From {formatCents(399)}</p>;
}
