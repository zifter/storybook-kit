(() => {
  const section = document.querySelector("#variants");
  const book = document.querySelector(".book-tree").dataset.book;
  const scene = section.dataset.scene;
  const thread = document.querySelector("[data-scene-thread]");
  const flashKey = `studio:selected:${book}:${scene}`;

  async function call(url, method, data) {
    let response, result;
    try {
      response = await fetch(url, {
        method,
        headers: { "Content-Type": "application/json" },
        body: data === undefined ? undefined : JSON.stringify(data),
      });
      result = await response.json();
    } catch {
      throw Error("Cannot reach Studio. Nothing was saved; try again.");
    }
    if (!response.ok)
      throw Error(typeof result.detail === "string" ? result.detail : "Could not save.");
    return result;
  }

  const forms = [...document.querySelectorAll(".variant-card .art-comment, [data-scene-thread] .art-comment")];

  function target(form) {
    const card = form.closest(".variant-card");
    return card
      ? { artifact: card.dataset.receipt, key: card.dataset.receipt, list: card.querySelector(".art-comments") }
      : { artifact: "project.json", key: `scene:${scene}`, list: thread.querySelector(".art-comments") };
  }

  function row(entry) {
    const item = document.createElement("li");
    item.textContent = entry.text;
    return item;
  }

  function showComments(items) {
    for (const form of forms) {
      const { artifact, list } = target(form);
      const own = items.filter((entry) =>
        artifact === "project.json"
          ? entry.scene === scene && entry.artifact === "project.json"
          : entry.artifact === artifact,
      );
      list.replaceChildren(...own.map(row));
    }
    if (!thread) return;
    // Variant comments also appear in the scene thread, labelled with their attempt.
    const list = thread.querySelector(".art-comments");
    for (const entry of items) {
      const match = /^renders\/[^/]+\/attempts\/(v[0-9]+)\.json$/.exec(entry.artifact || "");
      if (!match || entry.scene !== scene) continue;
      const item = document.createElement("li");
      const link = document.createElement("a");
      link.href = `#attempt-${match[1]}`;
      link.textContent = `On ${match[1]}`;
      item.append(link, `: ${entry.text}`);
      list.append(item);
    }
  }

  async function loadComments() {
    const status = thread?.querySelector(".art-status");
    try {
      const result = await call(`/storybook/${book}/workspace/comments`, "GET");
      showComments(result.comments);
      if (status?.dataset.loadError) {
        status.replaceChildren();
        delete status.dataset.loadError;
      }
    } catch {
      if (!status) return;
      const retry = document.createElement("button");
      retry.type = "button";
      retry.textContent = "Retry";
      retry.addEventListener("click", loadComments);
      status.dataset.loadError = "true";
      status.replaceChildren("Could not load the comments. ", retry);
    }
  }

  for (const form of forms) {
    window.StudioDrafts.attach(
      form.querySelector("textarea"),
      `${book}:variant:${target(form).key}`,
      form.querySelector(".art-status"),
    );
  }

  document.addEventListener("submit", async (event) => {
    const form = event.target;
    if (!forms.includes(form)) return;
    event.preventDefault();
    const status = form.querySelector(".art-status");
    const input = form.querySelector("textarea");
    const button = form.querySelector("button");
    const text = input.value.trim();
    if (!text) {
      window.StudioDrafts.invalid(status, "Write a comment first.");
      return;
    }
    if (form.savedText !== text) {
      form.savedText = text;
      form.commentId = crypto.randomUUID();
    }
    button.disabled = true;
    status.textContent = "Saving…";
    try {
      await call(`/storybook/${book}/workspace/comments`, "POST", {
        id: form.commentId,
        artifact: target(form).artifact,
        scene,
        text,
      });
      if (input.value.trim() === text) {
        input.value = "";
        window.StudioDrafts.clear(input);
      }
      form.savedText = null;
      await loadComments();
      status.textContent = "Comment saved.";
    } catch (error) {
      status.textContent = `${error.message} Your text is still here.`;
    } finally {
      button.disabled = false;
    }
  });

  section.addEventListener("click", async (event) => {
    const button = event.target.closest(".variant-select");
    if (!button || button.getAttribute("aria-pressed") === "true") return;
    const card = button.closest(".variant-card");
    const status = card.querySelector(".variant-select-status");
    button.disabled = true;
    status.textContent = `Selecting ${scene} ${card.dataset.version}…`;
    try {
      await call(`/storybook/${book}/api/scenes/${scene}/selection`, "PUT", {
        receipt: card.dataset.receipt,
        previous: section.dataset.previous || null,
      });
      try {
        sessionStorage.setItem(flashKey, card.dataset.version);
      } catch {
        // The page still shows the new selection after reloading.
      }
      // Drafts are stored per attempt, so reloading keeps any typed comment.
      location.reload();
    } catch (error) {
      status.textContent = error.message;
      button.disabled = false;
    }
  });

  try {
    const version = sessionStorage.getItem(flashKey);
    if (version) {
      sessionStorage.removeItem(flashKey);
      const status = document.querySelector(`#attempt-${version} .variant-select-status`);
      if (status)
        status.textContent = `Selected ${scene} ${version} for the next build. Editions already built are unchanged.`;
    }
  } catch {
    // No confirmation without session storage.
  }

  loadComments();
})();

// On a narrow window the spec starts folded so the attempts are in view; it stays one tap away.
if (matchMedia("(max-width: 900px)").matches) {
  const spec = document.querySelector(".scene-spec");
  if (spec) spec.open = false;
}
