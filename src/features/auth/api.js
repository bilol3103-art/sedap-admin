import { apiRequest } from "../../shared/api-client.js";

export function login(email, password) {
  return apiRequest("/api/auth/login", {
    method: "POST",
    body: { email, password },
    skipAuthRedirect: true,
  });
}

export function logout() {
  return apiRequest("/api/auth/logout", {
    method: "POST",
    skipAuthRedirect: true,
  });
}

export function fetchMe() {
  return apiRequest("/api/auth/me", { skipAuthRedirect: true });
}
