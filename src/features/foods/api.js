import { apiRequest } from "../../shared/api-client.js";

export function fetchCategories() {
  return apiRequest("/api/categories");
}

export function fetchFoods({ category = "all", search = "", available = "" } = {}) {
  const params = new URLSearchParams();
  if (category && category !== "all") params.set("category", category);
  if (search) params.set("search", search);
  if (available !== "") params.set("available", available);
  const qs = params.toString();
  return apiRequest(`/api/foods${qs ? `?${qs}` : ""}`);
}

export function createFood(payload) {
  return apiRequest("/api/foods", { method: "POST", body: payload });
}

export function updateFood(id, payload) {
  return apiRequest(`/api/foods/${id}`, { method: "PATCH", body: payload });
}

export function deleteFood(id) {
  return apiRequest(`/api/foods/${id}`, { method: "DELETE" });
}
