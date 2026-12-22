import { fetchMe, logout } from "./features/auth/api.js";
import { renderAnalyticsPage } from "./pages/analytics-page.js";
import { renderCustomersPage } from "./pages/customers-page.js";
import { renderDashboardPage } from "./pages/dashboard-page.js";
import { renderFoodsPage } from "./pages/foods-page.js";
import { renderLoginPage } from "./pages/login-page.js";
import { renderOrdersPage } from "./pages/orders-page.js";
import { renderReviewsPage } from "./pages/reviews-page.js";
import { renderWalletPage } from "./pages/wallet-page.js";
import { onUnauthorized } from "./shared/api-client.js";
import { renderAppShell } from "./shared/layout.js";
import { getCurrentRoute, navigate, onRouteChange } from "./shared/router.js";
import { initTheme } from "./shared/theme.js";
import { showToast } from "./shared/toast.js";

const appRoot = document.getElementById("app");
let currentUser = null;
let pendingSearch = "";

const ROUTES = {
  dashboard: renderDashboardPage,
  orders: renderOrdersPage,
  foods: renderFoodsPage,
  customers: renderCustomersPage,
  analytics: renderAnalyticsPage,
  reviews: renderReviewsPage,
  wallet: renderWalletPage,
};

async function renderCurrentView() {
  if (!currentUser) {
    renderLoginPage(appRoot, {
      onSuccess(user) {
        currentUser = user;
        renderCurrentView();
      },
    });
    return;
  }

  const route = getCurrentRoute();
  const activeRoute = ROUTES[route] ? route : "dashboard";

  const contentEl = renderAppShell(appRoot, {
    user: currentUser,
    activeRoute,
    onNavigate(target) {
      pendingSearch = "";
      navigate(target);
    },
    async onLogout() {
      try {
        await logout();
      } catch {
        // Ignore network errors on logout
      }
      currentUser = null;
      renderCurrentView();
      showToast("Tizimdan chiqildi");
    },
    onGlobalSearch(term) {
      pendingSearch = term;
      if (getCurrentRoute() === "orders") {
        renderOrdersPage(contentEl, { user: currentUser, initialSearch: pendingSearch });
      } else {
        navigate("orders");
      }
    },
  });

  const searchToUse = pendingSearch;
  pendingSearch = "";
  await ROUTES[activeRoute](contentEl, { user: currentUser, initialSearch: searchToUse });
}

async function bootstrap() {
  initTheme();
  onUnauthorized(() => {
    currentUser = null;
    renderCurrentView();
  });

  try {
    const { user } = await fetchMe();
    currentUser = user;
  } catch {
    currentUser = null;
  }

  onRouteChange(() => {
    if (currentUser) renderCurrentView();
  });

  await renderCurrentView();
}

bootstrap();
