import { apiRequest } from "../../shared/api-client.js";

export function fetchWallet(type = "") {
  const qs = type ? `?type=${encodeURIComponent(type)}` : "";
  return apiRequest(`/api/wallet${qs}`);
}

export function createWalletTransaction(payload) {
  return apiRequest("/api/wallet/transactions", { method: "POST", body: payload });
}
