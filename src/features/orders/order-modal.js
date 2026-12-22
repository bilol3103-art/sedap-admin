import { applyFormErrors, clearFormErrors, escapeHtml } from "../../shared/dom.js";
import { ORDER_TYPE_LABELS, STATUS_LABELS, formatDateTime, formatMoney } from "../../shared/format.js";
import { openModal } from "../../shared/modal.js";
import { showToast } from "../../shared/toast.js";
import { createOrder, fetchOrderDetails, updateOrderStatus } from "./api.js";

export function openCreateOrderModal({ customers, foods, onSaved }) {
  const availableFoods = foods.filter((f) => f.isAvailable);
  if (!customers.length || !availableFoods.length) {
    showToast("Buyurtma yaratish uchun kamida 1 ta mijoz va mavjud taom bo‘lishi kerak", "error");
    return;
  }

  const foodOptions = (selectedId = null) =>
    availableFoods
      .map(
        (f) =>
          `<option value="${f.id}" data-price="${f.price}" ${Number(selectedId) === f.id ? "selected" : ""}>${escapeHtml(f.name)} — ${escapeHtml(formatMoney(f.price))}</option>`,
      )
      .join("");

  const bodyHtml = `
    <form id="order-create-form">
      <div class="form-grid-2">
        <div class="field">
          <label>Mijoz *</label>
          <select class="select" name="customerId">
            ${customers.map((c) => `<option value="${c.id}">${escapeHtml(c.fullName)} (${escapeHtml(c.phone)})</option>`).join("")}
          </select>
        </div>
        <div class="field">
          <label>Buyurtma turi *</label>
          <select class="select" name="orderType">
            <option value="delivery">Yetkazish (Delivery)</option>
            <option value="dine_in">Zal ichida (Dine-in)</option>
            <option value="takeaway">Olib ketish (Takeaway)</option>
          </select>
        </div>
      </div>

      <div class="field">
        <label>Taomlar *</label>
        <div id="order-items-list"></div>
        <input type="hidden" name="items" value="ok" />
        <button type="button" class="btn btn-secondary btn-sm" id="add-order-item-btn" style="align-self:flex-start;margin-top:4px;">+ Taom qo‘shish</button>
      </div>

      <div class="list-row" style="margin-bottom:14px;justify-content:space-between;">
        <span style="color:var(--text-secondary);font-weight:600;">Taxminiy summa (serverda qayta hisoblanadi):</span>
        <strong id="order-total-preview" style="color:var(--brand);font-size:17px;">0 so‘m</strong>
      </div>

      <div class="field">
        <label>Izoh</label>
        <textarea class="textarea" name="note" placeholder="Yetkazish yoki tayyorlash bo‘yicha izoh..."></textarea>
      </div>

      <div class="modal-footer">
        <button type="button" class="btn btn-secondary" data-modal-close="true">Bekor qilish</button>
        <button type="submit" class="btn btn-primary">Buyurtma yaratish</button>
      </div>
    </form>
  `;

  openModal({
    title: "Yangi buyurtma yaratish",
    wide: true,
    bodyHtml,
    onMount(box, close) {
      const listEl = box.querySelector("#order-items-list");
      const totalEl = box.querySelector("#order-total-preview");
      const form = box.querySelector("#order-create-form");

      const recalc = () => {
        let sum = 0;
        listEl.querySelectorAll(".order-item-row").forEach((row) => {
          const sel = row.querySelector("select");
          const qty = Number(row.querySelector("input").value) || 0;
          const price = Number(sel.selectedOptions[0]?.dataset.price || 0);
          sum += price * qty;
        });
        totalEl.textContent = formatMoney(sum);
      };

      const addRow = (foodId = availableFoods[0].id, qty = 1) => {
        const row = document.createElement("div");
        row.className = "order-item-row";
        row.innerHTML = `
          <select class="select" aria-label="Taom">${foodOptions(foodId)}</select>
          <input class="input" type="number" min="1" max="100" value="${qty}" aria-label="Miqdor" />
          <button type="button" class="btn btn-danger btn-sm" title="Olib tashlash">&times;</button>
        `;
        row.querySelector("select").addEventListener("change", recalc);
        row.querySelector("input").addEventListener("input", recalc);
        row.querySelector("button").addEventListener("click", () => {
          if (listEl.children.length > 1) {
            row.remove();
            recalc();
          }
        });
        listEl.appendChild(row);
        recalc();
      };

      addRow();
      box.querySelector("#add-order-item-btn").addEventListener("click", () => addRow());

      form.addEventListener("submit", async (ev) => {
        ev.preventDefault();
        clearFormErrors(form);
        const fd = new FormData(form);
        const items = [];
        listEl.querySelectorAll(".order-item-row").forEach((row) => {
          items.push({
            foodId: Number(row.querySelector("select").value),
            quantity: Number(row.querySelector("input").value),
          });
        });

        try {
          await createOrder({
            customerId: Number(fd.get("customerId")),
            orderType: String(fd.get("orderType")),
            note: String(fd.get("note") || "").trim(),
            items,
          });
          showToast("Yangi buyurtma yaratildi");
          close();
          if (onSaved) onSaved();
        } catch (err) {
          if (err.fields && Object.keys(err.fields).length) {
            applyFormErrors(form, err.fields);
          }
          showToast(err.message, "error");
        }
      });
    },
  });
}

export async function openOrderDetailsModal(orderId, onUpdated) {
  try {
    const { order } = await fetchOrderDetails(orderId);
    const nextStatuses = order.allowedNextStatuses || [];

    const bodyHtml = `
      <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:16px;flex-wrap:wrap;">
        <div>
          <div style="font-size:12px;color:var(--text-muted);">Yaratildi: ${escapeHtml(formatDateTime(order.createdAt))}</div>
          <div style="font-weight:700;margin-top:2px;">${escapeHtml(order.customerName)} · ${escapeHtml(order.customerPhone)}</div>
          <div style="font-size:12.5px;color:var(--text-muted);">${escapeHtml(order.customerAddress || "Manzil ko‘rsatilmagan")}</div>
        </div>
        <div style="display:flex;gap:8px;align-items:center;">
          <span class="badge badge-plain">${escapeHtml(ORDER_TYPE_LABELS[order.orderType] || order.orderType)}</span>
          <span class="badge badge-${escapeHtml(order.status)}">${escapeHtml(STATUS_LABELS[order.status] || order.status)}</span>
        </div>
      </div>

      <div class="table-wrap" style="border:1px solid var(--border);border-radius:12px;margin-bottom:14px;">
        <table class="table">
          <thead>
            <tr>
              <th>Taom</th>
              <th>Narxi</th>
              <th>Soni</th>
              <th style="text-align:right;">Jami</th>
            </tr>
          </thead>
          <tbody>
            ${order.items
              .map(
                (item) => `
              <tr>
                <td><strong>${escapeHtml(item.foodName)}</strong></td>
                <td>${escapeHtml(formatMoney(item.unitPrice))}</td>
                <td>${item.quantity}</td>
                <td style="text-align:right;font-weight:700;">${escapeHtml(formatMoney(item.lineTotal))}</td>
              </tr>
            `,
              )
              .join("")}
          </tbody>
        </table>
      </div>

      <div style="display:flex;justify-content:space-between;align-items:center;padding:12px 14px;background:var(--bg-surface-alt);border-radius:12px;margin-bottom:14px;">
        <span style="font-weight:600;color:var(--text-secondary);">Umumiy summa</span>
        <strong style="font-size:20px;color:var(--brand);">${escapeHtml(formatMoney(order.totalAmount))}</strong>
      </div>

      ${order.note ? `<div style="font-size:13px;color:var(--text-secondary);margin-bottom:14px;"><strong>Izoh:</strong> ${escapeHtml(order.note)}</div>` : ""}
      <div style="font-size:12px;color:var(--text-muted);">Mas’ul xodim: ${escapeHtml(order.createdByName)}</div>

      <div class="modal-footer" style="flex-wrap:wrap;">
        ${nextStatuses
          .map((st) => {
            const cls = st === "cancelled" ? "btn-danger" : "btn-primary";
            return `<button type="button" class="btn ${cls}" data-set-status="${st}">→ ${escapeHtml(STATUS_LABELS[st] || st)}</button>`;
          })
          .join("")}
        <button type="button" class="btn btn-secondary" data-modal-close="true">Yopish</button>
      </div>
    `;

    openModal({
      title: `Buyurtma ${order.orderCode}`,
      wide: true,
      bodyHtml,
      onMount(box, close) {
        box.querySelectorAll("[data-set-status]").forEach((btn) => {
          btn.addEventListener("click", async () => {
            const newStatus = btn.dataset.setStatus;
            try {
              await updateOrderStatus(order.id, newStatus);
              showToast(`Holat "${STATUS_LABELS[newStatus]}" ga o‘zgartirildi`);
              close();
              if (onUpdated) onUpdated();
            } catch (err) {
              showToast(err.message, "error");
            }
          });
        });
      },
    });
  } catch (err) {
    showToast(err.message, "error");
  }
}
