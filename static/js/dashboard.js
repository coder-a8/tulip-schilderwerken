(() => {
  "use strict";

  const onReady = (fn) => {
    if (document.readyState !== "loading") fn();
    else document.addEventListener("DOMContentLoaded", fn);
  };

  onReady(() => {
    /* Sidebar on small screens ------------------------------------------- */
    const toggle = document.querySelector("[data-dashboard-toggle]");
    const sidebar = document.querySelector("[data-dashboard-sidebar]");
    const overlay = document.querySelector("[data-dashboard-overlay]");
    if (toggle && sidebar && overlay) {
      const setOpen = (open) => {
        sidebar.classList.toggle("-translate-x-full", !open);
        overlay.classList.toggle("hidden", !open);
        toggle.setAttribute("aria-expanded", String(open));
        document.body.classList.toggle("overflow-hidden", open);
      };
      toggle.addEventListener("click", () => {
        setOpen(sidebar.classList.contains("-translate-x-full"));
      });
      overlay.addEventListener("click", () => setOpen(false));
      document.addEventListener("keydown", (event) => {
        if (event.key === "Escape") setOpen(false);
      });
    }

    /* Confirm destructive actions ---------------------------------------- */
    document.querySelectorAll("form[data-confirm]").forEach((form) => {
      form.addEventListener("submit", (event) => {
        const message = form.getAttribute("data-confirm") || "Weet u het zeker?";
        if (!window.confirm(message)) event.preventDefault();
      });
    });

    /* Auto-dismiss flash messages ---------------------------------------- */
    document.querySelectorAll("[data-auto-dismiss]").forEach((element) => {
      window.setTimeout(() => {
        element.classList.add("opacity-0", "translate-y-1");
        window.setTimeout(() => element.remove(), 300);
      }, 6000);
    });

    /* Admin image previews ----------------------------------------------- */
    document.querySelectorAll("[data-image-input]").forEach((input) => {
      const label = document.querySelector(input.getAttribute("data-image-input"));
      if (!label) return;
      input.addEventListener("change", () => {
        const file = input.files && input.files[0];
        label.textContent = file ? file.name : "Geen bestand gekozen";
      });
    });
  });
})();
