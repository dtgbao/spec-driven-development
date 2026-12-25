# How to write the User Interface part of design.md

`## User Interface` comes after the topic parts and before Data Models. It is for each app that a person operates: web, mobile, desktop or terminal.

Before you write it, find what the app has: its component library, its theme, its navigation, its way to load remote data, and one screen that is near the change. Use them. For a new app, use the libraries of the selected approach.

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

shadcn/ui gives `Dialog`, `Button` and `Alert`.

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

#### Renew a loan

```text
<RenewButton>                                 # in the row of the loan
  on(press)
    renewal = open(loan.id)
    <RenewDialog>
      focus -> Confirm                        # goes back to the row when the dialog closes
      on(Confirm)
        if renewal is saving: return          # a second press sends nothing
        renewal = saving
        useRenewLoan().mutate(loan.id)
          POST /loans/{loan_id}/renewals
            200       -> invalidate ["loans"]; renewal = closed
            409       -> renewal = refused(message)    # the dialog stays open
            no answer -> renewal = refused("Could not renew the loan")
      on(Cancel | Escape | back gesture)
        if renewal is not saving: renewal = closed
```

#### Filter the loans

```text
<LoanFilter>
  on(select)
    route = ?status=<value>
      useLoans(filter)
        GET /loans?status=<value>
          200       -> <LoanList>
          no answer -> <LoanList> "Could not load the loans", Try again
          an answer for an older filter -> ignored
```

### View States

| View | State | The user sees | The user can |
|------|-------|---------------|--------------|
| Loan List | loading | 5 empty rows, and "Loading loans" for a screen reader | Go to another screen |
| Loan List | empty | "No loans" | Clear the filter |
| Renew Dialog | saving | "Renewing…" on the button | Wait |

### Theme

```css
/* shadcn/ui. Only the values that differ from the library */
:root { --primary: <value>; --radius: <value>; }
```
````

A Theme has its reason in Key Decisions, in the Overview:

````markdown
| Decision | Choice | Rationale |
|----------|--------|-----------|
| Look | <What differs from the library, in a few words> | <Who uses the app, where, for how long, and what they must see first> |
````

The errors and the tests of the interface go into the parts that hold the others:

````markdown
## Error Handling

<The table of the conditions, guards and messages of the code.>

### User Interface Errors

| Failure | Where | Shown as | The user sees | What stays | The user can |
|---------|-------|----------|---------------|------------|--------------|
| Status 409 on a renewal | Renew Dialog | Inline message, `<Alert>` above the buttons | `"renewal limit reached"` | The dialog and the loan | Cancel |
| No answer on a renewal | Renew Dialog | Inline message, `<Alert>` above the buttons | `"Could not renew the loan"` | The dialog and the loan | Try again, cancel |
| The loans do not load | Loan List | Error view, `<Alert>` in place of the rows | `"Could not load the loans"` | The filter | Try again |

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
| Interactions | Yes | One `####` part for each whole behavior: a call tree from the component to the route, with each answer |
| View States | A view waits for data or can have none | Loading, empty, saving and no permission: what the user sees and can do |
| Theme | The product needs values that differ from its component library | Only these values, in the format of the library |
| User Interface Errors | Yes, in Error Handling | Each failure that reaches the user: its place, its form and component, its message, what stays, and the next action |
| User Interface Tests | Yes, in Testing Strategy | Cases at a seam that renders the component |

## How an error is shown

`Shown as` has one of these forms, then its component in backticks. Take the first row that fits:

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
- The component is in the component tree, or in the line of the library below it.
- A message on a new place also shows in the Layout.
- A screen reader says the message when it appears. An inline message is connected to its field.

## Rules

- Write the code in the language of the app: JSX, Vue, SwiftUI, Compose, Flutter, XAML. The tree is always an indented tree.
- If a part exists in the app, show only the change, as a `diff`. A small change has a small tree and one interaction.
- If each component is new, the component tree is a `text` block with no signs.
- A component, a state and a route have the same name in each part.
- A behavior is what the user wants to do, such as "Upload a file". Its title is a verb and its object. All events of that behavior are in its one tree.
- The tree starts with the component that the user operates, then `on(<event>)`. Below it are the hook, the call and the route, each one indented below its caller. It stops at the route: Components and Interfaces has the server.
- Each answer of a route is one line: the status, `->`, and what the user sees or which state changes.
- Each call in Interactions shows its success, its failure, a second press, and what occurs if the user leaves before the answer.
- Name each input that the platform has: pointer, touch, keyboard, back gesture, screen reader. An action that has only one of them is not complete.
- User Interface Errors has each failure that Interactions can get: refused, no connection, a slow answer, no permission, and an input that is not valid. View States does not repeat them.
- Each interaction, each row of View States and each row of User Interface Errors has a test case. The case has the same quoted text as the row. For a row with no quoted text, the case has the name of the state.
- A rendered component with a fake client is a small seam. A browser, a simulator or a device is a large seam, and its cases go in End-to-End Tests.
- Find a control in a test by its role or its label, as a user does. Test what the user sees, not the internal state of the component.
- Test the keyboard, the focus and the name for a screen reader, where the change adds a control or a dialog.
- The component library is the design system. Name it in one line below the component tree, with the components that you take from it.
- Build a component only if the library does not have it. Do not write a table of colors and sizes of your own, unless the user asked for a look from scratch.
- File Changes or Folder Structure has the files. The component tree gives the file of each new component.
- For a Theme, write the row Look in Key Decisions first, with the reason from the product and its users. Then select each value from it. The template has no values, because two products do not have the same look.
- In a bugfix, use none of these parts, unless the fix changes them.
