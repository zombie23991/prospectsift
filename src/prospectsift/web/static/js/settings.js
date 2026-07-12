document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-check-provider]").forEach((button) => {
    button.addEventListener("click", async () => {
      const providerId = button.getAttribute("data-check-provider");
      const original = button.textContent;
      button.disabled = true;
      button.classList.add("is-loading");
      button.textContent = "Checking…";
      try {
        const response = await fetch(`/api/providers/${providerId}/check`, { method: "POST" });
        const result = await response.json();
        if (!response.ok) throw new Error(result.detail || "Connection check failed.");
        showToast(
          `${result.status}: ${result.message}`,
          result.status === "Connected" ? "success" : "danger",
        );
      } catch (error) {
        showToast(error.message || "Connection check failed.", "danger");
      } finally {
        button.disabled = false;
        button.classList.remove("is-loading");
        button.textContent = original;
      }
    });
  });
});
