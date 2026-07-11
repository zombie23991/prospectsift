document.addEventListener("DOMContentLoaded", () => {
  if (window.lucide) window.lucide.createIcons();

  const sidebar = document.querySelector(".sidebar");
  const openButton = document.querySelector("[data-drawer-open]");
  const closeButtons = document.querySelectorAll("[data-drawer-close]");
  const backdrop = document.querySelector(".drawer-backdrop");
  let previousFocus = null;

  const closeDrawer = () => {
    if (!sidebar) return;
    sidebar.classList.remove("is-open");
    backdrop?.setAttribute("hidden", "");
    openButton?.setAttribute("aria-expanded", "false");
    previousFocus?.focus();
  };
  openButton?.addEventListener("click", () => {
    previousFocus = document.activeElement;
    sidebar?.classList.add("is-open");
    backdrop?.removeAttribute("hidden");
    openButton.setAttribute("aria-expanded", "true");
    sidebar?.querySelector("a, button")?.focus();
  });
  closeButtons.forEach((button) => button.addEventListener("click", closeDrawer));

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && sidebar?.classList.contains("is-open")) closeDrawer();
  });

  document.querySelectorAll("[data-toast-close]").forEach((button) => {
    button.addEventListener("click", () => button.closest(".toast")?.remove());
  });

  document.querySelectorAll("[data-row-href]").forEach((row) => {
    row.addEventListener("click", (event) => {
      if (event.target.closest("a, button, input, select, label")) return;
      window.location.assign(row.getAttribute("data-row-href"));
    });
  });

  document.querySelectorAll("[data-analysis-form]").forEach((form) => {
    form.addEventListener("submit", () => {
      const button = form.querySelector('button[type="submit"]');
      if (!button) return;
      button.disabled = true;
      button.textContent = "Starting...";
      form.setAttribute("aria-busy", "true");
    });
  });

  document.querySelectorAll("[data-chat-prompt]").forEach((button) => {
    button.addEventListener("click", () => {
      const input = document.querySelector("#chat-input");
      if (!input) return;
      input.value = button.getAttribute("data-chat-prompt") || "";
      input.focus();
    });
  });

  document.querySelectorAll("[data-analysis-tabs]").forEach((group) => {
    const tabs = Array.from(group.querySelectorAll("[data-analysis-tab]"));
    const panels = Array.from(group.querySelectorAll("[data-analysis-panel]"));

    const activateTab = (tab, moveFocus = false) => {
      const target = tab.getAttribute("data-analysis-tab");
      tabs.forEach((item) => {
        const active = item === tab;
        item.classList.toggle("is-active", active);
        item.setAttribute("aria-selected", active ? "true" : "false");
        item.setAttribute("tabindex", active ? "0" : "-1");
      });
      panels.forEach((panel) => {
        const active = panel.getAttribute("data-analysis-panel") === target;
        panel.hidden = !active;
        panel.classList.toggle("is-active", active);
      });
      if (moveFocus) tab.focus();
    };

    tabs.forEach((tab, index) => {
      tab.addEventListener("click", () => activateTab(tab));
      tab.addEventListener("keydown", (event) => {
        let nextIndex = null;
        if (event.key === "ArrowRight") nextIndex = (index + 1) % tabs.length;
        if (event.key === "ArrowLeft") nextIndex = (index - 1 + tabs.length) % tabs.length;
        if (event.key === "Home") nextIndex = 0;
        if (event.key === "End") nextIndex = tabs.length - 1;
        if (nextIndex === null) return;
        event.preventDefault();
        activateTab(tabs[nextIndex], true);
      });
    });

    const selected = tabs.find((tab) => tab.getAttribute("aria-selected") === "true") || tabs[0];
    if (selected) activateTab(selected);
  });

  document.querySelectorAll("[data-domain-file]").forEach((input) => {
    input.addEventListener("change", () => {
      const label = input.closest(".file-drop")?.querySelector("[data-file-name]");
      if (label) label.textContent = input.files?.[0]?.name || "Choose a TXT or CSV file";
    });
  });
});

function showToast(message, kind = "success") {
  const region = document.querySelector(".toast-region");
  if (!region) return;
  const toast = document.createElement("div");
  toast.className = `toast toast--${kind}`;
  toast.setAttribute("role", kind === "danger" ? "alert" : "status");
  const text = document.createElement("span");
  text.textContent = message;
  const close = document.createElement("button");
  close.className = "icon-button";
  close.type = "button";
  close.setAttribute("aria-label", "Dismiss notification");
  close.textContent = "x";
  close.addEventListener("click", () => toast.remove());
  toast.append(text, close);
  region.replaceChildren(toast);
  window.setTimeout(() => toast.remove(), 5000);
}
