import { apiClient } from "./apiClient";

export const mutationService = {
  async list({ assetId, category } = {}) {
    const params = new URLSearchParams();
    if (assetId) params.set("asset_id", assetId);
    if (category) params.set("category", category);
    const qs = params.toString();
    const { mutations } = await apiClient.get(`/mutations${qs ? `?${qs}` : ""}`);
    return mutations;
  },

  async create({ assetId, mutationType, toAssignTo, toPcName, toDept, toLocation, reason, mutationDate }) {
    const { mutation } = await apiClient.post("/mutations", {
      assetId,
      mutationType,
      toAssignTo,
      toPcName,
      toDept,
      toLocation,
      reason,
      mutationDate,
    });
    return mutation;
  },
};
