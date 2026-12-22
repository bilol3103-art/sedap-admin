import { createWalletTransaction, fetchWallet } from "../features/wallet/api.js";
import { applyFormErrors, clearFormErrors, escapeHtml } from "../shared/dom.js";
import { TX_TYPE_LABELS, formatDateTime, formatMoney } from "../shared/format.js";
import { icons } from "../shared/icons.js";
import { openModal } from "../shared/modal.js";
import { showToast } from "../shared/toast.js";

export async function renderWalletPage(container, { user }) {
  const isAdmin = user.role === "admin";
  let txType = "";

  const openTxModal = (onSaved) => {
    openModal({
      title: "Yangi moliya yozuvi",
      bodyHtml: `
        <form id="wallet-tx-form">
          <div class="form-grid-2">
            <div class="field">
              <label>Turi *</label>
              <select class="select" name="type">
                <option value="expense">Xarajat</option>
                <option value="refund">Qaytarim</option>
                <option value="income">Qo‘shimcha kirim</option>
              </select>
            </div>
            <div class="field">
              <label>Summa (so‘m) *</label>
              <input class="input" type="number" name="amount" min="1000" step="1000" placeholder="150000" required />
            </div>
          </div>
          <div class="field">
            <label>Izoh *</label>
            <input class="input" name="description" placeholder="Masalan: Sabzavot xaridi..." required />
          </div>
          <div class="modal-footer">
            <button type="button" class="btn btn-secondary" data-modal-close="true">Bekor qilish</button>
            <button type="submit" class="btn btn-primary">Saqlash</button>
          </div>
        </form>
      `,
      onMount(box, close) {
        const form = box.querySelector("#wallet-tx-form");
        form.addEventListener("submit", async (ev) => {
          ev.preventDefault();
          clearFormErrors(form);
          const fd = new FormData(form);
          try {
            await createWalletTransaction({
              type: String(fd.get("type")),
              amount: Number(fd.get("amount")),
              description: String(fd.get("description") || "").trim(),
            });
            showToast("Tranzaksiya saqlandi");
            close();
            onSaved();
          } catch (err) {
            if (err.fields && Object.keys(err.fields).length) applyFormErrors(form, err.fields);
            showToast(err.message, "error");
          }
        });
      },
    });
  };

  const loadAndRender = async () => {
    try {
      const { summary, transactions } = await fetchWallet(txType);

      container.innerHTML = `
        <div class="page-header">
          <div>
            <h1 class="page-title">Hamyon (Wallet)</h1>
            <p class="page-subtitle">Yetkazilgan buyurtmalar avtomatik kirim sifatida qayd etiladi</p>
          </div>
          <div class="page-actions">
            ${isAdmin ? `<button type="button" class="btn btn-primary" id="add-tx-btn">${icons.plus}<span>Tranzaksiya qo‘shish</span></button>` : ""}
          </div>
        </div>

        <section class="grid-4">
          <div class="card wallet-hero" style="grid-column: span 1;">
            <div class="card-subtitle">Joriy balans</div>
            <div class="wallet-balance" style="font-size:24px;">${escapeHtml(formatMoney(summary.balance))}</div>
            <div class="card-subtitle">Sedap asosiy hisob</div>
          </div>
          <div class="card kpi-card">
            <div class="kpi-icon green">${icons.money}</div>
            <div>
              <div class="kpi-value" style="font-size:20px;">${escapeHtml(formatMoney(summary.totalIncome))}</div>
              <div class="kpi-label">Jami kirim</div>
            </div>
          </div>
          <div class="card kpi-card">
            <div class="kpi-icon red">${icons.bag}</div>
            <div>
              <div class="kpi-value" style="font-size:20px;">${escapeHtml(formatMoney(summary.totalExpense))}</div>
              <div class="kpi-label">Jami xarajat</div>
            </div>
          </div>
          <div class="card kpi-card">
            <div class="kpi-icon purple">${icons.wallet}</div>
            <div>
              <div class="kpi-value" style="font-size:20px;">${escapeHtml(formatMoney(summary.totalRefund))}</div>
              <div class="kpi-label">Qaytarimlar</div>
            </div>
          </div>
        </section>

        <div class="card" style="display:flex;flex-direction:column;gap:14px;">
          <div class="filter-bar">
            <h2 class="card-title">Tranzaksiyalar tarixi</h2>
            <div class="filter-tabs">
              <button class="filter-tab ${txType === "" ? "active" : ""}" data-tx-type="">Barchasi</button>
              <button class="filter-tab ${txType === "income" ? "active" : ""}" data-tx-type="income">Kirim</button>
              <button class="filter-tab ${txType === "expense" ? "active" : ""}" data-tx-type="expense">Xarajat</button>
              <button class="filter-tab ${txType === "refund" ? "active" : ""}" data-tx-type="refund">Qaytarim</button>
            </div>
          </div>

          <div class="table-wrap">
            <table class="table">
              <thead>
                <tr>
                  <th>Sana</th>
                  <th>Tavsif</th>
                  <th>Turi</th>
                  <th>Mas’ul</th>
                  <th style="text-align:right;">Summa</th>
                </tr>
              </thead>
              <tbody>
                ${
                  transactions.length
                    ? transactions
                        .map((t) => {
                          const isIncome = t.type === "income";
                          return `
                          <tr>
                            <td style="white-space:nowrap;color:var(--text-muted);">${escapeHtml(formatDateTime(t.createdAt))}</td>
                            <td>
                              <strong>${escapeHtml(t.description)}</strong>
                              ${t.orderCode ? `<div style="font-size:11.5px;color:var(--brand);">${escapeHtml(t.orderCode)}</div>` : ""}
                            </td>
                            <td><span class="badge badge-${escapeHtml(t.type)}">${escapeHtml(TX_TYPE_LABELS[t.type] || t.type)}</span></td>
                            <td>${escapeHtml(t.createdByName)}</td>
                            <td style="text-align:right;font-weight:800;color:${isIncome ? "var(--brand)" : "var(--danger)"};white-space:nowrap;">
                              ${isIncome ? "+" : "-"}${escapeHtml(formatMoney(t.amount))}
                            </td>
                          </tr>
                        `;
                        })
                        .join("")
                    : `<tr><td colspan="5" class="empty-state">Tranzaksiya topilmadi.</td></tr>`
                }
              </tbody>
            </table>
          </div>
        </div>
      `;

      container.querySelector("#add-tx-btn")?.addEventListener("click", () => openTxModal(loadAndRender));
      container.querySelectorAll("[data-tx-type]").forEach((btn) => {
        btn.addEventListener("click", () => {
          txType = btn.dataset.txType;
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
