# How to write the feature map

Headings are exact, because the lint reads them. Write from the view of the user, not of the code.

`features/README.md` is the index. It has one row for each file of the folder:

```markdown
# Features of <App>

| Feature | File | Proven |
|---|---|---|
| <Place an order> | [place-order.md](place-order.md) | <2026-05-04, or "not yet"> |
```

`features/<feature>.md`, with a name in lowercase words and hyphens:

````markdown
# <Place an order>

<One sentence: what the user gets.>

## Sub-features

- <Each variant that a user can do, such as an order with a coupon>

## How to get to it

1. <Each way from the first screen, in the words of the screen>

## Driving it

```bash
<the commands of the tool for this flow, with exact data>
```

**Result:** <what the user sees at the end>

**Side effect:** <the row, file or message, and how to check it. If a value changes, the commands above read it before the action>, or none.

## Gotchas

- <What surprised you: a delay, a dialog, data that the seed does not have>, or none.
````
