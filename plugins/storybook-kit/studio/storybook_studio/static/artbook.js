const artbook = document.querySelector("#artbook");

async function saveArtbook(card, control, operation) {
  const status = card.querySelector(".art-status");
  control.disabled = true;
  status.textContent = "";
  try {
    await operation();
  } catch (error) {
    status.textContent = error.message || "Could not save.";
  } finally {
    control.disabled = false;
  }
}

async function editArtbook(card, path, method, data) {
  const response = await fetch(
    `${location.pathname}/items/${card.dataset.item}/${path}`,
    {
      method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ board_version: artbook.dataset.version, ...data }),
    },
  );
  const result = await response.json();
  if (!response.ok)
    throw Error(typeof result.detail === "string" ? result.detail : "Could not save.");
  return result;
}

artbook.addEventListener("submit", (event) => {
  const form = event.target;
  if (!form.matches(".art-comment")) return;
  event.preventDefault();
  const card = form.closest(".art-card");
  const input = form.querySelector("textarea");
  const text = input.value.trim();
  if (!text) {
    card.querySelector(".art-status").textContent = "Write a comment.";
    return;
  }
  if (form.savedText !== text) {
    form.savedText = text;
    form.commentId = crypto.randomUUID();
  }
  saveArtbook(card, event.submitter || form.querySelector("button"), async () => {
    const comment = await editArtbook(card, "comments", "POST", { id: form.commentId, text });
    const row = document.createElement("li");
    row.textContent = comment.text;
    card.querySelector(".art-comments").append(row);
    if (input.value.trim() === text) input.value = "";
    form.savedText = null;
    card.querySelector(".art-status").textContent = "Comment saved.";
  });
});

artbook.addEventListener("click", (event) => {
  const button = event.target.closest(".style-choice");
  if (!button || button.getAttribute("aria-pressed") === "true") return;
  const card = button.closest(".art-card");
  saveArtbook(card, button, async () => {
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
    card.querySelector(".art-status").textContent = "Selection saved.";
  });
});
