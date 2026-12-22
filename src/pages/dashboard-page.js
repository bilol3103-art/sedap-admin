import { fetchDashboard } from "../features/dashboard/api.js";
import { renderAreaLineChart, renderBarChart, renderDonutSvg } from "../features/dashboard/charts.js";
import { openOrderDetailsModal } from "../features/orders/order-modal.js";
import { escapeHtml } from "../shared/dom.js";
import { ORDER_TYPE_LABELS, STATUS_LABELS, formatDateTime, formatMoney } from "../shared/format.js";
import { getFoodVisual, icons } from "../shared/icons.js";
import { navigate } from "../shared/router.js";
import { showToast } from "../shared/toast.js";

export async function renderDashboardPage(container, { user }) {
  container.innerHTML = `<div class="card empty-state">Ma’lumotlar yuklanmoqda...</div>`;

  try {
    const data = await fetchDashboard();
    const { kpis, donuts, dailySeries, orderTypes, recentOrders, topFoods, recentReviews } = data;
    const typeChartData = [
      { label: "Yetkazish", count: orderTypes.delivery, color: "#00B074" },
      { label: "Zal ichida", count: orderTypes.dine_in, color: "#2D9CDB" },
      { label: "Olib ketish", count: orderTypes.takeaway, color: "#F7B801" },
    ];

    container.innerHTML = `
      <div class="page-header">
        <div>
          <h1 class="page-title">Dashboard</h1>
          <p class="page-subtitle">Salom, ${escapeHtml(user.name)}! Sedap restoranining bugungi ko‘rsatkichlari.</p>
        </div>
        <div class="page-actions">
          <button type="button" class="btn btn-secondary" id="dash-analytics-btn">${icons.analytics}<span>Tahlilni ko‘rish</span></button>
          <button type="button" class="btn btn-primary" id="dash-orders-btn">${icons.plus}<span>Buyurtmalar</span></button>
        </div>
      </div>

      <section class="grid-4">
        <div class="card kpi-card">
          <div class="kpi-icon green">${icons.orders}</div>
          <div>
            <div class="kpi-value">${kpis.totalOrders}</div>
            <div class="kpi-label">Jami buyurtmalar</div>
            <div class="kpi-trend">${kpis.activeOrders} ta faol jarayonda</div>
          </div>
        </div>
        <div class="card kpi-card">
          <div class="kpi-icon blue">${icons.check}</div>
          <div>
            <div class="kpi-value">${kpis.deliveredOrders}</div>
            <div class="kpi-label">Yetkazilgan</div>
            <div class="kpi-trend">Reyting: ${kpis.averageRating} ★</div>
          </div>
        </div>
        <div class="card kpi-card">
          <div class="kpi-icon red">${icons.x}</div>
          <div>
            <div class="kpi-value">${kpis.cancelledOrders}</div>
            <div class="kpi-label">Bekor qilingan</div>
            <div class="kpi-trend down">${kpis.customersCount} ta mijoz</div>
          </div>
        </div>
        <div class="card kpi-card">
          <div class="kpi-icon warning">${icons.money}</div>
          <div>
            <div class="kpi-value" style="font-size:21px;">${escapeHtml(formatMoney(kpis.totalRevenue))}</div>
            <div class="kpi-label">Jami daromad</div>
            <div class="kpi-trend">${kpis.availableFoodsCount} ta mavjud taom</div>
          </div>
        </div>
      </section>

      <section class="grid-2">
        <div class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Asosiy ko‘rsatkichlar (Pie)</h2>
              <p class="card-subtitle">Buyurtma bajarilishi va oylik maqsad ulushi</p>
            </div>
          </div>
          <div class="donuts-row">
            ${donuts.map((d) => renderDonutSvg(d.percent, d.color, d.label)).join("")}
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Buyurtmalar dinamikasi</h2>
              <p class="card-subtitle">So‘nggi 7 kunlik buyurtmalar soni</p>
            </div>
          </div>
          ${renderAreaLineChart(dailySeries, { valueKey: "orders", color: "#2D9CDB", isMoney: false })}
        </div>
      </section>

      <section class="grid-2-1">
        <div class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Haftalik daromad</h2>
              <p class="card-subtitle">So‘nggi 7 kun bo‘yicha yetkazilgan buyurtmalar tushumi</p>
            </div>
          </div>
          ${renderAreaLineChart(dailySeries, { valueKey: "revenue", color: "#00B074", isMoney: true })}
        </div>

        <div class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Buyurtma turlari</h2>
              <p class="card-subtitle">Yetkazish / Zal / Olib ketish</p>
            </div>
          </div>
          ${renderBarChart(typeChartData, { valueKey: "count", isMoney: false })}
        </div>
      </section>

      <section class="grid-2-1">
        <div class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Oxirgi buyurtmalar</h2>
              <p class="card-subtitle">Tafsilotlarni ko‘rish uchun qatorni bosing</p>
            </div>
            <button type="button" class="btn btn-secondary btn-sm" id="see-all-orders">Barchasi</button>
          </div>
          <div class="table-wrap">
            <table class="table">
              <thead>
                <tr>
                  <th>Kod</th>
                  <th>Mijoz</th>
                  <th>Turi</th>
                  <th>Holat</th>
                  <th>Summa</th>
                </tr>
              </thead>
              <tbody>
                ${recentOrders
                  .map(
                    (o) => `
                  <tr data-open-order="${o.id}" style="cursor:pointer;">
                    <td><strong>${escapeHtml(o.orderCode)}</strong><div style="font-size:11px;color:var(--text-muted);">${escapeHtml(formatDateTime(o.createdAt))}</div></td>
                    <td>${escapeHtml(o.customerName)}</td>
                    <td><span class="badge badge-plain">${escapeHtml(ORDER_TYPE_LABELS[o.orderType] || o.orderType)}</span></td>
                    <td><span class="badge badge-${escapeHtml(o.status)}">${escapeHtml(STATUS_LABELS[o.status] || o.status)}</span></td>
                    <td><strong>${escapeHtml(formatMoney(o.totalAmount))}</strong></td>
                  </tr>
                `,
                  )
                  .join("")}
              </tbody>
            </table>
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <h2 class="card-title">Mashhur taomlar</h2>
            <button type="button" class="btn btn-ghost btn-sm" id="see-all-foods">Menyu</button>
          </div>
          <div class="list-stack">
            ${topFoods
              .map((f) => {
                const vis = getFoodVisual(f.imageKey);
                return `
                  <div class="list-row">
                    <div style="width:42px;height:42px;border-radius:12px;background:${vis.bg};display:flex;align-items:center;justify-content:center;font-size:20px;flex-shrink:0;">
                      ${vis.glyph}
                    </div>
                    <div class="list-row-main">
                      <div class="list-row-title">${escapeHtml(f.name)}</div>
                      <div class="list-row-sub">${escapeHtml(f.categoryName)} · ${f.soldQty} ta sotilgan</div>
                    </div>
                    <div class="list-row-right" style="color:var(--brand);font-size:12.5px;">${escapeHtml(formatMoney(f.price))}</div>
                  </div>
                `;
              })
              .join("")}
          </div>
        </div>
      </section>

      <section class="grid-3">
        ${recentReviews
          .map(
            (r) => `
          <div class="card review-card">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <strong>${escapeHtml(r.customerName)}</strong>
              <span class="review-stars">${"★".repeat(r.rating)}${"☆".repeat(5 - r.rating)}</span>
            </div>
            <p style="font-size:13px;color:var(--text-secondary);">“${escapeHtml(r.comment)}”</p>
            <div style="font-size:11.5px;color:var(--text-muted);margin-top:auto;">${escapeHtml(r.foodName)} · ${escapeHtml(formatDateTime(r.createdAt))}</div>
          </div>
        `,
          )
          .join("")}
      </section>
    `;

    container.querySelector("#dash-analytics-btn")?.addEventListener("click", () => navigate("analytics"));
    container.querySelector("#dash-orders-btn")?.addEventListener("click", () => navigate("orders"));
    container.querySelector("#see-all-orders")?.addEventListener("click", () => navigate("orders"));
    container.querySelector("#see-all-foods")?.addEventListener("click", () => navigate("foods"));

    container.querySelectorAll("[data-open-order]").forEach((row) => {
      row.addEventListener("click", () => {
        openOrderDetailsModal(Number(row.dataset.openOrder), () => renderDashboardPage(container, { user }));
      });
    });
  } catch (err) {
    container.innerHTML = `<div class="card empty-state">Xatolik: ${escapeHtml(err.message)}</div>`;
    showToast(err.message, "error");
  }
}
