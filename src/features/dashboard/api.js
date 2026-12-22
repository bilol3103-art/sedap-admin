import { apiRequest } from "../../shared/api-client.js";

export function fetchDashboard() {
  return apiRequest("/api/dashboard");
}

export function fetchAnalytics(days = 30) {
  return apiRequest(`/api/analytics?days=${encodeURIComponent(days)}`);
}
