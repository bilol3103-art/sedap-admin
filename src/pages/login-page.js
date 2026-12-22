import { login } from "../features/auth/api.js";
import { applyFormErrors, clearFormErrors, escapeHtml } from "../shared/dom.js";
import { showToast } from "../shared/toast.js";

export function renderLoginPage(container, { onSuccess }) {
  container.innerHTML = `
    <div class="login-shell">
      <div class="login-card">
        <div style="margin-bottom:24px;">
          <div class="sidebar-brand-title">Sedap<span class="sidebar-brand-dot">.</span></div>
          <p class="page-subtitle">Restoran boshqaruv paneliga kirish</p>
        </div>
        <form id="login-form">
          <div class="field">
            <label for="login-email">Email</label>
            <input class="input" id="login-email" name="email" type="email" value="admin@sedap.uz" placeholder="admin@sedap.uz" required />
          </div>
          <div class="field">
            <label for="login-password">Parol</label>
            <input class="input" id="login-password" name="password" type="password" value="" placeholder="Parolni kiriting" required />
          </div>
          <button type="submit" class="btn btn-primary" style="width:100%;height:44px;margin-top:6px;">
            Kirish
          </button>
        </form>

        <div class="login-demo-box">
          <strong>Tezkor demo kirish:</strong>
          <div style="color:var(--text-muted);margin-top:4px;">
            Admin: <code>admin@sedap.uz</code> / <code>Admin123!</code><br />
            Staff: <code>staff@sedap.uz</code> / <code>Staff123!</code>
          </div>
          <div class="login-demo-actions">
            <button type="button" class="btn btn-secondary btn-sm" id="fill-admin-btn">Admin sifatida kirish</button>
            <button type="button" class="btn btn-secondary btn-sm" id="fill-staff-btn">Staff sifatida kirish</button>
          </div>
        </div>
      </div>
    </div>
  `;

  const form = container.querySelector("#login-form");
  const emailEl = container.querySelector("#login-email");
  const passEl = container.querySelector("#login-password");

  const submitCredentials = async (email, password) => {
    clearFormErrors(form);
    try {
      const { user } = await login(email, password);
      showToast(`Xush kelibsiz, ${user.name}!`);
      onSuccess(user);
    } catch (err) {
      if (err.fields && Object.keys(err.fields).length) {
        applyFormErrors(form, err.fields);
      }
      showToast(err.message || "Kirishda xatolik", "error");
    }
  };

  form.addEventListener("submit", (ev) => {
    ev.preventDefault();
    submitCredentials(emailEl.value.trim(), passEl.value);
  });

  container.querySelector("#fill-admin-btn").addEventListener("click", () => {
    emailEl.value = "admin@sedap.uz";
    passEl.value = "Admin123!";
    submitCredentials(emailEl.value, passEl.value);
  });

  container.querySelector("#fill-staff-btn").addEventListener("click", () => {
    emailEl.value = "staff@sedap.uz";
    passEl.value = "Staff123!";
    submitCredentials(emailEl.value, passEl.value);
  });
}
