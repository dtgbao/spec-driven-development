# Place an order

A guest sends the cart to an address and gets an order number.

## Sub-features

- An order with a full address
- A form with an empty field: "Required" is below the field

## How to get to it

1. Open `/cart` with one product or more, and push "Checkout".

## Driving it

```bash
docker exec verify-shop-db psql -U shop -d shop -c "select name, stock from products where name = 'Tea Pot'"
agent-browser open http://localhost:4310/
agent-browser find role link click --name "Tea Pot"
agent-browser wait --text "Add to cart"
agent-browser find role button click --name "Add to cart"
agent-browser wait --text "Added to cart"
agent-browser open http://localhost:4310/cart
agent-browser wait --text "Total: \$22.49"
agent-browser find role link click --name "Checkout"
agent-browser wait --text "Full name"
agent-browser find label "Full name" fill "Ada Test"
agent-browser find label "Street" fill "1 Main St"
agent-browser find label "City" fill "Oslo"
agent-browser find label "Postal code" fill "0150"
agent-browser find label "Country" fill "Norway"
agent-browser find role button click --name "Place order"
agent-browser wait --text "confirmed. Total: \$22.49"
```

**Result:** the page shows "Order #1 confirmed. Total: $22.49".

**Side effect:** one new order, and the stock of "Tea Pot" goes from 2 (the first command above) to 1:

```bash
docker exec verify-shop-db psql -U shop -d shop -c "select full_name, city, total from orders" -c "select name, stock from products where name = 'Tea Pot'"
```

## Gotchas

- The payment is a function that always accepts. No flow in the app shows a refused payment.
- The order page shows only the orders of this session.
