# Mobile

A phone app runs on a device that the system controls. The network goes away, the system stops the app, and old versions stay in use for years.

## Rules

- **The system can stop the app at any time**: save what the user typed and where they are. After a new start, the app shows the same place.
- **No connection is a normal state**: show the saved data and its age. Say which actions wait for a connection.
- **One source for the screen**: the screen reads the local store, and a sync writes to it. The screen does not mix local data with an answer of the server.
- **Decide who wins**: two devices can change the same item. Select the last write, a merge or a question to the user before you write the sync.
- **A waiting action is safe to send again**: keep it in the local store with its own key, and send it in order.
- **Background work is a request, not a promise**: the system selects the time and can refuse. Work with a fixed time belongs to the server, with a push message.
- **Ask for a permission at the moment of use**: say why first. The feature has a form for "no", also when the user removes the permission later.
- **Secrets go into the secure store of the system**, not into settings, a database or a log.
- **Old versions still call the API**: add fields and keep the old ones. The server can tell a version that it must update.
- **A store release is slow, and nobody can take it back**: put a risky feature behind a switch of the server.
- **Links are input**: a deep link and a push message can hold wrong or hostile data. Check them as you check a request.
- **Battery and data cost the user**: load a page of a list, not the list. Load images in the size of the view.

## Proof

- Stop the app from the system during an input. After the start, the input is there.
- Turn off the network during a write. After it returns, the server has the write one time.

## Gaps

- Which system versions and device sizes must work?
- What can the user do with no connection, and for how long?
- What happens to the local data at sign-out?
