(function () {
  let lastFocused = null;

  function focusables(root) {
    return Array.from(
      root.querySelectorAll(
        'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
      )
    ).filter((el) => el.getClientRects().length > 0);
  }

  function isFocusable(element) {
    return element && element !== document.body && element.getClientRects().length > 0;
  }

  function open(modal, trigger) {
    if (!modal) return;
    lastFocused = isFocusable(trigger) ? trigger : document.activeElement;
    modal.classList.remove("hidden");
    const target = focusables(modal)[0] || modal;
    if (target !== modal) modal.setAttribute("tabindex", "-1");
    target.focus();
  }

  function close(modal) {
    if (!modal || modal.classList.contains("hidden")) return;
    modal.classList.add("hidden");
    if (isFocusable(lastFocused)) lastFocused.focus();
    lastFocused = null;
  }

  document.addEventListener("keydown", (event) => {
    const modal = document.querySelector(".modal:not(.hidden)");
    if (!modal) return;

    if (event.key === "Escape") {
      event.preventDefault();
      close(modal);
      return;
    }

    if (event.key !== "Tab") return;
    const list = focusables(modal);
    if (list.length === 0) {
      event.preventDefault();
      modal.focus();
      return;
    }
    const first = list[0];
    const last = list[list.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  });

  window.GuiaModal = { open, close };
})();