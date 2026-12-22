import { applyFormErrors, clearFormErrors, escapeHtml } from "../../shared/dom.js";
import { FOOD_IMAGE_OPTIONS } from "../../shared/icons.js";
import { openModal } from "../../shared/modal.js";
import { showToast } from "../../shared/toast.js";
import { createFood, updateFood } from "./api.js";

export function openFoodModal({ food = null, categories = [], onSaved }) {
  const isEdit = Boolean(food);
  const title = isEdit ? "Taomni tahrirlash" : "Yangi taom qo‘shish";

  const bodyHtml = `
    <form id="food-form">
      <div class="field">
        <label>Taom nomi *</label>
        <input class="input" name="name" value="${escapeHtml(food?.name || "")}" placeholder="Masalan: Samarqandcha osh" required />
      </div>
      <div class="form-grid-2">
        <div class="field">
          <label>Kategoriya *</label>
          <select class="select" name="categoryId">
            ${categories
              .map(
                (c) =>
                  `<option value="${c.id}" ${Number(food?.categoryId) === Number(c.id) ? "selected" : ""}>${escapeHtml(c.name)}</option>`,
              )
              .join("")}
          </select>
        </div>
        <div class="field">
          <label>Narxi (so‘m) *</label>
          <input class="input" type="number" name="price" min="1000" step="500" value="${escapeHtml(food?.price || "")}" placeholder="45000" required />
        </div>
      </div>
      <div class="form-grid-2">
        <div class="field">
          <label>Taom ikonkasi</label>
          <select class="select" name="imageKey">
            ${FOOD_IMAGE_OPTIONS.map(
              (opt) =>
                `<option value="${opt.key}" ${food?.imageKey === opt.key ? "selected" : ""}>${escapeHtml(opt.label)}</option>`,
            ).join("")}
          </select>
        </div>
        <div class="field">
          <label>Mavjudligi</label>
          <select class="select" name="isAvailable">
            <option value="1" ${food?.isAvailable !== false ? "selected" : ""}>Sotuvda mavjud</option>
            <option value="0" ${food?.isAvailable === false ? "selected" : ""}>Vaqtincha mavjud emas</option>
          </select>
        </div>
      </div>
      <div class="field">
        <label>Qisqa tavsif</label>
        <textarea class="textarea" name="description" placeholder="Taom tarkibi va xususiyati...">${escapeHtml(food?.description || "")}</textarea>
      </div>
      <div class="modal-footer">
        <button type="button" class="btn btn-secondary" data-modal-close="true">Bekor qilish</button>
        <button type="submit" class="btn btn-primary">${isEdit ? "Saqlash" : "Qo‘shish"}</button>
      </div>
    </form>
  `;

  openModal({
    title,
    bodyHtml,
    onMount(box, close) {
      const form = box.querySelector("#food-form");
      form.addEventListener("submit", async (ev) => {
        ev.preventDefault();
        clearFormErrors(form);
        const fd = new FormData(form);
        const payload = {
          name: String(fd.get("name") || "").trim(),
          categoryId: Number(fd.get("categoryId")),
          price: Number(fd.get("price")),
          imageKey: String(fd.get("imageKey") || "plov"),
          isAvailable: fd.get("isAvailable") === "1",
          description: String(fd.get("description") || "").trim(),
        };
        try {
          if (isEdit) {
            await updateFood(food.id, payload);
            showToast("Taom muvaffaqiyatli yangilandi");
          } else {
            await createFood(payload);
            showToast("Yangi taom menyuga qo‘shildi");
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
