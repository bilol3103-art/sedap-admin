import { apiRequest } from "../../shared/api-client.js";

export function fetchOrders({ status = "all", type = "all", search = "" } = {}) {
  const params = new URLSearchParams();
  if (status && status !== "all") params.set("status", status);
  if (type && type !== "all") params.set("type", type);
  if (search) params.set("search", search);
  const qs = params.toString();
  return apiRequest(`/api/orders${qs ? `?${qs}` : ""}`);
}

export function fetchOrderDetails(id) {
  return apiRequest(`/api/orders/${id}`);
}

export function createOrder(payload) {
  return apiRequest("/api/orders", { method: "POST", body: payload });
}

export function updateOrderStatus(id, status) {
  return apiRequest(`/api/orders/${id}/status`, { method: "PATCH", body: { status } });
}
