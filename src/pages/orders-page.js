import { fetchCustomers } from "../features/customers/api.js";
import { fetchFoods } from "../features/foods/api.js";
import { fetchOrders, updateOrderStatus } from "../features/orders/api.js";
import { openCreateOrderModal, openOrderDetailsModal } from "../features/orders/order-modal.js";
import { escapeHtml } from "../shared/dom.js";
import { ORDER_TYPE_LABELS, STATUS_LABELS, formatDateTime, formatMoney } from "../shared/format.js";
import { icons } from "../shared/icons.js";
import { showToast } from "../shared/toast.js";

const STATUS_TABS = [
  { key: "all", label: "Barchasi" },
  { key: "pending", label: "Kutilmoqda" },
  { key: "preparing", label: "Tayyorlanmoqda" },
  { key: "delivered", label: "Yetkazildi" },
  { key: "cancelled", label: "Bekor qilingan" },
];

export async function renderOrdersPage(container, { initialSearch = "" } = {}) {
  let state = { status: "all", type: "all", search: initialSearch };

  const loadAndRender = async () => {
    try {
      const { orders } = await fetchOrders(state);
      const listHtml = orders.length
        ? `
          <div class="table-wrap">
            <table class="table">
              <thead>
                <tr>
                  <th>Buyurtma</th>
                  <th>Mijoz</th>
                  <th>Turi</th>
                  <th>Taomlar</th>
                  <th>Summa</th>
                  <th>Holat</th>
                  <th style="text-align:right;">Amallar</th>
                </tr>
              </thead>
              <tbody>
                ${orders
                  .map(
                    (o) => `
                  <tr>
                    <td>
                      <strong>${escapeHtml(o.orderCode)}</strong>
                      <div style="font-size:11.5px;color:var(--text-muted);">${escapeHtml(formatDateTime(o.createdAt))}</div>
                    </td>
                    <td>
                      <strong>${escapeHtml(o.customerName)}</strong>
                      <div style="font-size:11.5px;color:var(--text-muted);">${escapeHtml(o.customerPhone)}</div>
                    </td>
                    <td><span class="badge badge-plain">${escapeHtml(ORDER_TYPE_LABELS[o.orderType] || o.orderType)}</span></td>
                    <td>${o.itemsCount} ta</td>
                    <td><strong>${escapeHtml(formatMoney(o.totalAmount))}</strong></td>
                    <td><span class="badge badge-${escapeHtml(o.status)}">${escapeHtml(STATUS_LABELS[o.status] || o.status)}</span></td>
                    <td style="text-align:right;white-space:nowrap;">
                      ${o.status === "pending" ? `<button class="btn btn-secondary btn-sm" data-quick-status="${o.id}:preparing">Tayyorlash</button>` : ""}
                      ${o.status === "preparing" ? `<button class="btn btn-primary btn-sm" data-quick-status="${o.id}:delivered">Yetkazish</button>` : ""}
                      <button class="btn btn-ghost btn-sm" data-detail-order="${o.id}">Tafsilot</button>
                    </td>
                  </tr>
                `,
                  )
                  .join("")}
              </tbody>
            </table>
          </div>
        `
        : `<div class="empty-state">Hozircha bu filtr bo‘yicha buyurtma topilmadi.</div>`;

      container.innerHTML = `
        <div class="page-header">
          <div>
            <h1 class="page-title">Buyurtmalar</h1>
            <p class="page-subtitle">Jami ${orders.length} ta buyurtma · Holat o‘tishlari serverda nazorat qilinadi</p>
          </div>
          <div class="page-actions">
            <button type="button" class="btn btn-primary" id="new-order-btn">${icons.plus}<span>Yangi buyurtma</span></button>
          </div>
        </div>

        <div class="card" style="display:flex;flex-direction:column;gap:16px;">
          <div class="filter-bar">
            <div class="filter-tabs">
              ${STATUS_TABS.map(
                (tab) =>
                  `<button type="button" class="filter-tab ${state.status === tab.key ? "active" : ""}" data-status-tab="${tab.key}">${escapeHtml(tab.label)}</button>`,
              ).join("")}
            </div>
            <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
              <select class="select" id="order-type-filter" style="width:auto;min-width:150px;">
                <option value="all" ${state.type === "all" ? "selected" : ""}>Barcha turlar</option>
                <option value="delivery" ${state.type === "delivery" ? "selected" : ""}>Yetkazish</option>
                <option value="dine_in" ${state.type === "dine_in" ? "selected" : ""}>Zal ichida</option>
                <option value="takeaway" ${state.type === "takeaway" ? "selected" : ""}>Olib ketish</option>
              </select>
              <input class="input" id="orders-search" placeholder="Kod yoki mijoz..." value="${escapeHtml(state.search)}" style="width:200px;" />
            </div>
          </div>
          ${listHtml}
        </div>
      `;

      container.querySelectorAll("[data-status-tab]").forEach((btn) => {
        btn.addEventListener("click", () => {
          state.status = btn.dataset.statusTab;
          loadAndRender();
        });
      });

      container.querySelector("#order-type-filter")?.addEventListener("change", (ev) => {
        state.type = ev.target.value;
        loadAndRender();
      });

      container.querySelector("#orders-search")?.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") {
          state.search = ev.target.value.trim();
          loadAndRender();
        }
      });

      container.querySelector("#new-order-btn")?.addEventListener("click", async () => {
        try {
          const [{ customers }, { foods }] = await Promise.all([fetchCustomers(), fetchFoods({ available: "1" })]);
          openCreateOrderModal({ customers, foods, onSaved: loadAndRender });
        } catch (err) {
          showToast(err.message, "error");
        }
      });

      container.querySelectorAll("[data-detail-order]").forEach((btn) => {
        btn.addEventListener("click", () => openOrderDetailsModal(Number(btn.dataset.detailOrder), loadAndRender));
      });

      container.querySelectorAll("[data-quick-status]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const [id, next] = btn.dataset.quickStatus.split(":");
          try {
            await updateOrderStatus(Number(id), next);
            showToast(`Holat "${STATUS_LABELS[next]}" ga o‘zgartirildi`);
            loadAndRender();
          } catch (err) {
            showToast(err.message, "error");
          }
        });
      });
    } catch (err) {
      container.innerHTML = `<div class="card empty-state">Xatolik: ${escapeHtml(err.message)}</div>`;
      showToast(err.message, "error");
    }
  };

  await loadAndRender();
}
