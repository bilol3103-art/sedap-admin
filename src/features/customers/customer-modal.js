import { applyFormErrors, clearFormErrors, escapeHtml } from "../../shared/dom.js";
import { openModal } from "../../shared/modal.js";
import { showToast } from "../../shared/toast.js";
import { createCustomer, updateCustomer } from "./api.js";

export function openCustomerModal({ customer = null, onSaved }) {
  const isEdit = Boolean(customer);
  const bodyHtml = `
    <form id="customer-form">
      <div class="field">
        <label>F.I.Sh *</label>
        <input class="input" name="fullName" value="${escapeHtml(customer?.fullName || "")}" placeholder="Azizbek Rahimov" required />
      </div>
      <div class="form-grid-2">
        <div class="field">
          <label>Telefon raqami *</label>
          <input class="input" name="phone" value="${escapeHtml(customer?.phone || "")}" placeholder="+998 90 123 45 67" required />
        </div>
        <div class="field">
          <label>Email</label>
          <input class="input" name="email" type="email" value="${escapeHtml(customer?.email || "")}" placeholder="mijoz@mail.uz" />
        </div>
      </div>
      <div class="field">
        <label>Manzil</label>
        <input class="input" name="address" value="${escapeHtml(customer?.address || "")}" placeholder="Tuman, ko‘cha, uy..." />
      </div>
      <div class="field">
        <label>Izoh</label>
        <textarea class="textarea" name="notes" placeholder="Qo‘shimcha eslatmalar...">${escapeHtml(customer?.notes || "")}</textarea>
      </div>
      <div class="modal-footer">
        <button type="button" class="btn btn-secondary" data-modal-close="true">Bekor qilish</button>
        <button type="submit" class="btn btn-primary">${isEdit ? "Saqlash" : "Qo‘shish"}</button>
      </div>
    </form>
  `;

  openModal({
    title: isEdit ? "Mijoz ma’lumotlarini tahrirlash" : "Yangi mijoz qo‘shish",
    bodyHtml,
    onMount(box, close) {
      const form = box.querySelector("#customer-form");
      form.addEventListener("submit", async (ev) => {
        ev.preventDefault();
        clearFormErrors(form);
        const fd = new FormData(form);
        const payload = {
          fullName: String(fd.get("fullName") || "").trim(),
          phone: String(fd.get("phone") || "").trim(),
          email: String(fd.get("email") || "").trim(),
          address: String(fd.get("address") || "").trim(),
          notes: String(fd.get("notes") || "").trim(),
        };
        try {
          if (isEdit) {
            await updateCustomer(customer.id, payload);
            showToast("Mijoz ma’lumotlari yangilandi");
          } else {
            await createCustomer(payload);
            showToast("Yangi mijoz qo‘shildi");
          }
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
