(() => {
  const page = document.querySelector("#book-content");
  const book = document.querySelector(".book-tree").dataset.book;
  const artifact = page.dataset.artifact;
  const base = `/storybook/${book}/workspace`;
  const lang = page.dataset.lang || "";
  const langQuery = lang ? `lang=${encodeURIComponent(lang)}` : "";
  let dirty = false;
  let comments;

  const make = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };

  async function request(path, method = "GET", data) {
    let response, result;
    try {
      response = await fetch(base + path, {
        method,
        headers: { "Content-Type": "application/json" },
        body: data === undefined ? undefined : JSON.stringify(data),
      });
      result = await response.json();
    } catch {
      throw Error("Cannot reach Studio. Try again.");
    }
    if (!response.ok)
      throw Error(typeof result.detail === "string" ? result.detail : "The action failed.");
    return result;
  }

  function loadComments() {
    comments ||= request("/comments").then((result) => result.comments);
    return comments;
  }

  function feedback(label, { scene = null, block = null, key = "" } = {}) {
    const panel = make("details", undefined, "workspace-panel");
    const status = make("p", "", "workspace-status");
    status.setAttribute("role", "status");
    const list = make("ul", undefined, "workspace-comments");
    const form = make("form");
    const inputLabel = make(
      "label",
      scene ? `Comment on scene ${scene}`
        : key.startsWith("paragraph-") ? `Comment on paragraph ${key.slice("paragraph-".length)}`
        : "Comment",
    );
    const input = make("textarea");
    input.maxLength = 4000;
    input.rows = 2;
    inputLabel.append(input);
    const submit = make("button", "Add comment");
    submit.type = "submit";
    const quote = make("blockquote", "", "workspace-quote");
    quote.hidden = true;
    form.append(quote, inputLabel, submit);
    form.append(status);
    panel.append(make("summary", label), list, form);
    window.StudioDrafts?.attach(input, `${book}:${artifact}:${scene || ""}:${key}`, status);
    let anchor = null;

    function showComments(items) {
      list.replaceChildren(...items.filter((entry) => {
        if (scene) return entry.scene === scene;
        if (entry.artifact !== artifact || entry.scene != null) return false;
        return block ? block.matches(entry.anchor) : !entry.anchor;
      }).map((entry) => {
        const row = make("li");
        if (entry.anchor) row.append(make("blockquote", entry.anchor.exact, "workspace-quote"));
        const attempt = /^renders\/[^/]+\/attempts\/(v[0-9]+)\.json$/.exec(entry.artifact || "");
        if (scene && attempt) {
          // A comment on one render attempt: say which, and link back to its card.
          const link = make("a", `On ${scene} ${attempt[1]}`);
          link.href = `/storybook/${book}/scenes/${scene}#attempt-${attempt[1]}`;
          const label = make("p", undefined, "workspace-target");
          label.append(link);
          row.append(label);
        }
        row.append(make("p", entry.text));
        return row;
      }));
      if (block) block.count(list.childElementCount);
    }

    async function refreshPanel() {
      try {
        showComments(await loadComments());
        if (status.dataset.loadError) {
          status.replaceChildren();
          delete status.dataset.loadError;
        }
      } catch {
        comments = undefined;
        const retry = make("button", "Retry");
        retry.type = "button";
        retry.addEventListener("click", refreshPanel);
        status.dataset.loadError = "true";
        status.replaceChildren("Could not load the comments. ", retry);
      }
    }
    panel.addEventListener("toggle", () => {
      if (panel.open) refreshPanel();
    });

    let pendingKey;
    let pendingId;
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const text = input.value.trim();
      if (submit.disabled) return;
      if (!text) {
        window.StudioDrafts?.invalid(status, "Write a comment first.");
        return;
      }
      const key = JSON.stringify([text, anchor]);
      if (key !== pendingKey) {
        pendingKey = key;
        pendingId = crypto.randomUUID();
      }
      submit.disabled = true;
      status.textContent = "Saving…";
      try {
        await request("/comments", "POST", { id: pendingId, artifact, scene, text, anchor });
        comments = undefined;
        if (input.value.trim() === text) {
          input.value = "";
          window.StudioDrafts?.clear(input);
        }
        pendingKey = undefined;
        status.textContent = "Comment saved.";
        showComments(await loadComments());
      } catch (error) {
        comments = undefined;
        status.textContent = `${error.message} Your text is still here.`;
      } finally {
        submit.disabled = false;
      }
    });
    return {
      panel,
      refresh: showComments,
      openAt(target) {
        anchor = target;
        quote.hidden = !target;
        quote.textContent = target?.exact || "";
        panel.open = true;
        input.focus();
      },
    };
  }

  function textAnchor(paragraph, number, range) {
    const full = paragraph.textContent;
    let raw = full;
    let offset = 0;
    if (range) {
      raw = range.toString();
      const preceding = document.createRange();
      preceding.selectNodeContents(paragraph);
      preceding.setEnd(range.startContainer, range.startOffset);
      offset = preceding.toString().length;
    }
    const start = offset + raw.length - raw.trimStart().length;
    const exact = [...raw.trim()].slice(0, 4000).join("");
    if (!exact) return null;
    return {
      paragraph: number,
      start: [...full.slice(0, start)].length,
      exact,
      prefix: [...full.slice(0, start)].slice(-32).join(""),
      suffix: [...full.slice(start + exact.length)].slice(0, 32).join(""),
    };
  }

  function inlineFeedback(container) {
    const paragraphs = [...container.querySelectorAll("p")]
      .filter((paragraph) => !paragraph.closest("header, footer, nav, figure") && paragraph.textContent.trim());
    const controls = new Map();
    let selected = null;
    let active = null;
    let closeEditor;

    paragraphs.forEach((paragraph, index) => {
      const number = index + 1;
      const row = make("div", undefined, "workspace-text-row");
      const button = make("button", "+", "workspace-inline-button");
      button.type = "button";
      button.setAttribute("aria-label", `Comment on paragraph ${number}`);
      button.title = "Comment on this paragraph";
      const excerptButton = make("button", "Comment on selection", "workspace-excerpt-button");
      excerptButton.type = "button";
      excerptButton.hidden = true;
      const discussion = feedback("Paragraph comments", {
        key: `paragraph-${number}`,
        block: {
          matches: (anchor) => anchor?.paragraph === number && paragraph.textContent.includes(anchor.exact),
          count: (count) => {
            row.classList.toggle("workspace-text-discussed", count > 0);
            button.textContent = count || "+";
          },
        },
      });
      const open = () => {
        const range = selected?.paragraph === paragraph ? selected.range : null;
        const anchor = textAnchor(paragraph, number, range);
        if (anchor) discussion.openAt(anchor);
      };
      for (const control of [button, excerptButton]) {
        control.addEventListener("pointerdown", (event) => {
          // Keep the text selection until the click has captured the quote.
          if (selected?.paragraph === paragraph) event.preventDefault();
        });
        control.addEventListener("click", open);
      }
      paragraph.before(row);
      row.id = `text-paragraph-${number}`;
      const actions = make("div", undefined, "workspace-text-actions");
      actions.append(button);
      row.append(paragraph, actions, excerptButton);
      if (page.dataset.editable && paragraph.hasAttribute("data-edit-line")) {
        const edit = make("button", "✎", "workspace-inline-button workspace-paragraph-edit");
        edit.type = "button";
        edit.title = "Edit paragraph";
        edit.setAttribute("aria-label", `Edit paragraph ${number}`);
        edit.setAttribute("aria-expanded", "false");
        edit.addEventListener("click", () => {
          if (edit.getAttribute("aria-expanded") === "true") return;
          if (dirty) {
            page.querySelector(".workspace-paragraph-form textarea")?.focus();
            return;
          }
          closeEditor?.();
          closeEditor = editParagraph(row, edit, paragraph.dataset.editLine, container.dataset.revision);
        });
        actions.append(edit);
      }
      row.after(discussion.panel);
      discussion.panel.classList.add("workspace-inline-discussion");
      controls.set(paragraph, { row, button, excerptButton, discussion, number });
    });

    if (location.hash.startsWith("#text-paragraph-")) {
      document.getElementById(location.hash.slice(1))?.scrollIntoView();
    }
    if (controls.size) {
      loadComments().then((items) => {
        for (const { discussion } of controls.values()) discussion.refresh(items);
      }).catch(() => { comments = undefined; });
    }

    document.addEventListener("selectionchange", () => {
      if (active) {
        active.row.classList.remove("workspace-text-selected");
        active.excerptButton.hidden = true;
        active.button.setAttribute("aria-label", `Comment on paragraph ${active.number}`);
        active.button.title = "Comment on this paragraph";
        active = null;
      }
      selected = null;
      const selection = document.getSelection();
      if (!selection || selection.isCollapsed || !selection.rangeCount) return;
      const range = selection.getRangeAt(0);
      const element = range.startContainer.nodeType === Node.ELEMENT_NODE
        ? range.startContainer : range.startContainer.parentElement;
      const paragraph = element?.closest("p");
      const control = controls.get(paragraph);
      if (!control || !paragraph.contains(range.endContainer) || !range.toString().trim()) return;
      selected = { paragraph, range: range.cloneRange() };
      active = control;
      control.row.classList.add("workspace-text-selected");
      control.excerptButton.hidden = false;
      control.button.setAttribute("aria-label", "Comment on the selected text");
      control.button.title = "Comment on the selected text";
    });
  }

  function editParagraph(row, trigger, line, revision) {
    const path = `/text/${page.dataset.editable}/paragraph/${line}`;
    const form = make("form", undefined, "workspace-panel workspace-paragraph-form");
    const label = make("label", "Paragraph text");
    const input = make("textarea");
    input.required = true;
    input.maxLength = 1_000_000;
    label.append(input);
    const submit = make("button", "Save as new version");
    const retry = make("button", "Retry");
    const cancel = make("button", "Cancel");
    retry.type = cancel.type = "button";
    const actions = make("div", undefined, "workspace-form-actions");
    actions.append(submit, retry, cancel);
    const note = make("p", "", "workspace-save-note");
    note.hidden = true;
    const status = make("p", "", "workspace-status");
    status.setAttribute("role", "status");
    form.append(label, note, actions, status);
    row.after(form);
    trigger.setAttribute("aria-expanded", "true");
    let initial;

    const close = () => {
      form.remove();
      dirty = false;
      trigger.setAttribute("aria-expanded", "false");
    };
    cancel.addEventListener("click", () => {
      close();
      trigger.focus();
    });
    async function load() {
      label.hidden = submit.hidden = retry.hidden = true;
      status.textContent = "Loading the paragraph…";
      try {
        const result = await request(`${path}?revision=${revision}${langQuery ? "&" + langQuery : ""}`);
        initial = result.text;
        input.value = initial;
        const consequence = {
          approved: " The words change, so the owner's approval no longer covers the text until it is approved again.",
          stale: " The current text is not covered by an owner approval.",
          missing: " The text is not approved yet.",
        }[result.approval] || "";
        const renew = (result.renew || []).length
          ? ` After saving, renew: ${result.renew.join("; ")}.`
          : "";
        note.textContent = `Saving writes ${result.next_version} and makes it the current text; ${result.path} stays as it is.${consequence}${renew}`;
        note.hidden = false;
        input.rows = Math.max(3, Math.min(7, Math.ceil(initial.length / 80)));
        label.hidden = submit.hidden = false;
        submit.disabled = true;
        status.textContent = "";
        if (form.isConnected) input.focus();
      } catch (error) {
        status.textContent = error.message;
        retry.hidden = false;
      }
    }
    retry.addEventListener("click", load);
    input.addEventListener("input", () => {
      dirty = input.value !== initial;
      submit.disabled = !dirty || !input.value.trim();
    });
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (!dirty || submit.disabled) return;
      submit.disabled = cancel.disabled = true;
      input.readOnly = true;
      status.textContent = "Saving…";
      try {
        const saved = await request(langQuery ? `${path}?${langQuery}` : path, "PUT", { expected_revision: revision, text: input.value });
        dirty = false;
        const destination = saved.url + "#" + row.id;
        if (location.pathname + location.search === saved.url) {
          history.replaceState(null, "", destination);
          location.reload();
        } else {
          location.assign(destination);
        }
      } catch (error) {
        status.textContent = error.message;
        submit.disabled = cancel.disabled = false;
        input.readOnly = false;
      }
    });
    load();
    return close;
  }

  function enableTitleEdit(heading) {
    const title = heading.textContent;
    const header = make("div", undefined, "workspace-book-title");
    const trigger = make("button", "✎", "workspace-inline-button workspace-title-edit");
    trigger.type = "button";
    trigger.title = "Edit title";
    trigger.setAttribute("aria-label", "Edit the catalog title");
    heading.before(header);
    header.append(heading, trigger);

    const form = make("form", undefined, "workspace-panel workspace-title-form");
    const label = make("label", "Catalog title (project.json)");
    const hint = make("p", "The built edition takes its title from the manuscript's first # heading; edit that in the manuscript.", "workspace-save-note");
    const input = make("input");
    input.required = true;
    input.maxLength = 200;
    label.append(input);
    const submit = make("button", "Save");
    const cancel = make("button", "Cancel");
    cancel.type = "button";
    const actions = make("div", undefined, "workspace-form-actions");
    actions.append(submit, cancel);
    const status = make("p", "", "workspace-status");
    status.setAttribute("role", "status");
    form.append(label, hint, actions, status);
    header.after(form);
    form.hidden = true;

    trigger.addEventListener("click", () => {
      input.value = title;
      status.textContent = "";
      submit.disabled = true;
      header.hidden = true;
      form.hidden = false;
      input.focus();
      input.select();
    });
    function close() {
      dirty = false;
      form.hidden = true;
      header.hidden = false;
      trigger.focus();
    }
    cancel.addEventListener("click", close);
    form.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && !cancel.disabled) close();
    });
    input.addEventListener("input", () => {
      const proposed = input.value.trim();
      dirty = proposed !== title;
      submit.disabled = !dirty || !proposed;
    });
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (submit.disabled) return;
      submit.disabled = cancel.disabled = true;
      input.readOnly = true;
      status.textContent = "Saving…";
      try {
        await request("/title", "PUT", { expected_title: title, title: input.value });
        dirty = false;
        location.reload();
      } catch (error) {
        status.textContent = error.message;
        submit.disabled = cancel.disabled = false;
        input.readOnly = false;
      }
    });
  }

  const tools = make("section", undefined, "workspace-tools");
  tools.id = "workspace-tools";
  const heading = page.querySelector("h1");
  const text = page.querySelector(".project-document, .edition-reading");
  if (text) {
    inlineFeedback(text);
    loadComments().then((items) => {
      if (items.some((entry) => entry.artifact === artifact && entry.scene == null && !entry.anchor))
        text.after(feedback("Comments on the whole section").panel);
    }).catch(() => { comments = undefined; });
  } else {
    tools.append(feedback(artifact === "project.json" ? "Book comments" : "Section comments").panel);
    if (heading) heading.after(tools);
    else page.prepend(tools);
    if (artifact === "project.json" && heading) enableTitleEdit(heading);
  }

  for (const figure of page.querySelectorAll("figure[data-scene]")) {
    figure.append(feedback("Scene comments", { scene: figure.dataset.scene }).panel);
  }
  window.addEventListener("beforeunload", (event) => {
    if (!dirty) return;
    event.preventDefault();
    event.returnValue = "";
  });
})();
