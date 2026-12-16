const express = require("express");

const router = express.Router();
const ORDERS = new Map();

router.post("/", (req, res) => {
  const { item, count } = req.body ?? {};
  if (!item || !Number.isInteger(count) || count < 1) {
    return res.status(400).json({ error: { code: "BAD_ORDER", message: "An order needs an item and a count of 1 or more." } });
  }
  const id = String(ORDERS.size + 1);
  ORDERS.set(id, { id, item, count });
  return res.status(201).json(ORDERS.get(id));
});

router.get("/:id", (req, res) => {
  const order = ORDERS.get(req.params.id);
  if (!order) {
    return res.status(404).json({ error: { code: "NO_ORDER", message: "No order has this id." } });
  }
  return res.json(order);
});

module.exports = router;
