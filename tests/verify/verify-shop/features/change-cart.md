# Change the cart

A guest adds a product, changes its quantity and removes it.

## Sub-features

- Add a product
- Increase or decrease the quantity
- Remove a line

## How to get to it

1. Open a product from the first page and push "Add to cart".
2. Open `/cart`.

## Driving it

```bash
agent-browser open http://localhost:4310/
agent-browser find role link click --name "SQL Handbook"
agent-browser wait --text "Add to cart"
agent-browser find role button click --name "Add to cart"
agent-browser wait --text "Added to cart"
agent-browser open http://localhost:4310/cart
agent-browser wait --text "Total: \$34.50"
agent-browser find role button click --name "Increase SQL Handbook"
agent-browser wait --text "Total: \$69.00"
```

**Result:** the line shows the quantity 2, and the total is $69.00.

**Side effect:** the quantity is 2 in the row of this query:

```bash
docker exec verify-shop-db psql -U shop -d shop -c "select p.name, c.quantity from cart_lines c join products p on p.id = c.product_id"
```

## Gotchas

- "Water Jug" has no stock, so its button "Add to cart" is disabled.
- "Tea Pot" has a stock of 2, so its quantity stops at 2.
