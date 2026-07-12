const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

function dismissToast(toast) {
  if (!toast || reducedMotion.matches) {
    toast?.remove();
    return;
  }
  const animation = toast.animate(
    [
      { opacity: 1, transform: "translateY(0) scale(1)" },
      { opacity: 0, transform: "translateY(6px) scale(0.98)" },
    ],
    { duration: 140, easing: "cubic-bezier(0.22, 1, 0.36, 1)", fill: "forwards" },
  );
  animation.finished.then(() => toast.remove()).catch(() => toast.remove());
}

function setButtonLoading(button, label) {
  if (!button) return;
  button.disabled = true;
  button.classList.add("is-loading");
  button.replaceChildren();
  const spinner = document.createElement("span");
  spinner.className = "button-spinner";
  spinner.setAttribute("aria-hidden", "true");
  button.append(spinner, document.createTextNode(label));
}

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
    button.addEventListener("click", () => dismissToast(button.closest(".toast")));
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
      setButtonLoading(button, "Starting...");
      form.setAttribute("aria-busy", "true");
    });
  });

  document.querySelectorAll("[data-chat-form]").forEach((form) => {
    form.addEventListener("submit", () => {
      setButtonLoading(form.querySelector('button[type="submit"]'), "");
      form.setAttribute("aria-busy", "true");
    });
  });

  document.querySelectorAll("[data-chat-prompt]").forEach((button) => {
    button.addEventListener("click", () => {
      const input = document.querySelector("#chat-input");
      if (!input) return;
      input.value = button.getAttribute("data-chat-prompt") || "";
      input.dispatchEvent(new Event("input"));
      input.focus();
    });
  });

  const chatThread = document.querySelector(".chat-thread");
  if (chatThread) chatThread.scrollTop = chatThread.scrollHeight;

  const chatInput = document.querySelector("#chat-input");
  chatInput?.addEventListener("input", () => {
    chatInput.style.height = "auto";
    chatInput.style.height = `${Math.min(chatInput.scrollHeight, 140)}px`;
  });
  chatInput?.addEventListener("keydown", (event) => {
    if (event.key !== "Enter" || event.shiftKey || event.isComposing) return;
    event.preventDefault();
    if (chatInput.value.trim()) chatInput.form?.requestSubmit();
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
  close.addEventListener("click", () => dismissToast(toast));
  toast.append(text, close);
  region.replaceChildren(toast);
  window.setTimeout(() => dismissToast(toast), 5000);
}
