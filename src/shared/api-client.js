export class ApiError extends Error {
  constructor(status, message, fields = {}) {
    super(message);
    this.status = status;
    this.fields = fields;
  }
}

let unauthorizedHandler = null;

export function onUnauthorized(handler) {
  unauthorizedHandler = handler;
}

export async function apiRequest(path, options = {}) {
  const { method = "GET", body = null, skipAuthRedirect = false } = options;
  const headers = { Accept: "application/json" };
  const fetchOptions = {
    method,
    headers,
    credentials: "same-origin",
  };

  if (body !== null) {
    headers["Content-Type"] = "application/json";
    fetchOptions.body = JSON.stringify(body);
  }

  const response = await fetch(path, fetchOptions);
  let data = {};
  try {
    data = await response.json();
  } catch {
    data = {};
  }

  if (!response.ok) {
    if (response.status === 401 && !skipAuthRedirect && unauthorizedHandler) {
      unauthorizedHandler();
    }
    throw new ApiError(
      response.status,
      data.error || "So‘rov bajarilmadi",
      data.fields || {},
    );
  }

  return data;
}
