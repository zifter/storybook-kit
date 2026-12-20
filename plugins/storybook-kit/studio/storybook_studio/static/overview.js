(() => {
  const panel = document.querySelector("#audit[data-url]");
  if (!panel) return;
  const make = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };

  function result(title, data) {
    const block = make("div", undefined, "audit-block");
    const heading = make("h4", title);
    let state;
    if (!data.ran) state = make("span", "Could not run", "status status-unknown");
    else if (data.ok) state = make("span", "Passed", "status status-approved");
    else state = make("span", `Failed · ${data.problems.length} problem${data.problems.length === 1 ? "" : "s"}`, "status status-invalid");
    heading.append(" ", state);
    block.append(heading);
    const when = new Date(data.checked_at);
    const meta = make("p", `${data.command} · checked ${isNaN(when) ? data.checked_at : when.toLocaleString()}`, "audit-meta");
    block.append(meta);
    if (!data.ran) block.append(make("p", data.error || "The audit did not start."));
    if (data.problems.length) {
      const list = make("ul");
      for (const problem of data.problems) list.append(make("li", problem));
      block.append(list);
    }
    return block;
  }

  async function run() {
    panel.querySelectorAll(".audit-block, .audit-error, .audit-loading").forEach((node) => node.remove());
    const loading = make("p", "Running the project audit and the publishing check…", "audit-loading");
    panel.append(loading);
    try {
      const response = await fetch(panel.dataset.url);
      if (!response.ok) throw Error(`Studio answered ${response.status}`);
      const data = await response.json();
      loading.remove();
      panel.append(
        result("Project audit", data.audit),
        result("Publishing check (every text approved)", data.publishing),
      );
    } catch (error) {
      loading.remove();
      const message = make("p", `The audit could not be loaded: ${error.message}. `, "audit-error");
      const retry = make("button", "Retry");
      retry.type = "button";
      retry.addEventListener("click", run);
      message.append(retry);
      panel.append(message);
    }
  }
  run();
})();
