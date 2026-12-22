import { escapeHtml, initials } from "./dom.js";
import { icons } from "./icons.js";
import { getTheme, toggleTheme } from "./theme.js";

const NAV_GROUPS = [
  {
    label: "Asosiy",
    items: [
      { id: "dashboard", label: "Dashboard", icon: "home" },
      { id: "orders", label: "Buyurtmalar", icon: "orders" },
      { id: "foods", label: "Menyu (Taomlar)", icon: "foods" },
    ],
  },
  {
    label: "Mijoz va moliya",
    items: [
      { id: "customers", label: "Mijozlar", icon: "customers" },
      { id: "analytics", label: "Tahlil", icon: "analytics" },
      { id: "reviews", label: "Sharhlar", icon: "reviews" },
      { id: "wallet", label: "Hamyon", icon: "wallet" },
    ],
  },
  {
    label: "Rejadagi (v2)",
    items: [
      { id: "calendar", label: "Taqvim (Bron)", icon: "calendar", badge: "v2", disabled: true },
      { id: "chat", label: "Chat", icon: "chat", badge: "v2", disabled: true },
    ],
  },
];

export function renderAppShell(container, { user, activeRoute, onNavigate, onLogout, onGlobalSearch }) {
  const theme = getTheme();
  const roleLabel = user.role === "admin" ? "Administrator" : "Xodim (Staff)";

  container.innerHTML = `
    <div class="app-shell" id="app-shell">
      <div class="sidebar-backdrop" id="sidebar-backdrop"></div>
      <aside class="sidebar">
        <div class="sidebar-brand">
          <div class="sidebar-brand-title">Sedap<span class="sidebar-brand-dot">.</span></div>
          <div class="sidebar-brand-sub">Restoran Admin Dashboard</div>
        </div>
        <nav class="sidebar-nav">
          ${NAV_GROUPS.map(
            (group) => `
            <div class="sidebar-section-label">${escapeHtml(group.label)}</div>
            ${group.items
              .map(
                (item) => `
              <button
                type="button"
                class="nav-item ${activeRoute === item.id ? "active" : ""} ${item.disabled ? "disabled" : ""}"
                data-nav-route="${item.disabled ? "" : item.id}"
                ${item.disabled ? 'title="v2 versiyasida qo‘shiladi"' : ""}
              >
                ${icons[item.icon]}
                <span>${escapeHtml(item.label)}</span>
                ${item.badge ? `<span class="nav-item-badge">${escapeHtml(item.badge)}</span>` : ""}
              </button>
            `,
              )
              .join("")}
          `,
          ).join("")}
        </nav>
        <div class="sidebar-promo">
          <h4>Yangi buyurtma</h4>
          <p>Menyudan tezkor buyurtma qabul qiling</p>
          <button type="button" id="promo-orders-btn">Buyurtmalarga o‘tish</button>
        </div>
      </aside>

      <div class="app-main">
        <header class="topbar">
          <div class="topbar-left">
            <button type="button" class="mobile-menu-btn" id="mobile-menu-btn" aria-label="Menyu">
              ${icons.menu}
            </button>
            <form class="topbar-search" id="global-search-form">
              <input type="search" id="global-search-input" placeholder="Buyurtma, mijoz yoki taom qidirish..." />
              ${icons.search}
            </form>
          </div>
          <div class="topbar-right">
            <button type="button" class="icon-btn" id="theme-toggle-btn" title="Tema almashtirish">
              ${theme === "dark" ? icons.sun : icons.moon}
            </button>
            <button type="button" class="icon-btn" id="notif-btn" title="Buyurtmalar">
              ${icons.bell}
              <span class="icon-btn-dot"></span>
            </button>
            <div class="user-chip">
              <div class="user-chip-info">
                <div class="user-chip-name">${escapeHtml(user.name)}</div>
                <div class="user-chip-role">${escapeHtml(roleLabel)}</div>
              </div>
              <div class="avatar">${escapeHtml(initials(user.name))}</div>
            </div>
            <button type="button" class="icon-btn" id="logout-btn" title="Chiqish">
              ${icons.logout}
            </button>
          </div>
        </header>

        <main class="page-content" id="page-content"></main>
      </div>
    </div>
  `;

  const shell = container.querySelector("#app-shell");
  container.querySelector("#mobile-menu-btn")?.addEventListener("click", () => {
    shell.classList.toggle("sidebar-open");
  });
  container.querySelector("#sidebar-backdrop")?.addEventListener("click", () => {
    shell.classList.remove("sidebar-open");
  });

  container.querySelectorAll("[data-nav-route]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const route = btn.dataset.navRoute;
      if (!route) return;
      shell.classList.remove("sidebar-open");
      onNavigate(route);
    });
  });

  container.querySelector("#promo-orders-btn")?.addEventListener("click", () => onNavigate("orders"));
  container.querySelector("#notif-btn")?.addEventListener("click", () => onNavigate("orders"));

  const themeBtn = container.querySelector("#theme-toggle-btn");
  themeBtn?.addEventListener("click", () => {
    const next = toggleTheme();
    themeBtn.innerHTML = next === "dark" ? icons.sun : icons.moon;
  });

  container.querySelector("#logout-btn")?.addEventListener("click", onLogout);

  container.querySelector("#global-search-form")?.addEventListener("submit", (ev) => {
    ev.preventDefault();
    const val = container.querySelector("#global-search-input")?.value.trim() || "";
    if (onGlobalSearch && val) onGlobalSearch(val);
  });

  return container.querySelector("#page-content");
}
