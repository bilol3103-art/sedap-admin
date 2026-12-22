export function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function clearFormErrors(form) {
  form.querySelectorAll(".field-error").forEach((el) => el.remove());
  form.querySelectorAll(".error").forEach((el) => el.classList.remove("error"));
}

export function applyFormErrors(form, fields = {}) {
  clearFormErrors(form);
  Object.entries(fields).forEach(([key, msg]) => {
    const input = form.querySelector(`[name="${key}"]`);
    if (input) {
      input.classList.add("error");
      const err = document.createElement("div");
      err.className = "field-error";
      err.textContent = msg;
      input.closest(".field")?.appendChild(err);
    }
  });
}

export function initials(name) {
  return String(name || "U")
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase() || "")
    .join("");
}
