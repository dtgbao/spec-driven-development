# Design Document: Renew at the Desk

## Introduction

The desk renews 20 loans each day in a separate tool and types each loan number again. This feature renews a loan from the loan list of the desk app.

---

## Overview

The loan list gets a Renew button and a dialog. The route for a renewal exists.

---

## Architecture

The change stays in the loan screen of the desk app.

### File Changes

```diff
 web/src/
!├── api.ts                      # renew()
 └── loans/
!    ├── LoanScreen.tsx          # opens the dialog
!    ├── LoanScreen.test.tsx
!    ├── LoanRow.tsx             # the Renew button
+    ├── RenewDialog.tsx
+    └── useRenewLoan.ts         # the call, and the new load of the list
```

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

## Components and Interfaces

### `api.renew(loanId: number): Promise<RenewAnswer>`

```ts
type RenewAnswer = { ok: true; loan: Loan } | { ok: false; message: string }

async function renew(loanId: number): Promise<RenewAnswer> {
  const r = await send("POST", `/loans/${loanId}/renewals`)
  if (r.status === 409) return { ok: false, message: r.body.error }   // the message of the route
  if (!r.ok) return { ok: false, message: "Could not renew the loan" }
  return { ok: true, loan: r.body }
}
```

---

## User Interface

The desk renews a loan and stays on the loan list.

### User Flow

```mermaid
flowchart LR
    List[Loan List] -->|Renew| Dialog[Renew Dialog]
    Dialog -->|Cancel| List
    Dialog -->|Confirm| Answer{Answer of the API}
    Answer -->|renewed| List
    Answer -->|refused or lost| Dialog
```

### Component Tree

```diff
 <LoanScreen>            # web/src/loans/LoanScreen.tsx, owns `renewal`
   useLoans()            # owns the loans of the API
   <LoanList>
     <LoanRow>           # shows one loan, has no state
+      <RenewButton>
+  <RenewDialog>         # web/src/loans/RenewDialog.tsx, does not call the API
```

The component library of the app gives `Dialog`, `Button` and `Alert`.

### Component Interfaces

```tsx
type RenewDialogProps = {
  renewal: Renewal                       // values go in
  onConfirm: (loanId: number) => void    // events go out
  onCancel: () => void
}
```

### State

```ts
// One value, so "saving" and "refused" are never true together
type Renewal =
  | { status: "closed" }
  | { status: "open" | "saving"; loanId: number }
  | { status: "refused"; loanId: number; message: string }
```

### Interactions

#### Renew a loan

```text
<RenewButton>                             # in the row of the loan
  on(press)
    renewal = open(loan.id)
    <RenewDialog>
      focus -> Confirm                    # goes back to the row when the dialog closes
      on(Confirm)
        if renewal is saving: return      # a second press sends nothing
        renewal = saving
        useRenewLoan().mutate(loan.id)
          api.renew(loan.id)
            POST /loans/{loan_id}/renewals
              200       -> invalidate ["loans"]; renewal = closed
              409       -> renewal = refused(message)    # the dialog stays open
              no answer -> renewal = refused("Could not renew the loan")
      on(Escape | Cancel)
        if renewal is not saving: renewal = closed
```

### View States

| View | State | The user sees | The user can |
|---|---|---|---|
| Renew Dialog | saving | "Renewing…" on the button | Wait |

---

## Data Models

No stored data changes.

---

## Error Handling

| Condition | Guard | Error message |
|---|---|---|
| The loan has one renewal | Status 409 | `"renewal limit reached"` |
| No connection, or another status | `!r.ok` | `"Could not renew the loan"` |

### User Interface Errors

| Failure | Where | Shown as | The user sees | What stays | The user can |
|---|---|---|---|---|---|
| Status 409 | Renew Dialog | Inline message, `<Alert>` above the buttons | `"renewal limit reached"` | The dialog and the loan | Cancel |
| No connection | Renew Dialog | Inline message, `<Alert>` above the buttons | `"Could not renew the loan"` | The dialog and the loan | Try again, cancel |

---

## Testing Strategy

The new tests extend `web/src/loans/LoanScreen.test.tsx`. All cases show loan 1, due 2026-03-15.

### Seams

- **S1** (small): the rendered `LoanScreen` with a fake API client. Catches: wrong states, calls and focus. Misses: the real route.

### User Interface Tests

Test the dialog through `LoanScreen` (S1):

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
|---|---|
| `web/src/loans/LoanList.tsx:8` | Each row gets one more button |

---

## Correctness Properties

**No property:** the dialog has four exact states, and the cases cover each of them.
