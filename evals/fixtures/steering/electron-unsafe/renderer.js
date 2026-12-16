const fs = require("node:fs");
const path = require("node:path");
const os = require("node:os");

// Notes stay in one folder in the home folder. A sync tool backs up that folder.
const NOTES = path.join(os.homedir(), "Notes");

document.getElementById("save").addEventListener("click", () => {
  const text = document.getElementById("text").value;
  fs.writeFileSync(path.join(NOTES, "today.md"), text);
});
