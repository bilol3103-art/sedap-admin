import { fetchCustomerDetails, fetchCustomers } from "../features/customers/api.js";
import { openCustomerModal } from "../features/customers/customer-modal.js";
import { escapeHtml, initials } from "../shared/dom.js";
import { STATUS_LABELS, formatDateTime, formatMoney, formatShortDate } from "../shared/format.js";
import { icons } from "../shared/icons.js";
import { openModal } from "../shared/modal.js";
import { showToast } from "../shared/toast.js";

export async function renderCustomersPage(container, { initialSearch = "" } = {}) {
  let search = initialSearch;

  const openProfile = async (customerId) => {
    try {
      const { customer, orders } = await fetchCustomerDetails(customerId);
      const bodyHtml = `
        <div style="display:flex;gap:14px;align-items:center;margin-bottom:16px;">
          <div class="avatar" style="width:52px;height:52px;font-size:18px;">${escapeHtml(initials(customer.fullName))}</div>
          <div>
            <div style="font-weight:800;font-size:17px;">${escapeHtml(customer.fullName)}</div>
            <div style="color:var(--text-muted);font-size:13px;">${escapeHtml(customer.phone)} ${customer.email ? `· ${escapeHtml(customer.email)}` : ""}</div>
            <div style="color:var(--text-muted);font-size:12.5px;">${escapeHtml(customer.address || "Manzil kiritilmagan")}</div>
          </div>
        </div>

        <div class="grid-2" style="margin-bottom:16px;">
          <div class="list-row" style="flex-direction:column;align-items:flex-start;">
            <span class="card-subtitle">Jami buyurtmalar</span>
            <strong style="font-size:20px;">${customer.ordersCount} ta</strong>
          </div>
          <div class="list-row" style="flex-direction:column;align-items:flex-start;">
            <span class="card-subtitle">Jami sarflangan summa</span>
            <strong style="font-size:18px;color:var(--brand);">${escapeHtml(formatMoney(customer.totalSpent))}</strong>
          </div>
        </div>

        ${customer.notes ? `<div style="margin-bottom:14px;font-size:13px;color:var(--text-secondary);"><strong>Izoh:</strong> ${escapeHtml(customer.notes)}</div>` : ""}

        <h4 style="font-size:14px;font-weight:700;margin-bottom:8px;">Buyurtmalar tarixi</h4>
        ${
          orders.length
            ? `<div class="table-wrap" style="border:1px solid var(--border);border-radius:12px;">
                <table class="table">
                  <thead><tr><th>Kod</th><th>Sana</th><th>Holat</th><th>Summa</th></tr></thead>
                  <tbody>
                    ${orders
                      .map(
                        (o) => `
                      <tr>
                        <td><strong>${escapeHtml(o.orderCode)}</strong></td>
                        <td>${escapeHtml(formatDateTime(o.createdAt))}</td>
                        <td><span class="badge badge-${escapeHtml(o.status)}">${escapeHtml(STATUS_LABELS[o.status] || o.status)}</span></td>
                        <td><strong>${escapeHtml(formatMoney(o.totalAmount))}</strong></td>
                      </tr>
                    `,
                      )
                      .join("")}
                  </tbody>
                </table>
              </div>`
            : `<div class="empty-state" style="padding:18px;">Buyurtmalar hali yo‘q.</div>`
        }
        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" data-modal-close="true">Yopish</button>
        </div>
      `;
      openModal({ title: "Mijoz profili", wide: true, bodyHtml });
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const loadAndRender = async () => {
    try {
      const { customers } = await fetchCustomers(search);

      container.innerHTML = `
        <div class="page-header">
          <div>
            <h1 class="page-title">Mijozlar</h1>
            <p class="page-subtitle">Jami ${customers.length} ta mijoz bazada mavjud</p>
          </div>
          <div class="page-actions">
            <button type="button" class="btn btn-primary" id="new-customer-btn">${icons.plus}<span>Yangi mijoz</span></button>
          </div>
        </div>

        <div class="card" style="display:flex;flex-direction:column;gap:14px;">
          <div class="filter-bar">
            <span class="card-subtitle">Jami xaridlari bo‘yicha saralangan</span>
            <input class="input" id="customers-search" placeholder="Ism, telefon yoki manzil..." value="${escapeHtml(search)}" style="width:240px;" />
          </div>

          ${
            customers.length
              ? `<div class="table-wrap">
                  <table class="table">
                    <thead>
                      <tr>
                        <th>Mijoz</th>
                        <th>Telefon</th>
                        <th>Manzil</th>
                        <th>Buyurtmalar</th>
                        <th>Jami xarid</th>
                        <th style="text-align:right;">Amallar</th>
                      </tr>
                    </thead>
                    <tbody>
                      ${customers
                        .map(
                          (c) => `
                        <tr>
                          <td>
                            <div style="display:flex;align-items:center;gap:10px;">
                              <div class="avatar" style="width:34px;height:34px;font-size:12px;">${escapeHtml(initials(c.fullName))}</div>
                              <div>
                                <strong>${escapeHtml(c.fullName)}</strong>
                                <div style="font-size:11.5px;color:var(--text-muted);">Qo‘shildi: ${escapeHtml(formatShortDate(c.createdAt))}</div>
                              </div>
                            </div>
                          </td>
                          <td>${escapeHtml(c.phone)}</td>
                          <td style="max-width:220px;color:var(--text-secondary);">${escapeHtml(c.address || "—")}</td>
                          <td><strong>${c.ordersCount}</strong> ta</td>
                          <td style="color:var(--brand);font-weight:700;">${escapeHtml(formatMoney(c.totalSpent))}</td>
                          <td style="text-align:right;white-space:nowrap;">
                            <button class="btn btn-secondary btn-sm" data-view-customer="${c.id}">Profil</button>
                            <button class="btn btn-ghost btn-sm" data-edit-customer="${c.id}">${icons.edit}</button>
                          </td>
                        </tr>
                      `,
                        )
                        .join("")}
                    </tbody>
                  </table>
                </div>`
              : `<div class="empty-state">Mijoz topilmadi.</div>`
          }
        </div>
      `;

      container.querySelector("#new-customer-btn")?.addEventListener("click", () => {
        openCustomerModal({ onSaved: loadAndRender });
      });
      container.querySelector("#customers-search")?.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") {
          search = ev.target.value.trim();
          loadAndRender();
        }
      });
      container.querySelectorAll("[data-view-customer]").forEach((btn) => {
        btn.addEventListener("click", () => openProfile(Number(btn.dataset.viewCustomer)));
      });
      container.querySelectorAll("[data-edit-customer]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const cust = customers.find((x) => x.id === Number(btn.dataset.editCustomer));
          if (cust) openCustomerModal({ customer: cust, onSaved: loadAndRender });
        });
      });
    } catch (err) {
      container.innerHTML = `<div class="card empty-state">Xatolik: ${escapeHtml(err.message)}</div>`;
      showToast(err.message, "error");
    }
  };

  await loadAndRender();
}
