const listeners = [];

export function getCurrentRoute() {
  const raw = window.location.hash.replace(/^#\/?/, "").trim();
  return raw || "dashboard";
}

export function navigate(route) {
  window.location.hash = `#/${route}`;
}

export function onRouteChange(cb) {
  listeners.push(cb);
  window.addEventListener("hashchange", () => cb(getCurrentRoute()));
}
