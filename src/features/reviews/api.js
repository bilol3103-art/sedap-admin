import { apiRequest } from "../../shared/api-client.js";

export function fetchReviews({ status = "", rating = "" } = {}) {
  const params = new URLSearchParams();
  if (status) params.set("status", status);
  if (rating) params.set("rating", rating);
  const qs = params.toString();
  return apiRequest(`/api/reviews${qs ? `?${qs}` : ""}`);
}

export function createReview(payload) {
  return apiRequest("/api/reviews", { method: "POST", body: payload });
}

export function updateReviewStatus(id, status) {
  return apiRequest(`/api/reviews/${id}`, { method: "PATCH", body: { status } });
}

export function deleteReview(id) {
  return apiRequest(`/api/reviews/${id}`, { method: "DELETE" });
}
