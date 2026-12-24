# Frontend

A frontend shows state to a person and turns their actions into changes. The rules are the same on the web, on a phone, on a desktop and in a terminal.

## Rules

- **What the app has comes first**: use its components, tokens and navigation. Prefer a native control to one that you build.
- **Compose, do not configure**: a component takes its content as children or slots. Many options for its look are a sign of two components.
- **One task for each component**: one part loads data, another part shows it. The part that shows data gets values and reports events, so a test needs no network.
- **Values go down, events go up**: if a value goes through three components that do not use it, supply it from the nearest common place.
- **One owner for each state**: select the smallest scope of the table below. Calculate a value that comes from other state. Do not store it.
- **No impossible state**: use one status with named values, not two booleans that can disagree.
- **Each wait has an end**: a view that loads has a loading, an empty, a failed and a complete form. A failure keeps what the user typed and gives the next action.
- **Old answers lose**: an answer that comes after the user moved on does not change the screen. A second press does not send a second request.
- **Show the result early only if you can undo it**: keep the old value, and put it back when the request fails.
- **Each action has each input**: touch, pointer, keyboard and assistive technology, as the platform has them. Each control has a name that a screen reader can say.
- **Focus follows the change**: it goes into a dialog that opens, and back to its origin when the dialog closes.
- **Color is not the only sign**: add a text or an icon. Contrast is 4.5:1 for text, and 3:1 for large text and controls.
- **The window decides, not the device**: start with the narrowest window. Text can grow, and a translation can be longer. Obey the safe areas and the smallest touch target of the platform.
- **Values come from a scale**: color roles, spacing, type and radius are tokens. Order the screen by what the user needs first, with real content. Default gradients, equal card grids and large empty padding show that nobody decided.

## Where a state is

| State | Web | Phone | Desktop |
|---|---|---|---|
| Used by one view | Component | View or composable | Control or view model |
| Used by near views | Nearest common parent | Screen model | Window model |
| Selected item, filter, page | URL | Route argument, kept when the system stops the app | Window state, kept for the next start |
| Data of a server | Request cache | Repository with a cache | Repository with a cache |
| Theme, language, account | Context | Environment | Application |

## Gaps

- What does the user see with no connection, a slow answer, or no permission?
- What occurs to an unfinished input when the user leaves?
