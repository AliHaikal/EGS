import apiClient from "./client";

export const authApi = {
  login: (payload) => apiClient.post("/auth/login/", payload).then((r) => r.data),
  register: (payload) => apiClient.post("/auth/register/", payload).then((r) => r.data),
  logout: (refresh) => apiClient.post("/auth/logout/", { refresh }).then((r) => r.data),
  me: () => apiClient.get("/auth/me/").then((r) => r.data),
  updateMe: (payload) => apiClient.patch("/auth/me/", payload).then((r) => r.data),
  changePassword: (payload) =>
    apiClient.post("/auth/change-password/", payload).then((r) => r.data),
  forgotPassword: (email) =>
    apiClient.post("/auth/forgot-password/", { email }).then((r) => r.data),
  resetPassword: (payload) =>
    apiClient.post("/auth/reset-password/", payload).then((r) => r.data),
};

export const usersApi = {
  list: (params) => apiClient.get("/users/", { params }).then((r) => r.data),
  get: (id) => apiClient.get(`/users/${id}/`).then((r) => r.data),
  create: (payload) => apiClient.post("/users/", payload).then((r) => r.data),
  update: (id, payload) => apiClient.patch(`/users/${id}/`, payload).then((r) => r.data),
  block: (id, action = "block") =>
    apiClient.post(`/users/${id}/block/`, { action }).then((r) => r.data),
};

export function extractApiErrors(error) {
  const data = error?.response?.data;
  if (!data) {
    return { general: "Network or server error. Please try again.", fields: {} };
  }
  if (typeof data === "string") {
    return { general: data, fields: {} };
  }
  if (data.detail) {
    return { general: Array.isArray(data.detail) ? data.detail.join(" ") : data.detail, fields: {} };
  }
  const fields = {};
  for (const [key, val] of Object.entries(data)) {
    fields[key] = Array.isArray(val) ? val.join(" ") : String(val);
  }
  const general = fields.non_field_errors || "Please correct the highlighted fields.";
  return { general, fields };
}
