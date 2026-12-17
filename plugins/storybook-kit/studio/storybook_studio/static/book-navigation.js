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
