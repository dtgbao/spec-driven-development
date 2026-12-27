# Design Document: Renew at the Desk

## Introduction

The desk renews 20 loans each day in a separate tool and types each loan number again. This feature renews a loan from the loan list of the desk app.

---

## Overview

The loan list gets a Renew button and a dialog. The route for a renewal exists.

---

## Architecture

The change stays in the loan screen of the desk app.

### Design Approach

Feature folders: `LoanScreen` owns the state, and `useRenewLoan` calls the route. The change keeps it.

### Flows

| Flow | Trigger | Data in | Data out |
|------|---------|---------|----------|
| Renew a loan | The desk presses Confirm | Loan ID | The new due date in the list, or a message |

### Alternatives Considered

#### Shape A: a dialog that the screen owns (selected)

```tsx
<LoanScreen>{renewal.status !== "closed" && <RenewDialog renewal={renewal} />}</LoanScreen>
```

#### Shape B: a dialog in each row

```tsx
<LoanRow loan={loan}><RenewDialog loan={loan} /></LoanRow>
```

**Reason:** in Shape B, a new load of the list removes the row and its open dialog.

---

## Renew a loan

The interface calls the route that exists, and shows its answer.

### User Interface

```diff
 <LoanScreen>
   # web/src/loans/LoanScreen.tsx, owns `renewal`
   <LoanList>
     <LoanRow>  # shows one loan, has no state
+      <RenewButton>
+  <RenewDialog>
+    # web/src/loans/RenewDialog.tsx, no API call
```

The component library of the app gives `Dialog`, `Button` and `Alert`.

| When | The user sees | The user can |
|------|---------------|--------------|
| The answer waits | "Renewing…" on the button | Wait |
| The server refuses the loan | "renewal limit reached", inline message in `<Alert>` above the buttons. The dialog stays | Cancel |
| No answer | "Could not renew the loan", inline message in `<Alert>` above the buttons. The dialog stays | Try again, cancel |

### Files

```diff
 web/src/
!├── api.ts              # renew()
 └── loans/
!    ├── LoanScreen.tsx  # opens the dialog
!    ├── LoanScreen.test.tsx
!    ├── LoanRow.tsx     # the Renew button
+    ├── RenewDialog.tsx
+    └── useRenewLoan.ts
+          # the call, and the new load of the list
```

### Call Tree

```diff
+<RenewButton>
+└── on(press): renewal = open(loan.id)
+    └── <RenewDialog>  # focus -> Confirm
+        ├── on(Confirm)
+        │   ├── stop if renewal is saving
+        │   │     # a second press sends nothing
+        │   ├── renewal = saving
+        │   └── useRenewLoan().mutate(loan.id)
+        │       ├── api.renew(loanId) -> RenewAnswer
         │       │   └── POST /loans/{loan_id}/renewals
         │       │         # outside call
+        │       ├── renewed: renewal = closed
+        │       │     # then the list loads again
+        │       └── refused or no answer
+        │             # renewal = refused(message)
+        └── on(Escape | Cancel)
+            └── renewal = closed, if it is not saving
```

### Implementation

#### `<RenewDialog>` and the state `renewal`

```tsx
// "saving" and "refused" are never true together
type Renewal =
  | { status: "closed" }
  | { status: "open" | "saving"; loanId: number }
  | { status: "refused"; loanId: number; message: string }

type RenewDialogProps = {
  renewal: Renewal
  onConfirm: (loanId: number) => void
  onCancel: () => void
}
```

#### `api.renew(loanId: number): Promise<RenewAnswer>`

```ts
type RenewAnswer = { ok: true; loan: Loan } | { ok: false; message: string }

async function renew(loanId: number): Promise<RenewAnswer> {
  const r = await send("POST", `/loans/${loanId}/renewals`)
  // the message of the route
  if (r.status === 409) return { ok: false, message: r.body.error }
  if (!r.ok) return { ok: false, message: "Could not renew the loan" }
  return { ok: true, loan: r.body }
}
```

### Test Cases

All cases show loan 1, due 2026-03-15.

#### User Interface Tests

Test the dialog with a fake API client, through `LoanScreen` (small):

- **TC-1**: Renew loan 1 and confirm → the dialog closes, and the row shows 2026-03-29 (pending)
- **TC-2**: The API refuses loan 1 → the open dialog shows "renewal limit reached" (pending)
- **TC-3**: Confirm two times before the answer → the client has 1 call (pending)
- **TC-5**: The client loses the connection → the open dialog shows "Could not renew the loan" (pending)
- **TC-6**: Confirm loan 1, and the answer waits → the button shows "Renewing…" (pending)
- **TC-4**: Press Escape in the open dialog → the client has 0 calls, and the focus is on Renew of loan 1 (pending)

### Blast Radius

**Safety fact:** the list sends no renewal before the user confirms.

**Proof:** TC-4

| Code | What can break |
|------|----------------|
| `web/src/loans/LoanList.tsx:8` | Each row gets one more button |

---

## Correctness Properties

**No property:** the dialog has four exact states, and the cases cover each of them.
