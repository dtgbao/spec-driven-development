import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

export function SearchForm({ q = "" }: { q?: string }) {
  return (
    <form action="/" method="get" className="flex gap-2">
      <Input name="q" defaultValue={q} placeholder="Search products" aria-label="Search" />
      <Button type="submit">Search</Button>
    </form>
  );
}
