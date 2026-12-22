const modalRoot = () => document.getElementById("modal-root");

export function closeModal() {
  const root = modalRoot();
  if (root) root.innerHTML = "";
}

export function openModal({ title, bodyHtml, wide = false, onMount = null }) {
  const root = modalRoot();
  if (!root) return null;

  root.innerHTML = `
    <div class="modal-overlay" data-modal-backdrop="true">
      <div class="modal-box ${wide ? "wide" : ""}" role="dialog" aria-modal="true">
        <div class="modal-header">
          <h3 class="modal-title">${title}</h3>
          <button type="button" class="modal-close" data-modal-close="true" aria-label="Yopish">&times;</button>
        </div>
        <div class="modal-body">${bodyHtml}</div>
      </div>
    </div>
  `;

  const overlay = root.querySelector(".modal-overlay");
  overlay.addEventListener("click", (ev) => {
    if (ev.target.dataset.modalBackdrop || ev.target.closest("[data-modal-close]")) {
      closeModal();
    }
  });

  if (onMount) onMount(root.querySelector(".modal-box"), closeModal);
  return root.querySelector(".modal-box");
}
