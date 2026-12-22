export function formatMoney(amount) {
  const num = Number(amount || 0);
  const formatted = Math.round(num)
    .toString()
    .replace(/\B(?=(\d{3})+(?!\d))/g, " ");
  return `${formatted} so‘m`;
}

export function formatShortDate(iso) {
  if (!iso) return "—";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return new Intl.DateTimeFormat("uz-UZ", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(date);
}

export function formatDateTime(iso) {
  if (!iso) return "—";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return new Intl.DateTimeFormat("uz-UZ", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

export const STATUS_LABELS = {
  pending: "Kutilmoqda",
  preparing: "Tayyorlanmoqda",
  delivered: "Yetkazildi",
  cancelled: "Bekor qilindi",
};

export const ORDER_TYPE_LABELS = {
  delivery: "Yetkazish",
  dine_in: "Zal ichida",
  takeaway: "Olib ketish",
};

export const TX_TYPE_LABELS = {
  income: "Kirim",
  expense: "Xarajat",
  refund: "Qaytarim",
};

export const REVIEW_STATUS_LABELS = {
  published: "Chop etilgan",
  hidden: "Yashirilgan",
};
