(() => {
  "use strict";

  const onReady = (fn) => {
    if (document.readyState !== "loading") fn();
    else document.addEventListener("DOMContentLoaded", fn);
  };

  onReady(() => {
    /* Mobile navigation -------------------------------------------------- */
    const navToggle = document.querySelector("[data-nav-toggle]");
    const navMenu = document.querySelector("[data-nav-menu]");
    if (navToggle && navMenu) {
      const setOpen = (open) => {
        navMenu.classList.toggle("hidden", !open);
        navToggle.setAttribute("aria-expanded", String(open));
      };
      navToggle.addEventListener("click", () => {
        setOpen(navMenu.classList.contains("hidden"));
      });
      navMenu.querySelectorAll("a").forEach((link) => {
        link.addEventListener("click", () => setOpen(false));
      });
      document.addEventListener("keydown", (event) => {
        if (event.key === "Escape") setOpen(false);
      });
    }

    /* Privacy dialog ----------------------------------------------------- */
    const privacyDialog = document.getElementById("privacy-dialog");
    if (privacyDialog && typeof privacyDialog.showModal === "function") {
      document.querySelectorAll("[data-open-privacy]").forEach((button) => {
        button.addEventListener("click", (event) => {
          event.preventDefault();
          privacyDialog.showModal();
        });
      });
      privacyDialog.querySelectorAll("[data-close-privacy]").forEach((button) => {
        button.addEventListener("click", () => privacyDialog.close());
      });
      privacyDialog.addEventListener("click", (event) => {
        if (event.target === privacyDialog) privacyDialog.close();
      });
    }

    /* Photo picker feedback ---------------------------------------------- */
    const photoInput = document.querySelector("[data-photo-input]");
    const photoSummary = document.querySelector("[data-photo-summary]");
    if (photoInput && photoSummary) {
      photoInput.addEventListener("change", () => {
        const files = Array.from(photoInput.files || []);
        if (!files.length) {
          photoSummary.textContent = "";
          return;
        }
        const names = files.map((file) => file.name).join(", ");
        photoSummary.textContent =
          `${files.length} foto${files.length === 1 ? "" : "'s"} geselecteerd: ${names}`;
      });
    }

    /* Prevent double submits --------------------------------------------- */
    document.querySelectorAll("form[data-loading-form]").forEach((form) => {
      form.addEventListener("submit", () => {
        const button = form.querySelector("[data-submit-button]");
        if (!button) return;
        button.disabled = true;
        const label = button.getAttribute("data-loading-text");
        if (label) button.textContent = label;
      });
    });
    window.addEventListener("pageshow", () => {
      document.querySelectorAll("form[data-loading-form] [data-submit-button]").forEach((button) => {
        button.disabled = false;
        const original = button.getAttribute("data-original-text");
        if (original) button.textContent = original;
      });
    });

    /* Hide the mobile CTA bar while the quote form is on screen ----------- */
    const quoteSection = document.getElementById("offerte");
    const mobileCta = document.querySelector("[data-mobile-cta]");
    if (quoteSection && mobileCta && "IntersectionObserver" in window) {
      const observer = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            const hidden = entry.isIntersecting;
            mobileCta.classList.toggle("translate-y-full", hidden);
            mobileCta.classList.toggle("opacity-0", hidden);
            mobileCta.classList.toggle("pointer-events-none", hidden);
          });
        },
        { threshold: 0.08 }
      );
      observer.observe(quoteSection);
    }

    /* Subtle header elevation on scroll ---------------------------------- */
    const header = document.querySelector("[data-site-header]");
    if (header) {
      const updateHeader = () => {
        header.classList.toggle("shadow-[0_8px_30px_-18px_rgba(15,23,42,0.35)]", window.scrollY > 8);
      };
      updateHeader();
      window.addEventListener("scroll", updateHeader, { passive: true });
    }
  });
})();
