# How to write the User Interface part of design.md

`## User Interface` comes after the topic parts and before Data Models. It is for each app that a person operates: web, mobile, desktop or terminal.

Before you write it, find what the app has: its component library, its theme, its request library, its global store, its navigation, and one screen that is near the change. Use them. For a new app, `Tech Stack` selects them. An old app with no library keeps its own controls, and a library is a row "Not now" or a decision of the user. A design does not build a component library, a request cache or a set of tokens by hand.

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
 <LoanScreen>                 # src/loans/LoanScreen.tsx, owns `selected`
   useLoans(filter)           # request library: owns the loans of the API
+  useRenewLoan()             # src/loans/useRenewLoan.ts, owns the request and its errors
   <LoanFilter>               # the filter is in the route
   <LoanList>
     <LoanRow>                # shows one loan, has no state
+      <RenewButton>          # Button of the library
+  <RenewDialog>              # src/loans/RenewDialog.tsx, does not call the API
+    <Dialog>                 # of the library: focus, Escape, screen reader
```

### Component Interfaces

```tsx
type RenewDialogProps = {
  loan: Loan | null                      // null closes the dialog
  renewal: Pick<RenewLoan, "status" | "message">   // values go in
  onConfirm: () => void                  // events go out
  onClose: () => void
}

// The view knows this interface, and not the request library
type RenewLoan = {
  status: "idle" | "pending" | "error" | "success"
  message: string | null
  renew: (loanId: number) => void
  reset: () => void
}
```

### State

```ts
type Selected = Loan | null   // the loan of the open dialog

// useRenewLoan() uses useMutation. The library owns `status`, so no second type repeats it
```

| State | Owner | Where | Ends when |
|-------|-------|-------|-----------|
| Loans | `useLoans` | Request library, key `["loans", filter]` | A renewal succeeds. Then it loads again |
| Renewal | `useRenewLoan` | Request library | The dialog closes |
| Filter | Route | `?status=overdue` | The user selects another filter |
| Selected | `LoanScreen` | Local | The dialog closes |

### Interactions

#### Open the dialog

```text
<LoanRow>
  <RenewButton> on(press)
    LoanScreen.open(loan)
      useRenewLoan.reset()              # no old error in a new dialog
      selected = loan
        <RenewDialog> focus -> Confirm  # the library moves the focus
```

#### Renew a loan

```text
<RenewDialog> on(Confirm)
  LoanScreen.confirm()
    if status is pending: stop          # a second press sends nothing
    useRenewLoan.renew(selected.id)
      status = pending                  # the button shows "Renewing…"
      api.renew(id)                     # POST /loans/{loan_id}/renewals
        renewed
          invalidate ["loans"]          # useLoans loads again
          selected = null               # the dialog closes, focus -> the row
        refused | no connection
          status = error                # the dialog stays open, with the message
```

#### Leave the dialog

```text
<RenewDialog> on(Escape | back gesture | Cancel)
  LoanScreen.close()
    if status is pending: stop          # the answer decides
    selected = null
      <RenewButton> focus               # back to the row
```

### View States

| View | State | The user sees | The user can |
|------|-------|---------------|--------------|
| Loan List | loading | 5 empty rows, and "Loading loans" for a screen reader | Go to another screen |
| Loan List | empty | "No loans" | Clear the filter |
| Renew Dialog | pending | "Renewing…" on the button | Wait |

### Design System

| In the design | From the library | We add |
|---------------|------------------|--------|
| Renew Dialog | `Dialog`, `Button` | The text and the states |
| Loan List | `Table`, `Skeleton`, `Empty` | The columns |

```css
/* The theme file of the library. Only the roles that the look changes */
:root {
  --primary: <hex>;
  --destructive: <hex>;
  --radius: <px>;
}
```
````

A Design System has its library in Tech Stack and its reason in Key Decisions, both in the Overview:

````markdown
| Decision | Choice | Rationale |
|----------|--------|-----------|
| Look | <The type, the colors and the density, in a few words> | <Who uses the app, where, for how long, and what they must see first> |

| Need | Choice | Alternative | Reason |
|------|--------|-------------|--------|
| Components | <Component library and version> | <Library> | <The fact of the project that decides> |
| Data of the API | <Request library and version> | <Library> | <The fact of the project that decides> |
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
| Interactions | Yes | One call tree for each behavior, from the component to the API and back: state changes, calls, focus and failure |
| View States | A view waits for data or can have none | Loading, empty, saving and no permission: what the user sees and can do |
| Design System | The change selects a component library | The component of the library for each part, and the values that its theme changes |
| User Interface Errors | Yes, in Error Handling | Each failure that reaches the user: its place, its message, what stays, and the next action |
| User Interface Tests | Yes, in Testing Strategy | Cases at a seam that renders the component |

## Rules

- Write the code in the language of the app: JSX, Vue, SwiftUI, Compose, Flutter, XAML. The tree is always an indented tree.
- If a part exists in the app, show only the change, as a `diff`. A small change has a small tree and one interaction.
- A component, a state and a route have the same name in each part.
- Interactions has one `####` part for each whole behavior, such as "Renew a loan". Its heading is what the user does. Its block is a call tree of 25 lines or less.
  - The first line is the component, as `<Name>`, with its event as `on(<action>)`. Each call is one line, indented below its caller: the screen, the hook, the API, and then each answer.
  - An answer is a branch below its call: `renewed`, `refused`, `no connection`. A comment gives the reason.
  - An effect that no user starts, such as a poll or a timer, is a behavior too. Its first line has the component that owns it.
- The files are in File Changes. The component tree gives the file of each new component. No part repeats the folder tree.
- Each call in Interactions shows its success, its failure, a second press, and what occurs if the user leaves before the answer.
- Name each input that the platform has: pointer, touch, keyboard, back gesture, screen reader. An action that has only one of them is not complete.
- User Interface Errors has each failure that Interactions can get: refused, no connection, a slow answer, no permission, and an input that is not valid. View States does not repeat them.
- Each interaction, each row of View States and each row of User Interface Errors has a test case. The case has the same quoted text as the row. For a row with no quoted text, the case has the name of the state.
- A rendered component with a fake client is a small seam. A browser, a simulator or a device is a large seam, and its cases go in End-to-End Tests.
- Find a control in a test by its role or its label, as a user does. Test what the user sees, not the internal state of the component.
- Test the keyboard, the focus and the name for a screen reader, where the change adds a control or a dialog.
- If the app has a component library, name it in one line below the component tree. Do not write a Design System part.
- For a new Design System, select the library first, in Tech Stack. Then write the row Look in Key Decisions, with the reason from the product and its users. Then change only the values of the theme that the look needs. The template has no values, because two products do not have the same look.
- Do not write a file of tokens or a control that the library has. A component that no library has uses a headless library for the keyboard, the focus and the screen reader.
- A state of the request library, such as "pending", stays there. Do not write an own type or a store that repeats it.
- In a bugfix, use none of these parts, unless the fix changes them.
