const { test } = require("node:test");
const assert = require("node:assert");

test("an error body has a code and a message", () => {
  const body = { error: { code: "BAD_ORDER", message: "x" } };
  assert.deepStrictEqual(Object.keys(body.error), ["code", "message"]);
});
