import { fetchCustomers } from "../features/customers/api.js";
import { fetchFoods } from "../features/foods/api.js";
import { createReview, deleteReview, fetchReviews, updateReviewStatus } from "../features/reviews/api.js";
import { applyFormErrors, clearFormErrors, escapeHtml } from "../shared/dom.js";
import { REVIEW_STATUS_LABELS, formatDateTime } from "../shared/format.js";
import { icons } from "../shared/icons.js";
import { openModal } from "../shared/modal.js";
import { showToast } from "../shared/toast.js";

export async function renderReviewsPage(container, { user }) {
  const isAdmin = user.role === "admin";
  let state = { status: "", rating: "" };

  const openAddModal = async (onSaved) => {
    try {
      const [{ customers }, { foods }] = await Promise.all([fetchCustomers(), fetchFoods()]);
      openModal({
        title: "Yangi sharh qo‘shish",
        bodyHtml: `
          <form id="review-form">
            <div class="form-grid-2">
              <div class="field">
                <label>Mijoz *</label>
                <select class="select" name="customerId">
                  ${customers.map((c) => `<option value="${c.id}">${escapeHtml(c.fullName)}</option>`).join("")}
                </select>
              </div>
              <div class="field">
                <label>Taom (ixtiyoriy)</label>
                <select class="select" name="foodId">
                  <option value="">Umumiy xizmat</option>
                  ${foods.map((f) => `<option value="${f.id}">${escapeHtml(f.name)}</option>`).join("")}
                </select>
              </div>
            </div>
            <div class="field">
              <label>Baho (1–5) *</label>
              <select class="select" name="rating">
                <option value="5">5 ★ — A’lo</option>
                <option value="4">4 ★ — Yaxshi</option>
                <option value="3">3 ★ — Qoniqarli</option>
                <option value="2">2 ★ — Yomon</option>
                <option value="1">1 ★ — Juda yomon</option>
              </select>
            </div>
            <div class="field">
              <label>Sharh matni *</label>
              <textarea class="textarea" name="comment" placeholder="Mijoz fikri..." required></textarea>
            </div>
            <div class="modal-footer">
              <button type="button" class="btn btn-secondary" data-modal-close="true">Bekor qilish</button>
              <button type="submit" class="btn btn-primary">Saqlash</button>
            </div>
          </form>
        `,
        onMount(box, close) {
          const form = box.querySelector("#review-form");
          form.addEventListener("submit", async (ev) => {
            ev.preventDefault();
            clearFormErrors(form);
            const fd = new FormData(form);
            try {
              await createReview({
                customerId: Number(fd.get("customerId")),
                foodId: fd.get("foodId") ? Number(fd.get("foodId")) : null,
                rating: Number(fd.get("rating")),
                comment: String(fd.get("comment") || "").trim(),
              });
              showToast("Sharh qo‘shildi");
              close();
              onSaved();
            } catch (err) {
              if (err.fields && Object.keys(err.fields).length) applyFormErrors(form, err.fields);
              showToast(err.message, "error");
            }
          });
        },
      });
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const loadAndRender = async () => {
    try {
      const { reviews, summary } = await fetchReviews(state);
      const total = Math.max(1, summary.totalPublished);

      container.innerHTML = `
        <div class="page-header">
          <div>
            <h1 class="page-title">Sharhlar</h1>
            <p class="page-subtitle">Mijozlar baholari va moderatsiya</p>
          </div>
          <div class="page-actions">
            <button type="button" class="btn btn-primary" id="add-review-btn">${icons.plus}<span>Sharh qo‘shish</span></button>
          </div>
        </div>

        <section class="grid-1-2">
          <div class="card">
            <div style="text-align:center;margin-bottom:16px;">
              <div style="font-size:44px;font-weight:800;line-height:1;">${summary.averageRating}</div>
              <div class="review-stars" style="margin:6px 0;font-size:18px;">${"★".repeat(Math.round(summary.averageRating))}${"☆".repeat(5 - Math.round(summary.averageRating))}</div>
              <div class="card-subtitle">${summary.totalPublished} ta chop etilgan sharh</div>
            </div>
            <div class="list-stack" style="gap:8px;">
              ${[5, 4, 3, 2, 1]
                .map((star) => {
                  const cnt = summary.distribution[String(star)] || 0;
                  const pct = Math.round((cnt / total) * 100);
                  return `
                    <div style="display:flex;align-items:center;gap:10px;font-size:12.5px;">
                      <span style="width:28px;font-weight:700;">${star} ★</span>
                      <div class="progress-track"><div class="progress-fill" style="width:${pct}%;background:#F7B801;"></div></div>
                      <span style="width:24px;text-align:right;color:var(--text-muted);">${cnt}</span>
                    </div>
                  `;
                })
                .join("")}
            </div>
          </div>

          <div class="card" style="display:flex;flex-direction:column;gap:14px;">
            <div class="filter-bar">
              <div class="filter-tabs">
                <button class="filter-tab ${state.status === "" ? "active" : ""}" data-rstatus="">Barchasi</button>
                <button class="filter-tab ${state.status === "published" ? "active" : ""}" data-rstatus="published">Chop etilgan</button>
                <button class="filter-tab ${state.status === "hidden" ? "active" : ""}" data-rstatus="hidden">Yashirilgan</button>
              </div>
              <select class="select" id="rating-filter" style="width:auto;">
                <option value="" ${state.rating === "" ? "selected" : ""}>Barcha baholar</option>
                ${[5, 4, 3, 2, 1].map((s) => `<option value="${s}" ${state.rating === String(s) ? "selected" : ""}>${s} yulduz</option>`).join("")}
              </select>
            </div>

            <div class="list-stack">
              ${
                reviews.length
                  ? reviews
                      .map(
                        (r) => `
                      <div class="list-row" style="flex-direction:column;align-items:stretch;gap:8px;">
                        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
                          <div>
                            <strong>${escapeHtml(r.customerName)}</strong>
                            <span style="font-size:12px;color:var(--text-muted);"> · ${escapeHtml(r.foodName)}</span>
                          </div>
                          <div style="display:flex;align-items:center;gap:8px;">
                            <span class="review-stars">${"★".repeat(r.rating)}${"☆".repeat(5 - r.rating)}</span>
                            <span class="badge badge-${escapeHtml(r.status)}">${escapeHtml(REVIEW_STATUS_LABELS[r.status] || r.status)}</span>
                          </div>
                        </div>
                        <p style="font-size:13.5px;color:var(--text-secondary);">“${escapeHtml(r.comment)}”</p>
                        <div style="display:flex;justify-content:space-between;align-items:center;font-size:11.5px;color:var(--text-muted);">
                          <span>${escapeHtml(formatDateTime(r.createdAt))}</span>
                          ${
                            isAdmin
                              ? `<div style="display:flex;gap:6px;">
                                  <button class="btn btn-secondary btn-sm" data-toggle-review="${r.id}:${r.status === "published" ? "hidden" : "published"}">
                                    ${r.status === "published" ? "Yashirish" : "Ko‘rsatish"}
                                  </button>
                                  <button class="btn btn-danger btn-sm" data-del-review="${r.id}">O‘chirish</button>
                                </div>`
                              : ""
                          }
                        </div>
                      </div>
                    `,
                      )
                      .join("")
                  : `<div class="empty-state">Sharh topilmadi.</div>`
              }
            </div>
          </div>
        </section>
      `;

      container.querySelector("#add-review-btn")?.addEventListener("click", () => openAddModal(loadAndRender));
      container.querySelectorAll("[data-rstatus]").forEach((btn) => {
        btn.addEventListener("click", () => {
          state.status = btn.dataset.rstatus;
          loadAndRender();
        });
      });
      container.querySelector("#rating-filter")?.addEventListener("change", (ev) => {
        state.rating = ev.target.value;
        loadAndRender();
      });
      container.querySelectorAll("[data-toggle-review]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const [id, nextStatus] = btn.dataset.toggleReview.split(":");
          try {
            await updateReviewStatus(Number(id), nextStatus);
            showToast("Sharh holati yangilandi");
            loadAndRender();
          } catch (err) {
            showToast(err.message, "error");
          }
        });
      });
      container.querySelectorAll("[data-del-review]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await deleteReview(Number(btn.dataset.delReview));
            showToast("Sharh o‘chirildi");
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
