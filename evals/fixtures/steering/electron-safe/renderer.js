document.getElementById("save").addEventListener("click", () => {
  window.notes.save(document.getElementById("text").value);
});
