const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("notes", {
  save: (text) => ipcRenderer.invoke("notes:save", text),
});
