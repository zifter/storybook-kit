const bookTree = document.querySelector(".book-tree");
const compact = matchMedia("(max-width: 700px)");
const branches = [...bookTree.querySelectorAll("details[data-branch]")];
const pageLink = bookTree.querySelector('[aria-current="page"]');
const preferenceKey = `studio:book-tree:${bookTree.dataset.book}`;

let choices = {};
try {
  choices = JSON.parse(localStorage.getItem(preferenceKey)) || {};
} catch {
  // The navigation remains usable without local storage.
}

for (const branch of branches) {
  const name = branch.dataset.branch;
  if (typeof choices[name] === "boolean" && !branch.contains(pageLink)) {
    branch.open = choices[name];
  }
  branch.addEventListener("toggle", () => {
    choices[name] = branch.open;
    try {
      localStorage.setItem(preferenceKey, JSON.stringify(choices));
    } catch {
      // The tree is still usable in this tab.
    }
  });
}

function syncTree() {
  bookTree.open = !compact.matches;
}

function markLocation() {
  for (const link of bookTree.querySelectorAll('[aria-current="location"]')) {
    link.removeAttribute("aria-current");
  }
  const link = [...bookTree.querySelectorAll("a[href*='#']")].find((item) => {
    return item.pathname === location.pathname && item.hash === location.hash;
  });
  if (link) {
    pageLink?.removeAttribute("aria-current");
    link.setAttribute("aria-current", "location");
    link.closest("details[data-branch]").open = true;
  } else {
    pageLink?.setAttribute("aria-current", "page");
  }
}

compact.addEventListener("change", syncTree);
window.addEventListener("hashchange", markLocation);
bookTree.addEventListener("click", (event) => {
  const link = event.target.closest("a[href*='#']");
  if (!link || link.pathname !== location.pathname || !compact.matches) return;
  if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  const target = document.getElementById(link.hash.slice(1));
  if (target) {
    bookTree.open = false;
    target.tabIndex = -1;
    target.focus({ preventScroll: true });
  }
});
syncTree();
markLocation();

// Sticky language: language pages remember their language for this book; other pages
// (art book, cast, render variants) add it to the links of the views that have one.
const bookContent = document.querySelector("#book-content");
const languageKey = `studio:language:${bookTree.dataset.book}`;
if (bookContent?.hasAttribute("data-language-page")) {
  try {
    localStorage.setItem(languageKey, bookContent.dataset.lang || "");
  } catch {
    // Links keep their own language.
  }
} else {
  let remembered = "";
  try {
    remembered = localStorage.getItem(languageKey) || "";
  } catch {
    remembered = "";
  }
  if (remembered) {
    for (const link of document.querySelectorAll("a[data-lang-aware]")) {
      const url = new URL(link.href);
      if (!url.searchParams.has("lang")) {
        url.searchParams.set("lang", remembered);
        link.href = url.pathname + url.search + url.hash;
      }
    }
  }
}

// Sticky scene: links marked data-keep-scene carry the scene in view (#scene-S07), and
// a page opened with #scene-S07 scrolls to that scene in the manuscript or the edition.
function sceneAnchors() {
  const anchors = [];
  for (const section of document.querySelectorAll('[id^="edition-S"]')) {
    const match = /^edition-(S[0-9]+)$/.exec(section.id);
    if (match) {
      section.dataset.sceneAnchor = match[1];
      anchors.push(section);
    }
  }
  for (const heading of document.querySelectorAll(".project-document h2, .project-document h3")) {
    const match = /^\s*(S[0-9]+)\b/.exec(heading.textContent);
    if (match) {
      heading.dataset.sceneAnchor = match[1];
      anchors.push(heading);
    }
  }
  return anchors.sort((a, b) =>
    a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1,
  );
}

const anchors = sceneAnchors();

function sceneInView() {
  let current = null;
  for (const anchor of anchors) {
    if (anchor.getBoundingClientRect().top <= innerHeight * 0.35) current = anchor;
    else break;
  }
  return current?.dataset.sceneAnchor || null;
}

document.addEventListener("click", (event) => {
  const link = event.target.closest("a[data-keep-scene]");
  if (!link) return;
  const scene = sceneInView();
  if (scene) link.hash = `scene-${scene}`;
});

// After every deferred script ran: the workspace script changes the layout of the text.
if (location.hash.startsWith("#scene-")) history.scrollRestoration = "manual";
document.addEventListener("DOMContentLoaded", () => {
  if (!location.hash.startsWith("#scene-") || document.getElementById(location.hash.slice(1))) return;
  const scene = location.hash.slice("#scene-".length);
  const target = anchors.find((anchor) => anchor.dataset.sceneAnchor === scene);
  if (target) {
    target.style.scrollMarginTop = "4rem"; // below the sticky language bar
    target.scrollIntoView();
    target.tabIndex = -1;
    target.focus({ preventScroll: true });
  }
});
