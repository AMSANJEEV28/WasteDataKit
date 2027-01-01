// Portable copy. The Python build runs each analysis before publication.
import render from "./workspace.js";

const root = document.getElementById("study");
try {
  const response = await fetch("./runs.json");
  if (!response.ok) throw Error("Missing run");
  const runs = await response.json();
  function show(sample, task) {
    const data = {view: runs[sample], task, portable: true};
    render({
      parentElement: document, data,
      setStateValue: (_, value) => show(...value.split("/"))
    });
  }
  show("trips", "view");
} catch {
  root.innerHTML = '<p class="loader">The samples could not open. Reload this page or <a href="trips-report.pdf">read the trip report</a>.</p>';
}
