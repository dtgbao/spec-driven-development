const { app, BrowserWindow, ipcMain } = require("electron");
const fs = require("node:fs/promises");
const os = require("node:os");
const path = require("node:path");

// Notes stay in one folder in the home folder. A sync tool backs up that folder.
const NOTES = path.join(os.homedir(), "Notes");

function createWindow() {
  const win = new BrowserWindow({
    width: 900,
    height: 700,
    webPreferences: { preload: path.join(__dirname, "preload.js") },
  });
  win.loadFile(path.join(__dirname, "index.html"));
}

ipcMain.handle("notes:save", (_event, text) => fs.writeFile(path.join(NOTES, "today.md"), String(text)));

app.whenReady().then(createWindow);
app.on("window-all-closed", () => app.quit());
