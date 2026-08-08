import { apiClient } from "./apiClient";

export const requestService = {
  async list({ status, mine } = {}) {
    const params = new URLSearchParams();
    if (status) params.set("status", status);
    if (mine) params.set("mine", "true");
    const qs = params.toString();
    const { requests } = await apiClient.get(`/requests${qs ? `?${qs}` : ""}`);
    return requests;
  },

  async create({ requestType, category, subCategory, itemDescription, quantity, reason, relatedAssetId }) {
    const { request } = await apiClient.post("/requests", {
      requestType,
      category,
      subCategory,
      itemDescription,
      quantity,
      reason,
      relatedAssetId,
    });
    return request;
  },

  async approve(id, note) {
    const { request } = await apiClient.post(`/requests/${id}/approve`, { note });
    return request;
  },

  async reject(id, note) {
    const { request } = await apiClient.post(`/requests/${id}/reject`, { note });
    return request;
  },
};
