(() => {
  const section = document.querySelector("#variants");
  const book = document.querySelector(".book-tree").dataset.book;
  const scene = section.dataset.scene;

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
      throw Error("Cannot reach Studio. Try again.");
    }
    if (!response.ok)
      throw Error(typeof result.detail === "string" ? result.detail : "Could not save.");
    return result;
  }

  function showComments(items) {
    for (const card of section.querySelectorAll(".variant-card")) {
      const list = card.querySelector(".art-comments");
      list.replaceChildren(
        ...items
          .filter((entry) => entry.artifact === card.dataset.receipt)
          .map((entry) => {
            const row = document.createElement("li");
            row.textContent = entry.text;
            return row;
          }),
      );
    }
  }

  async function loadComments() {
    const result = await call(`/storybook/${book}/workspace/comments`, "GET");
    showComments(result.comments);
  }

  section.addEventListener("submit", async (event) => {
    const form = event.target;
    if (!form.matches(".art-comment")) return;
    event.preventDefault();
    const card = form.closest(".variant-card");
    const status = card.querySelector(".art-status");
    const input = form.querySelector("textarea");
    const button = form.querySelector("button");
    const text = input.value.trim();
    if (!text) {
      status.textContent = "Write a comment.";
      return;
    }
    if (form.savedText !== text) {
      form.savedText = text;
      form.commentId = crypto.randomUUID();
    }
    button.disabled = true;
    status.textContent = "";
    try {
      await call(`/storybook/${book}/workspace/comments`, "POST", {
        id: form.commentId,
        artifact: card.dataset.receipt,
        scene,
        text,
      });
      if (input.value.trim() === text) input.value = "";
      form.savedText = null;
      await loadComments();
      status.textContent = "Comment saved.";
    } catch (error) {
      status.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });

  section.addEventListener("click", async (event) => {
    const button = event.target.closest(".variant-select");
    if (!button || button.getAttribute("aria-pressed") === "true") return;
    const card = button.closest(".variant-card");
    const status = card.querySelector(".art-status");
    button.disabled = true;
    status.textContent = "";
    try {
      await call(`/storybook/${book}/api/scenes/${scene}/selection`, "PUT", {
        receipt: card.dataset.receipt,
        previous: section.dataset.previous || null,
      });
      location.reload();
    } catch (error) {
      status.textContent = error.message;
      button.disabled = false;
    }
  });

  loadComments().catch(() => {});
})();
