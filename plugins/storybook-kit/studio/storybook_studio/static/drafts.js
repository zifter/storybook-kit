// Unsaved comment drafts are kept in this browser (localStorage) per book and target,
// so navigating away, reloading or a failed save never loses typed text.
window.StudioDrafts = (() => {
  const prefix = "studio:draft:";
  const read = (key) => {
    try {
      return localStorage.getItem(prefix + key) || "";
    } catch {
      return "";
    }
  };
  const write = (key, value) => {
    try {
      if (value.trim()) localStorage.setItem(prefix + key, value);
      else localStorage.removeItem(prefix + key);
    } catch {
      // Drafts stay in the page only.
    }
  };
  return {
    // Restore a draft into `field`, keep it stored while typing, and clear the
    // validation message in `status` once the text is corrected.
    attach(field, key, status) {
      field.dataset.draftKey = key;
      const saved = read(key);
      if (saved && !field.value) field.value = saved;
      if (saved && status) status.textContent = "Unsaved draft restored.";
      field.addEventListener("input", () => {
        write(key, field.value);
        if (status && status.dataset.validation) {
          status.textContent = "";
          delete status.dataset.validation;
        }
      });
    },
    clear(field) {
      write(field.dataset.draftKey, "");
    },
    invalid(status, message) {
      status.textContent = message;
      status.dataset.validation = "true";
    },
  };
})();
