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

function hideIntakeLauncher() {
  const widgetRoot = document.querySelector("#intake-widget-host")?.shadowRoot;
  if (!widgetRoot) return false;
  if (widgetRoot.querySelector("[data-prospectsift-hide-launcher]")) return true;
  const style = document.createElement("style");
  style.setAttribute("data-prospectsift-hide-launcher", "");
  style.textContent = ".w-launcher-wrap { display: none !important; }";
  widgetRoot.append(style);
  return true;
}

function loadIntakeWidget() {
  const data = document.body.dataset;
  if (!data.intakeWorkspaceKey || !data.intakeEmbedSlug) return false;
  if (window.IntakeWidget || document.querySelector("#intake-widget-script")) return true;
  window.intakeSettings = {
    workspaceKey: data.intakeWorkspaceKey,
    embedSlug: data.intakeEmbedSlug,
    apiBaseUrl: data.intakeApiBaseUrl,
    userContext: {
      user_id: data.intakeUserId,
      email: data.intakeUserEmail,
      name: data.intakeUserName,
      company: data.intakeCompany,
      avatar_url: data.intakeAvatarUrl,
    },
  };
  const script = document.createElement("script");
  script.id = "intake-widget-script";
  script.src = "https://app.intake.es/intake-widget.js";
  script.async = true;
  script.addEventListener("error", () => script.remove());
  document.body.append(script);
  return true;
}

document.addEventListener("DOMContentLoaded", () => {
  if (window.lucide) window.lucide.createIcons();

  if (!hideIntakeLauncher()) {
    const widgetObserver = new MutationObserver(() => {
      if (hideIntakeLauncher()) widgetObserver.disconnect();
    });
    widgetObserver.observe(document.body, { childList: true });
    window.setTimeout(() => widgetObserver.disconnect(), 30000);
  }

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

  document.querySelectorAll("[data-intake-support]").forEach((button) => {
    button.addEventListener("click", () => {
      const startedAt = Date.now();
      button.disabled = true;
      button.setAttribute("aria-busy", "true");
      loadIntakeWidget();

      const openSupport = () => {
        if (window.IntakeWidget && typeof window.IntakeWidget.open === "function") {
          hideIntakeLauncher();
          window.IntakeWidget.open();
          button.disabled = false;
          button.removeAttribute("aria-busy");
          if (sidebar?.classList.contains("is-open")) closeDrawer();
          return;
        }
        if (Date.now() - startedAt < 5000) {
          window.setTimeout(openSupport, 150);
          return;
        }
        button.disabled = false;
        button.removeAttribute("aria-busy");
        showToast("Support could not load. Check your connection and try again.", "danger");
      };

      openSupport();
    });
  });

  const actionDrawer = document.querySelector(".action-drawer");
  const actionBackdrop = document.querySelector(".action-drawer-backdrop");
  const actionOpen = document.querySelector("[data-action-drawer-open]");
  const actionClose = document.querySelectorAll("[data-action-drawer-close]");
  let actionPreviousFocus = null;
  const closeActionDrawer = () => {
    if (!actionDrawer) return;
    actionDrawer.classList.remove("is-open");
    actionDrawer.setAttribute("aria-hidden", "true");
    actionDrawer.inert = true;
    actionBackdrop?.setAttribute("hidden", "");
    actionOpen?.setAttribute("aria-expanded", "false");
    document.documentElement.classList.remove("has-overlay");
    actionPreviousFocus?.focus();
  };
  actionOpen?.addEventListener("click", () => {
    actionPreviousFocus = document.activeElement;
    actionDrawer?.classList.add("is-open");
    actionDrawer?.setAttribute("aria-hidden", "false");
    if (actionDrawer) actionDrawer.inert = false;
    actionBackdrop?.removeAttribute("hidden");
    actionOpen.setAttribute("aria-expanded", "true");
    document.documentElement.classList.add("has-overlay");
    actionDrawer?.querySelector("input, a, button")?.focus();
  });
  actionClose.forEach((button) => button.addEventListener("click", closeActionDrawer));

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      if (actionDrawer?.classList.contains("is-open")) closeActionDrawer();
      else if (sidebar?.classList.contains("is-open")) closeDrawer();
      return;
    }
    if (event.key !== "Tab" || !actionDrawer?.classList.contains("is-open")) return;
    const focusable = [...actionDrawer.querySelectorAll("a, button, input, select")].filter(
      (element) => !element.hidden && !element.disabled,
    );
    if (!focusable.length) return;
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  });

  document.querySelectorAll("[data-toast-close]").forEach((button) => {
    button.addEventListener("click", () => dismissToast(button.closest(".toast")));
  });

  document.querySelectorAll("[data-auto-submit]").forEach((control) => {
    control.addEventListener("change", () => control.form?.requestSubmit());
  });

  document.querySelectorAll("[data-row-href]").forEach((row) => {
    row.addEventListener("click", (event) => {
      if (event.target.closest("a, button, input, select, label")) return;
      window.location.assign(row.getAttribute("data-row-href"));
    });
  });

  const recordTabs = [...document.querySelectorAll("[data-record-tab]")];
  const recordPanels = [...document.querySelectorAll("[data-record-panel]")];
  const activateRecordTab = (name, moveFocus = false) => {
    const selectedTab = recordTabs.find((tab) => tab.getAttribute("data-record-tab") === name);
    if (!selectedTab) return;
    recordTabs.forEach((tab) => {
      const active = tab === selectedTab;
      tab.classList.toggle("is-active", active);
      tab.setAttribute("aria-selected", String(active));
      tab.tabIndex = active ? 0 : -1;
    });
    recordPanels.forEach((panel) => {
      panel.hidden = panel.getAttribute("data-record-panel") !== name;
    });
    if (moveFocus) selectedTab.focus();
    window.history.replaceState(null, "", `#${name}`);
  };
  recordTabs.forEach((tab, index) => {
    tab.addEventListener("click", () => activateRecordTab(tab.getAttribute("data-record-tab")));
    tab.addEventListener("keydown", (event) => {
      if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
      event.preventDefault();
      let nextIndex = index;
      if (event.key === "ArrowLeft") nextIndex = (index - 1 + recordTabs.length) % recordTabs.length;
      if (event.key === "ArrowRight") nextIndex = (index + 1) % recordTabs.length;
      if (event.key === "Home") nextIndex = 0;
      if (event.key === "End") nextIndex = recordTabs.length - 1;
      activateRecordTab(recordTabs[nextIndex].getAttribute("data-record-tab"), true);
    });
  });
  if (recordTabs.length) activateRecordTab(window.location.hash.slice(1) || "overview");

  document.querySelectorAll("[data-analysis-form]").forEach((form) => {
    form.addEventListener("submit", () => {
      setButtonLoading(form.querySelector('button[type="submit"]'), "Starting...");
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
  document.querySelectorAll("[data-discovery-prompt]").forEach((button) => {
    button.addEventListener("click", () => {
      const input = document.querySelector("#discovery-query");
      if (!input) return;
      input.value = button.getAttribute("data-discovery-prompt") || "";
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

  const leadPickerSearch = document.querySelector("[data-lead-picker-search]");
  leadPickerSearch?.addEventListener("input", () => {
    const query = leadPickerSearch.value.trim().toLowerCase();
    document.querySelectorAll("[data-lead-picker-item]").forEach((item) => {
      item.hidden = !item.getAttribute("data-lead-picker-item").toLowerCase().includes(query);
    });
  });

  const commandFilter = document.querySelector("[data-command-filter]");
  commandFilter?.addEventListener("input", () => {
    const query = commandFilter.value.trim().toLowerCase();
    document.querySelectorAll("[data-command-item]").forEach((item) => {
      item.hidden = !item.textContent.toLowerCase().includes(query);
    });
  });
  document.querySelector("[data-focus-prospect-search]")?.addEventListener("click", () => {
    closeActionDrawer();
    document.querySelector("#prospect-search")?.focus();
  });

  const selectedProspects = () => [...document.querySelectorAll("[data-select-prospect]:checked")];
  const selectionToolbar = document.querySelector("[data-selection-toolbar]");
  const selectionCount = document.querySelector("[data-selection-count]");
  const selectAll = document.querySelector("[data-select-all]");
  const prospectChecks = [...document.querySelectorAll("[data-select-prospect]")];
  const updateSelection = () => {
    const selected = selectedProspects();
    if (selectionToolbar) selectionToolbar.hidden = selected.length === 0;
    if (selectionCount) selectionCount.textContent = String(selected.length);
    prospectChecks.forEach((checkbox) => {
      checkbox.closest("[data-prospect-row]")?.classList.toggle("is-selected", checkbox.checked);
    });
    if (selectAll) {
      selectAll.checked = prospectChecks.length > 0 && selected.length === prospectChecks.length;
      selectAll.indeterminate = selected.length > 0 && selected.length < prospectChecks.length;
    }
  };
  selectAll?.addEventListener("change", () => {
    prospectChecks.forEach((checkbox) => {
      checkbox.checked = selectAll.checked;
    });
    updateSelection();
  });
  prospectChecks.forEach((checkbox) => checkbox.addEventListener("change", updateSelection));
  document.querySelector("[data-export-selected]")?.addEventListener("click", () => {
    const params = new URLSearchParams();
    selectedProspects().forEach((checkbox) => params.append("domains", checkbox.value));
    window.location.assign(`/prospects/export.csv?${params}`);
  });

  const deleteDialog = document.querySelector("[data-delete-dialog]");
  document.querySelector("[data-delete-selected]")?.addEventListener("click", () => {
    const selected = selectedProspects();
    const inputs = document.querySelector("[data-delete-inputs]");
    if (!selected.length || !inputs || !deleteDialog) return;
    inputs.replaceChildren(
      ...selected.map((checkbox) => {
        const input = document.createElement("input");
        input.type = "hidden";
        input.name = "domains";
        input.value = checkbox.value;
        return input;
      }),
    );
    const count = deleteDialog.querySelector("[data-delete-count]");
    if (count) count.textContent = String(selected.length);
    deleteDialog.showModal();
  });
  document.querySelectorAll("[data-delete-cancel]").forEach((button) => {
    button.addEventListener("click", () => deleteDialog?.close());
  });

  const runDetail = document.querySelector("[data-run-detail]");
  if (runDetail) {
    const runId = runDetail.getAttribute("data-run-id");
    const initialResultCount = document.querySelectorAll("[data-run-results] .settings-row").length;
    const pollRun = async () => {
      try {
        const response = await fetch(`/api/runs/${runId}`);
        if (!response.ok) return;
        const run = await response.json();
        const progress = document.querySelector("[data-run-progress]");
        if (progress) progress.value = run.progress;
        const progressLabel = document.querySelector("[data-run-progress-label]");
        if (progressLabel) progressLabel.textContent = `${run.progress}%`;
        const status = document.querySelector("[data-run-property-status]");
        if (status) status.textContent = run.status;
        const completed = document.querySelector("[data-run-completed]");
        if (completed) completed.textContent = String(run.completed);
        const failed = document.querySelector("[data-run-failed]");
        if (failed) failed.textContent = String(run.failed);
        const summary = document.querySelector("[data-run-summary]");
        if (summary && run.status === "Discovering") summary.textContent = "Searching for company domains";
        if (summary && run.total > 0) summary.textContent = `${run.total} domains`;
        const terminal = ["Completed", "Partial", "Failed"].includes(run.status);
        if (run.result_domains.length !== initialResultCount || terminal) {
          window.location.reload();
          return;
        }
        window.setTimeout(pollRun, 1000);
      } catch (error) {
        window.setTimeout(pollRun, 2000);
      }
    };
    if (!runDetail.querySelector(".run-progress")?.hidden) window.setTimeout(pollRun, 500);
  }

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
