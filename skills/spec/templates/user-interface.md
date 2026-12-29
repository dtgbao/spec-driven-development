# How to write a flow with a screen

This is for each app with a screen: web, mobile, desktop, or a terminal app that fills the screen. A plain command does not need this file. The flow has its interface in four of its parts:

| Part of the flow | Shows |
|---|---|
| User Interface | The screen, the components, and what the user sees in each wait and failure |
| Call Tree | The run from the event on the screen to the saved data, and back to the screen |
| Implementation | The typed inputs and events of each new or changed component, and the type of its state |
| Test Cases | `#### User Interface Tests` |

Before you write it, find what the app has: its component library, its theme, its navigation, its way to load remote data, and one screen that is near the change. Use them. For a new app, use the libraries of the selected approach.

````markdown
## Renew a loan

The desk renews a loan in the loan list, and the list shows the new due date.

### User Interface

```text
┌──────────────────────────────────┐
│ Loans                            │
├──────────────────────────────────┤
│ Dune      due 15 Mar    [Renew]  │
│ Emma      due 18 Mar    [Renew]  │
└──────────────────────────────────┘
```

```diff
 <LoanScreen>       # LoanScreen.tsx, owns `renewal`
   <LoanList>       # `useLoans` owns the loans
     <LoanRow>
+      <RenewButton>
+  <RenewDialog>    # RenewDialog.tsx, has no state
```

shadcn/ui gives `Dialog`, `Button` and `Alert`.

| When | The user sees | The user can |
|------|---------------|--------------|
| The answer waits | "Renewing…" on the button | Wait |
| The server refuses the loan | "renewal limit reached", inline message in `<Alert>`. The dialog stays | Cancel |
| No answer | "Could not renew the loan", inline message in `<Alert>`. The dialog stays | Try again, cancel |

### Files

```diff
 src/x/
!├── loans.py                     # Library.renew, Loan.renewals
+├── renewals.py                  # the route
 └── storage/
+    └── 004_renewals.sql         # the new column
 tests/
+└── test_renew.py
 web/src/
 └── features/
     └── loans/
!        ├── api.ts               # renew()
         ├── components/
!        │   ├── LoanRow.tsx      # the Renew button
!        │   ├── LoanScreen.tsx   # owns `renewal`
!        │   ├── LoanScreen.test.tsx
+        │   └── RenewDialog.tsx
         └── hooks/
+            └── useRenewLoan.ts  # the call, and the new load of the list
```

### Call Tree

**Desk app:** from the press to the request, and back.

```diff
+<RenewButton>
+└── on(press): renewal = open(loan.id)
+    └── <RenewDialog>
+        ├── on(Confirm)
+        │   ├── stop if renewal is saving
+        │   ├── renewal = saving
+        │   └── useRenewLoan().mutate(loan.id)
+        │       ├── api.renew(loan.id) → Server
+        │       ├── renewed: renewal = closed, load the list again
+        │       └── refused or no answer: renewal = refused(message)
+        └── on(Cancel | Escape | back gesture)
+            └── renewal = closed, if it is not saving
```

**Server:** from the request to the saved loan.

<The block of the call tree in `design.md`.>

### Implementation

#### `<RenewDialog>` and the state `renewal`

```tsx
// "saving" and "refused" are never true together
type Renewal =
  | { status: "closed" }
  | { status: "open" | "saving"; loanId: number }
  | { status: "refused"; loanId: number; message: string }

// the focus starts on Confirm
type RenewDialogProps = {
  loan: Loan
  renewal: Renewal
  onConfirm: (loanId: number) => void
  onCancel: () => void
}
```

#### `useRenewLoan()`

```tsx
async function confirm(loanId: number) {
  // a second press sends nothing (1.1)
  if (renewal.status === "saving") return
  setRenewal({ status: "saving", loanId })
  const answer = await api.renew(loanId)
  // the dialog stays open with the message (2.1, 2.2)
  if (!answer.ok) return setRenewal({ status: "refused", loanId, message: answer.message })
  setRenewal({ status: "closed" })
  // the row shows the new due date (1.1)
  await reloadLoans()
}
```

<Then the API client and the server, in the order of the call tree.>

### Test Cases

#### User Interface Tests

Test the screen as a user does, with a fake API client, through `LoanScreen` (small):

- **TC-6**: Renew loan 1 and confirm → the dialog closes, and the row shows 2026-03-29 (1.1)
- **TC-7**: The API refuses loan 1 → the open dialog shows "renewal limit reached" (2.1)
- **TC-8**: Confirm two times before the answer → the client has 1 call (1.1)
- **TC-9**: Press Escape in the dialog → the client has 0 calls, and the focus is on Renew of loan 1 (1.1)
- **TC-10**: Confirm loan 1, and the answer waits → the button shows "Renewing…" (1.1)
- **TC-11**: The client loses the connection → the open dialog shows "Could not renew the loan" (2.2)
````

## User Interface

It has these views, in this order:

| View | Necessary | Shows |
|---|---|---|
| Diagram | The flow goes through more than one screen | A Mermaid flowchart: each screen, the action that leaves it, and each way back |
| Layout | A new screen, or a new arrangement of one | A wireframe with real labels. Add one for a narrow window if its arrangement is different |
| Component tree | Yes | Which component contains which, the file of each new one, and who owns each state |
| Table | Yes | One row for each wait, empty view and failure of this flow: what the user sees and can do |

- If a component exists, show only the change, as a `diff`. If each component is new, the tree is a `text` block with no signs.
- The component library is the design system. Name it in one line below the tree, with the components that you take from it. Build a component only if the library does not have it.
- A screen that two flows change is in each flow, with only the components of that flow.
- The table leaves out a state that the app has already and that stays the same.
- Write each text that the user sees in double quotes, as it is on the screen. Each one has a test case with the same text.

## How a failure is shown

A row for a failure has its text, its form, its component in backticks, and what stays. Take the first form that fits:

| Form | Use it when |
|---|---|
| Inline message | The error belongs to one field, row or open dialog. It is next to that place, and it stays until the user corrects it |
| Error view | The view has nothing to show, for example its data did not load or the user has no permission. It replaces the content |
| Banner | The error is about the whole view, and the content stays usable, for example no connection |
| Dialog | The user must decide before the work can continue, for example a conflict with the change of another person |
| Toast | The result of an action comes after its place is gone from the screen. It goes away, so it holds nothing that the user must do |
| System notification | The app is in the background |
| Status line | An app in the terminal |

- If the app already shows the same kind of error, use its form and its component.
- A screen reader says the message when it appears. An inline message is connected to its field.
- The table has each failure that the call tree can get: refused, no connection, a slow answer, no permission, and an input that is not valid.

## Call tree

- The first line is the component that the user operates. Then `on(<event>)`. Then the hook, the request and each answer.
- Write one block for the app and one block for the server, with a bold label above each one. The call that leaves the app ends with `→ Server`.
- If the server does not change, the app block stops at the route. There is no server block.
- Show the success, the failure, a second press, and what occurs if the user leaves before the answer.
- Name each input that the platform has: pointer, touch, keyboard, back gesture, screen reader. An action that has only one of them is not complete.
- All events of one flow are in its one tree. Another thing that the user wants to do is another flow.

## Rules

- Write the code in the language of the app: JSX, Vue, SwiftUI, Compose, Flutter, XAML. The component tree is always an indented tree.
- A state has one owner. The comment of its component names it: "owns `renewal`". A state with more than two values has its type in Implementation.
- A rendered component with a fake client is a small seam. A browser, a simulator or a device is a large seam, and its cases go in End-to-End Tests.
- Find a control in a test by its role or its label, as a user does. Test what the user sees, not the internal state of the component.
- Test the keyboard, the focus and the name for a screen reader, where the change adds a control or a dialog.
- A bugfix has none of these parts. `design-bugfix.md` has its form.

## Theme

Write `### Theme` in Architecture only if the product needs values that differ from its component library. It has only these values, in the format of the library:

```css
/* shadcn/ui. Only the values that differ */
:root { --primary: <value>; --radius: <value>; }
```

First write the row Look in Key Decisions, with the reason from the product and its users. Then select each value from it. The template has no values, because two products do not have the same look.

```markdown
| Decision | Choice | Rationale |
|----------|--------|-----------|
| Look | <What differs from the library, in a few words> | <Who uses the app, where, for how long, and what they must see first> |
```

Do not write a table of colors and sizes of your own, unless the user asked for a look from scratch.
