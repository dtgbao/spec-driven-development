# How to write the User Interface part of design.md

`## User Interface` comes after the topic parts and before Data Models. It is for each app that a person operates: web, mobile, desktop or terminal.

Before you write it, find what the app has: its component library, its theme or tokens, its navigation, its way to load remote data, and one screen that is near the change. Use them.

````markdown
## User Interface

<One sentence: what the user can do now, and on which screen.>

### User Flow

```mermaid
flowchart LR
    List[Loan List] -->|Renew| Dialog[Renew Dialog]
    Dialog -->|Cancel| List
    Dialog -->|Confirm| Answer{Answer of the API}
    Answer -->|renewed| List
    Answer -->|refused| Dialog
    Answer -->|no connection| Dialog
```

### Layout

```text
Wide window                              Narrow window
┌──────────────────────────────────┐     ┌──────────────────┐
│ Loans              [Overdue ▾]   │     │ Loans       [▾]  │
├──────────────────────────────────┤     ├──────────────────┤
│ Dune      due 15 Mar    [Renew]  │     │ Dune             │
│ Emma      due 18 Mar    [Renew]  │     │ due 15 Mar [Renew]│
└──────────────────────────────────┘     └──────────────────┘
```

### Component Tree

```diff
 <LoanScreen>            # src/loans/LoanScreen.tsx, owns `renewal`
   useLoans(filter)      # owns the loans of the API
   <LoanFilter>          # the filter is in the route
   <LoanList>
     <LoanRow>           # shows one loan, has no state
+      <RenewButton>
+  <RenewDialog>         # src/loans/RenewDialog.tsx, does not call the API
```

### Component Interfaces

```tsx
type RenewDialogProps = {
  loan: Loan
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

| State | Owner | Where | Ends when |
|-------|-------|-------|-----------|
| Loans | `useLoans` | Cache of remote data | A renewal succeeds. Then it loads again |
| Filter | Route | `?status=overdue` | The user selects another filter |
| Renewal | `LoanScreen` | Local | The dialog closes |

### Interactions

```text
on(Renew in a row)
  renewal = open(loan.id)
  focus -> Confirm                       # goes back to the row when the dialog closes

on(Confirm)
  if renewal is saving: return           # a second press sends nothing
  renewal = saving
  answer = await api.renew(loan.id)      # POST /loans/{loan_id}/renewals
  if answer is refused or lost
    renewal = refused(message)           # the dialog stays open, so the user can try again
  else
    reload loans
    renewal = closed

on(Escape | back gesture | Cancel)
  if renewal is not saving: renewal = closed
```

### View States

| View | State | The user sees | The user can |
|------|-------|---------------|--------------|
| Loan List | loading | 5 empty rows, and "Loading loans" for a screen reader | Go to another screen |
| Loan List | empty | "No loans" | Clear the filter |
| Renew Dialog | saving | "Renewing…" on the button | Wait |

### Folder Structure

```diff
 src/loans/
 ├── LoanScreen.tsx
+├── RenewDialog.tsx         # the dialog and its props
+├── RenewDialog.test.tsx
 └── useLoans.ts             # loads and renews loans
```

### Design System

```ts
// A component uses a role, not a raw value. The look in Key Decisions gives each value
export const tokens = {
  color: { surface: "<hex>", text: "<hex>", accent: "<hex>", danger: "<hex>" },
  space: ["<px>", "<px>", "<px>"],
  type: { title: ["<px>", "<px>"], body: ["<px>", "<px>"] },   // size, line height
  radius: { control: "<px>", panel: "<px>" },
}
```
````

A Design System has its reason in Key Decisions, in the Overview:

````markdown
| Decision | Choice | Rationale |
|----------|--------|-----------|
| Look | <The type, the colors and the density, in a few words> | <Who uses the app, where, for how long, and what they must see first> |
````

The errors and the tests of the interface go into the parts that hold the others:

````markdown
## Error Handling

<The table of the conditions, guards and messages of the code.>

### User Interface Errors

| Failure | Where | The user sees | What stays | The user can |
|---------|-------|---------------|------------|--------------|
| Status 409 on a renewal | Renew Dialog | `"renewal limit reached"` | The dialog and the loan | Cancel |
| No answer on a renewal | Renew Dialog | `"Could not renew the loan"` | The dialog and the loan | Try again, cancel |
| The loans do not load | Loan List | `"Could not load the loans"` | The filter | Try again |

## Testing Strategy

### Seams

- **S2** (small): the rendered `LoanScreen` with a fake API client. Catches: wrong states, calls and focus. Misses: the real route.

### User Interface Tests

Test the screen as a user does, through `LoanScreen` (S2):

- **TC-6**: Renew loan 1 and confirm → the dialog closes, and the row shows 2026-03-29 (1.1)
- **TC-7**: The API refuses loan 1 → the open dialog shows "renewal limit reached" (2.1)
- **TC-8**: Confirm two times before the answer → the client has 1 call (1.1)
- **TC-9**: Press Escape in the dialog → the client has 0 calls, and the focus is on Renew of loan 1 (1.1)
- **TC-10**: Confirm loan 1, and the answer waits → the button shows "Renewing…" (1.1)
- **TC-11**: The client loses the connection on a renewal → the open dialog shows "Could not renew the loan" (2.2)
- **TC-12**: The list waits for its answer → "Loading loans" is there for a screen reader (3.1)
- **TC-13**: The API has no loans → the list shows "No loans" (3.2)
- **TC-14**: The loans do not load → the list shows "Could not load the loans", and Try again makes a 2nd call (3.3)
````

## Parts

| Part | Necessary | Shows |
|---|---|---|
| User Flow | Yes | Each screen, the action that leaves it, and each way back: cancel, failure, no permission |
| Layout | A new screen, or a new arrangement of one | A wireframe with real labels, for the widest and the narrowest window |
| Component Tree | Yes | Which component contains which, the file of each new one, and who owns each state |
| Component Interfaces | Yes | The typed inputs, events and slots of each new or changed component |
| State | Yes | The type of each state with more than two values, and one owner for each state |
| Interactions | Yes | Pseudocode for each action of the user: state changes, calls, focus and failure |
| View States | A view waits for data or can have none | Loading, empty, saving and no permission: what the user sees and can do |
| Folder Structure | New folders, or files that move | A file tree with the task of each file |
| Design System | The app has no theme and no component library | The tokens, in the format of the app |
| User Interface Errors | Yes, in Error Handling | Each failure that reaches the user: its place, its message, what stays, and the next action |
| User Interface Tests | Yes, in Testing Strategy | Cases at a seam that renders the component |

## Rules

- Write the code in the language of the app: JSX, Vue, SwiftUI, Compose, Flutter, XAML. The tree is always an indented tree.
- If a part exists in the app, show only the change, as a `diff`. A small change has a small tree and one interaction.
- A component, a state and a route have the same name in each part.
- Each call in Interactions shows its success, its failure, a second press, and what occurs if the user leaves before the answer.
- Name each input that the platform has: pointer, touch, keyboard, back gesture, screen reader. An action that has only one of them is not complete.
- User Interface Errors has each failure that Interactions can get: refused, no connection, a slow answer, no permission, and an input that is not valid. View States does not repeat them.
- Each interaction, each row of View States and each row of User Interface Errors has a test case. The case has the same quoted text as the row. For a row with no quoted text, the case has the name of the state.
- A rendered component with a fake client is a small seam. A browser, a simulator or a device is a large seam, and its cases go in End-to-End Tests.
- Find a control in a test by its role or its label, as a user does. Test what the user sees, not the internal state of the component.
- Test the keyboard, the focus and the name for a screen reader, where the change adds a control or a dialog.
- If the app has a theme or a component library, name it in one line below the component tree. Do not write a Design System part.
- For a new Design System, select the look first: write the row Look in Key Decisions, with the reason from the product and its users. Then calculate each token from it. The template has no values, because two products do not have the same look.
- In a bugfix, use none of these parts, unless the fix changes them.
