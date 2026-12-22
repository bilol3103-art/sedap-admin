import { deleteFood, fetchCategories, fetchFoods, updateFood } from "../features/foods/api.js";
import { openFoodModal } from "../features/foods/food-modal.js";
import { escapeHtml } from "../shared/dom.js";
import { formatMoney } from "../shared/format.js";
import { getFoodVisual, icons } from "../shared/icons.js";
import { showToast } from "../shared/toast.js";

export async function renderFoodsPage(container, { user, initialSearch = "" } = {}) {
  const isAdmin = user.role === "admin";
  let state = { category: "all", search: initialSearch };
  let categories = [];

  try {
    const res = await fetchCategories();
    categories = res.categories || [];
  } catch (err) {
    showToast(err.message, "error");
  }

  const loadAndRender = async () => {
    try {
      const { foods } = await fetchFoods(state);

      container.innerHTML = `
        <div class="page-header">
          <div>
            <h1 class="page-title">Menyu (Taomlar)</h1>
            <p class="page-subtitle">Jami ${foods.length} ta taom ${isAdmin ? "" : "· Tahrirlash faqat administrator uchun"}</p>
          </div>
          <div class="page-actions">
            ${isAdmin ? `<button type="button" class="btn btn-primary" id="new-food-btn">${icons.plus}<span>Yangi taom</span></button>` : ""}
          </div>
        </div>

        <div class="card">
          <div class="filter-bar">
            <div class="filter-tabs">
              <button type="button" class="filter-tab ${state.category === "all" ? "active" : ""}" data-cat="all">Barchasi</button>
              ${categories
                .map(
                  (c) =>
                    `<button type="button" class="filter-tab ${state.category === c.slug ? "active" : ""}" data-cat="${escapeHtml(c.slug)}">${escapeHtml(c.name)}</button>`,
                )
                .join("")}
            </div>
            <input class="input" id="foods-search" placeholder="Taom qidirish..." value="${escapeHtml(state.search)}" style="width:220px;" />
          </div>
        </div>

        ${
          foods.length
            ? `<div class="foods-grid">
                ${foods
                  .map((f) => {
                    const vis = getFoodVisual(f.imageKey);
                    return `
                      <div class="card food-card">
                        <div class="food-visual" style="background:${vis.bg};">
                          <span class="food-cat-pill">${escapeHtml(f.categoryName)}</span>
                          <span class="food-visual-badge badge ${f.isAvailable ? "badge-available" : "badge-unavailable"}">
                            ${f.isAvailable ? "Mavjud" : "Tugagan"}
                          </span>
                          <span style="font-size:52px;filter:drop-shadow(0 6px 10px rgba(0,0,0,0.12));">${vis.glyph}</span>
                        </div>
                        <div>
                          <h3 class="food-title">${escapeHtml(f.name)}</h3>
                          <p class="food-desc">${escapeHtml(f.description || "Tavsif kiritilmagan")}</p>
                        </div>
                        <div style="font-size:12px;color:var(--text-muted);display:flex;justify-content:space-between;">
                          <span>★ ${f.rating}</span>
                          <span>${f.ordersCount} ta buyurtma</span>
                        </div>
                        <div class="food-meta">
                          <span class="food-price">${escapeHtml(formatMoney(f.price))}</span>
                          ${
                            isAdmin
                              ? `<div style="display:flex;gap:4px;">
                                  <button type="button" class="btn btn-secondary btn-sm" data-toggle-food="${f.id}:${f.isAvailable ? 0 : 1}" title="Holatni almashtirish">
                                    ${f.isAvailable ? "Yashirish" : "Yoqish"}
                                  </button>
                                  <button type="button" class="btn btn-ghost btn-sm" data-edit-food="${f.id}" title="Tahrirlash">${icons.edit}</button>
                                  <button type="button" class="btn btn-ghost btn-sm" data-del-food="${f.id}" title="O‘chirish" style="color:var(--danger);">${icons.trash}</button>
                                </div>`
                              : ""
                          }
                        </div>
                      </div>
                    `;
                  })
                  .join("")}
              </div>`
            : `<div class="card empty-state">Bu filtr bo‘yicha taom topilmadi.</div>`
        }
      `;

      container.querySelectorAll("[data-cat]").forEach((btn) => {
        btn.addEventListener("click", () => {
          state.category = btn.dataset.cat;
          loadAndRender();
        });
      });

      container.querySelector("#foods-search")?.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") {
          state.search = ev.target.value.trim();
          loadAndRender();
        }
      });

      container.querySelector("#new-food-btn")?.addEventListener("click", () => {
        openFoodModal({ categories, onSaved: loadAndRender });
      });

      container.querySelectorAll("[data-edit-food]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const food = foods.find((x) => x.id === Number(btn.dataset.editFood));
          if (food) openFoodModal({ food, categories, onSaved: loadAndRender });
        });
      });

      container.querySelectorAll("[data-toggle-food]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const [id, nextAvail] = btn.dataset.toggleFood.split(":");
          try {
            await updateFood(Number(id), { isAvailable: nextAvail === "1" });
            showToast("Taom holati yangilandi");
            loadAndRender();
          } catch (err) {
            showToast(err.message, "error");
          }
        });
      });

      container.querySelectorAll("[data-del-food]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const id = Number(btn.dataset.delFood);
          try {
            await deleteFood(id);
            showToast("Taom o‘chirildi");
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
