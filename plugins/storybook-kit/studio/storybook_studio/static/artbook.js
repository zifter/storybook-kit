const artbook = document.querySelector("#artbook");
const artbookBook = document.querySelector(".book-tree").dataset.book;

async function saveArtbook(status, control, operation) {
  control.disabled = true;
  status.textContent = "Saving…";
  try {
    await operation();
  } catch (error) {
    status.textContent = error.message || "Could not save.";
  } finally {
    control.disabled = false;
  }
}

async function editArtbook(card, path, method, data) {
  let response, result;
  try {
    response = await fetch(`${location.pathname}/items/${card.dataset.item}/${path}`, {
      method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ board_version: artbook.dataset.version, ...data }),
    });
    result = await response.json();
  } catch {
    throw Error("Cannot reach Studio. Nothing was saved; try again.");
  }
  if (!response.ok)
    throw Error(typeof result.detail === "string" ? result.detail : "Could not save.");
  return result;
}

for (const form of artbook.querySelectorAll(".art-comment")) {
  const card = form.closest(".art-card");
  window.StudioDrafts.attach(
    form.querySelector("textarea"),
    `${artbookBook}:artbook:${artbook.dataset.version}:${card.dataset.item}`,
    form.querySelector(".art-status"),
  );
}

artbook.addEventListener("submit", (event) => {
  const form = event.target;
  if (!form.matches(".art-comment")) return;
  event.preventDefault();
  const card = form.closest(".art-card");
  const status = form.querySelector(".art-status");
  const input = form.querySelector("textarea");
  const text = input.value.trim();
  if (!text) {
    window.StudioDrafts.invalid(status, "Write a comment first.");
    return;
  }
  if (form.savedText !== text) {
    form.savedText = text;
    form.commentId = crypto.randomUUID();
  }
  saveArtbook(status, event.submitter || form.querySelector("button"), async () => {
    const comment = await editArtbook(card, "comments", "POST", { id: form.commentId, text });
    const row = document.createElement("li");
    row.textContent = comment.text;
    card.querySelector(".art-comments").append(row);
    if (input.value.trim() === text) {
      input.value = "";
      window.StudioDrafts.clear(input);
    }
    form.savedText = null;
    status.textContent = "Comment saved.";
  });
});

artbook.addEventListener("click", (event) => {
  const button = event.target.closest(".style-choice");
  if (!button || button.getAttribute("aria-pressed") === "true") return;
  const card = button.closest(".art-card");
  const status = card.querySelector(".art-select-status");
  saveArtbook(status, button, async () => {
    const review = await editArtbook(card, "selection", "PUT", {
      previous: artbook.dataset.selected || null,
    });
    artbook.dataset.selected = review.selected_style;
    artbook.querySelectorAll(".style-choice").forEach((choice) => {
      const option = choice.closest(".art-card");
      const selected = option.dataset.item === review.selected_style;
      option.classList.toggle("art-card-selected", selected);
      option.querySelector(".art-style-badge").hidden = !selected;
      choice.setAttribute("aria-pressed", selected);
      choice.textContent = selected ? "Style selected" : "Select style";
      if (selected)
        artbook.querySelector(".art-current-style strong").textContent =
          option.querySelector("h3").textContent;
    });
    status.textContent = "Style selection saved.";
  });
});
