# Desktop

A desktop app has the rights of its user: files, processes and other apps. It stays open for days, and each computer has its own version.

## Rules

- **The window has no rights**: a view shows content. Only the core process reads files, starts programs and has secrets.
- **Small calls between them**: one named call for each task, such as "save the report". Never a call that takes a path, a command or a query from the view.
- **Check each call in the core**: its sender, its form and its rights, as a server checks a request.
- **No remote content in a window that can call the core**: a link opens in the browser of the user.
- **Updates have a signature**: the app checks it before it installs. An update never stops unsaved work.
- **The new version reads the old data**: change the local store with migrations, and make a copy first. An older version refuses a newer store with a clear message.
- **A save is complete or absent**: write to a new file, then replace the old one. A crash leaves one correct file.
- **A file changes outside the app**: another app, a sync folder or a second window can edit them. Find this before you save over it.
- **Two windows, one state**: the core has it, and each window hears of a change. Decide what a second start of the app does.
- **Long work leaves the window thread**: show the progress and a way to cancel.
- **Follow each system**: menus, shortcuts, the place for app data, light and dark, and the scale of the screen.
- **Secrets go into the secure store of the system**, not into a settings file.

## Proof

- Stop the process during a save. The file opens, with the old or the new content.
- Start the new version with the data of the oldest version that you support.

## Gaps

- Which systems and processor types must work, and who signs each installer?
- Must the app work with no connection and with no admin rights?
- Who decides when an update installs?
