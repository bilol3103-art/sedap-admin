import { apiRequest } from "../../shared/api-client.js";

export function fetchCustomers(search = "") {
  const qs = search ? `?search=${encodeURIComponent(search)}` : "";
  return apiRequest(`/api/customers${qs}`);
}

export function fetchCustomerDetails(id) {
  return apiRequest(`/api/customers/${id}`);
}

export function createCustomer(payload) {
  return apiRequest("/api/customers", { method: "POST", body: payload });
}

export function updateCustomer(id, payload) {
  return apiRequest(`/api/customers/${id}`, { method: "PATCH", body: payload });
}
