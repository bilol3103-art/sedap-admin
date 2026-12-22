import { fetchAnalytics } from "../features/dashboard/api.js";
import { renderAreaLineChart, renderBarChart } from "../features/dashboard/charts.js";
import { escapeHtml } from "../shared/dom.js";
import { ORDER_TYPE_LABELS, formatMoney } from "../shared/format.js";
import { getFoodVisual, icons } from "../shared/icons.js";
import { showToast } from "../shared/toast.js";

export async function renderAnalyticsPage(container) {
  let days = 30;

  const loadAndRender = async () => {
    try {
      const data = await fetchAnalytics(days);
      const { summary, byCategory, timeline, topFoods, byOrderType } = data;
      const catChart = byCategory.map((c) => ({ label: c.name, revenue: c.revenue, color: c.color }));

      container.innerHTML = `
        <div class="page-header">
          <div>
            <h1 class="page-title">Tahlil (Analytics)</h1>
            <p class="page-subtitle">So‘nggi ${days} kunlik real savdo va buyurtmalar tahlili</p>
          </div>
          <div class="filter-tabs">
            ${[7, 14, 30, 90]
              .map(
                (d) =>
                  `<button type="button" class="filter-tab ${days === d ? "active" : ""}" data-days="${d}">${d} kun</button>`,
              )
              .join("")}
          </div>
        </div>

        <section class="grid-4">
          <div class="card kpi-card">
            <div class="kpi-icon green">${icons.money}</div>
            <div>
              <div class="kpi-value" style="font-size:21px;">${escapeHtml(formatMoney(summary.revenue))}</div>
              <div class="kpi-label">Davr daromadi</div>
            </div>
          </div>
          <div class="card kpi-card">
            <div class="kpi-icon blue">${icons.orders}</div>
            <div>
              <div class="kpi-value">${summary.ordersCount}</div>
              <div class="kpi-label">Jami buyurtmalar</div>
            </div>
          </div>
          <div class="card kpi-card">
            <div class="kpi-icon purple">${icons.check}</div>
            <div>
              <div class="kpi-value">${summary.deliveredCount}</div>
              <div class="kpi-label">Yetkazilgan</div>
            </div>
          </div>
          <div class="card kpi-card">
            <div class="kpi-icon warning">${icons.bag}</div>
            <div>
              <div class="kpi-value" style="font-size:21px;">${escapeHtml(formatMoney(summary.averageCheck))}</div>
              <div class="kpi-label">O‘rtacha chek</div>
            </div>
          </div>
        </section>

        <section class="grid-2-1">
          <div class="card">
            <div class="card-header">
              <div>
                <h2 class="card-title">Daromad dinamikasi</h2>
                <p class="card-subtitle">Kunlik tushum ko‘rsatkichi</p>
              </div>
            </div>
            ${renderAreaLineChart(timeline, { valueKey: "revenue", color: "#00B074", isMoney: true })}
          </div>
          <div class="card">
            <div class="card-header">
              <div>
                <h2 class="card-title">Kategoriyalar bo‘yicha savdo</h2>
                <p class="card-subtitle">Yetkazilgan buyurtmalar tushumi</p>
              </div>
            </div>
            ${renderBarChart(catChart, { valueKey: "revenue", isMoney: true })}
          </div>
        </section>

        <section class="grid-2">
          <div class="card">
            <div class="card-header">
              <h2 class="card-title">Eng ko‘p daromad keltirgan taomlar</h2>
            </div>
            <div class="list-stack">
              ${
                topFoods.length
                  ? topFoods
                      .map((f) => {
                        const vis = getFoodVisual(f.imageKey);
                        return `
                          <div class="list-row">
                            <div style="width:40px;height:40px;border-radius:12px;background:${vis.bg};display:flex;align-items:center;justify-content:center;font-size:19px;">${vis.glyph}</div>
                            <div class="list-row-main">
                              <div class="list-row-title">${escapeHtml(f.name)}</div>
                              <div class="list-row-sub">${escapeHtml(f.categoryName)} · ${f.soldQty} porsiya</div>
                            </div>
                            <div class="list-row-right" style="color:var(--brand);">${escapeHtml(formatMoney(f.revenue))}</div>
                          </div>
                        `;
                      })
                      .join("")
                  : `<div class="empty-state">Ma’lumot yo‘q</div>`
              }
            </div>
          </div>

          <div class="card">
            <div class="card-header">
              <h2 class="card-title">Buyurtma kanallari</h2>
            </div>
            <div class="table-wrap">
              <table class="table">
                <thead>
                  <tr><th>Tur</th><th>Buyurtmalar</th><th style="text-align:right;">Tushum</th></tr>
                </thead>
                <tbody>
                  ${byOrderType
                    .map(
                      (t) => `
                    <tr>
                      <td><strong>${escapeHtml(ORDER_TYPE_LABELS[t.orderType] || t.orderType)}</strong></td>
                      <td>${t.count} ta</td>
                      <td style="text-align:right;font-weight:700;color:var(--brand);">${escapeHtml(formatMoney(t.revenue))}</td>
                    </tr>
                  `,
                    )
                    .join("")}
                </tbody>
              </table>
            </div>
          </div>
        </section>
      `;

      container.querySelectorAll("[data-days]").forEach((btn) => {
        btn.addEventListener("click", () => {
          days = Number(btn.dataset.days);
          loadAndRender();
        });
      });
    } catch (err) {
      container.innerHTML = `<div class="card empty-state">Xatolik: ${escapeHtml(err.message)}</div>`;
      showToast(err.message, "error");
    }
  };

  await loadAndRender();
}
