const STORAGE_KEY = "sedap_theme";

export function getTheme() {
  return document.documentElement.dataset.theme || "light";
}

export function applyTheme(theme) {
  const resolved = theme === "dark" ? "dark" : "light";
  document.documentElement.dataset.theme = resolved;
  try {
    localStorage.setItem(STORAGE_KEY, resolved);
  } catch {
    // Ignore storage errors
  }
  return resolved;
}

export function initTheme() {
  let saved = null;
  try {
    saved = localStorage.getItem(STORAGE_KEY);
  } catch {
    saved = null;
  }
  if (saved === "dark" || saved === "light") {
    return applyTheme(saved);
  }
  const prefersDark = window.matchMedia?.("(prefers-color-scheme: dark)").matches;
  return applyTheme(prefersDark ? "dark" : "light");
}

export function toggleTheme() {
  return applyTheme(getTheme() === "dark" ? "light" : "dark");
}
