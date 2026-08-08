import { useState, useEffect } from "react";
import { X } from "lucide-react";
import { CATEGORY_OPTIONS } from "../constants/resourceCategories";
import { requestService } from "../services/requestService";
import { apiClient } from "../services/apiClient";
import "../styles/requestModal.css";

const REQUEST_TYPES = ["New Installation", "Replacement", "Return"];

/**
 * RequestModal
 * ------------------------------------------------------------------
 * Form pengajuan permintaan (New Installation / Replacement / Return).
 * Dipanggil dari tombol "Request" yang nempel di CsvToolsBar, jadi
 * muncul sejajar toolbar Export CSV di SETIAP halaman master tabel
 * aset.
 *
 * `category`/`subCategory` (opsional): kalau dikirim dari halaman
 * pemanggilnya, otomatis ke-prefill & field kategori dikunci —
 * kalau tidak dikirim, user pilih manual lewat dropdown.
 * ------------------------------------------------------------------
 */
export default function RequestModal({ open, onClose, category: initialCategory, subCategory: initialSubCategory }) {
  const [requestType, setRequestType] = useState("New Installation");
  const [category, setCategory] = useState(initialCategory || "");
  const [subCategory, setSubCategory] = useState(initialSubCategory || "");
  const [itemDescription, setItemDescription] = useState("");
  const [quantity, setQuantity] = useState(1);
  const [reason, setReason] = useState("");

  const [assetQuery, setAssetQuery] = useState("");
  const [assetOptions, setAssetOptions] = useState([]);
  const [selectedAsset, setSelectedAsset] = useState(null);
  const [searching, setSearching] = useState(false);

  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    if (!open) return;
    setRequestType("New Installation");
    setCategory(initialCategory || "");
    setSubCategory(initialSubCategory || "");
    setItemDescription("");
    setQuantity(1);
    setReason("");
    setAssetQuery("");
    setAssetOptions([]);
    setSelectedAsset(null);
    setError("");
    setSuccess(false);
  }, [open, initialCategory, initialSubCategory]);

  if (!open) return null;

  const needsAsset = requestType === "Replacement" || requestType === "Return";
  const subCategoryOptions = category ? CATEGORY_OPTIONS[category] || [] : [];

  async function searchAssets() {
    if (!category || !subCategory) {
      setError("Please select a category and sub-category first.");
      return;
    }
    setSearching(true);
    setError("");
    try {
      const rows = await apiClient.get(
        `/assets?category=${encodeURIComponent(category)}&sub_category=${encodeURIComponent(subCategory)}`
      );
      const q = assetQuery.trim().toLowerCase();
      const filtered = q
        ? rows.filter(
            (r) =>
              (r.entity_id || "").toLowerCase().includes(q) ||
              (r.serial_number || "").toLowerCase().includes(q)
          )
        : rows;
      setAssetOptions(filtered.slice(0, 20));
    } catch (err) {
      setError(err.message || "Failed to search assets.");
    } finally {
      setSearching(false);
    }
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");

    if (!category || !subCategory) {
      setError("Category and sub-category are required.");
      return;
    }
    if (needsAsset && !selectedAsset) {
      setError("Please search and select the related asset first.");
      return;
    }

    setIsSubmitting(true);
    try {
      await requestService.create({
        requestType,
        category,
        subCategory,
        itemDescription,
        quantity: Number(quantity) || 1,
        reason,
        relatedAssetId: selectedAsset?.id,
      });
      setSuccess(true);
    } catch (err) {
      setError(err.message || "Failed to submit request.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="uam-modal-overlay" onClick={onClose}>
      <div className="uam-modal" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
        <div className="uam-modal-header-row">
          <h2 className="uam-modal-title">New Request</h2>
          <button type="button" className="uam-modal-close" onClick={onClose} aria-label="Close">
            <X size={18} />
          </button>
        </div>
        <div className="uam-modal-rule" />

        {success ? (
          <div className="field-group">
            <p style={{ lineHeight: 1.6 }}>
              Your request has been submitted and is now <b>Pending</b> approval from an admin.
            </p>
            <button type="button" className="uam-btn uam-btn--save" onClick={onClose}>
              Close
            </button>
          </div>
        ) : (
          <form className="field-group" onSubmit={handleSubmit} noValidate>
            <div className="uam-field">
              <label>Request Type *</label>
              <select value={requestType} onChange={(e) => setRequestType(e.target.value)}>
                {REQUEST_TYPES.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>

            <div className="request-modal-grid">
              <div className="uam-field">
                <label>Category *</label>
                <select
                  value={category}
                  disabled={!!initialCategory}
                  onChange={(e) => {
                    setCategory(e.target.value);
                    setSubCategory("");
                    setSelectedAsset(null);
                    setAssetOptions([]);
                  }}
                >
                  <option value="">Select category...</option>
                  {Object.keys(CATEGORY_OPTIONS).map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              </div>
              <div className="uam-field">
                <label>Sub-Category *</label>
                <select
                  value={subCategory}
                  disabled={!!initialSubCategory || !category}
                  onChange={(e) => {
                    setSubCategory(e.target.value);
                    setSelectedAsset(null);
                    setAssetOptions([]);
                  }}
                >
                  <option value="">Select sub-category...</option>
                  {subCategoryOptions.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {needsAsset && (
              <div className="uam-field">
                <label>Related Asset *</label>
                <div style={{ display: "flex", gap: 8 }}>
                  <input
                    type="text"
                    className="field-input"
                    placeholder="Search by Entity ID / Serial Number..."
                    value={assetQuery}
                    onChange={(e) => setAssetQuery(e.target.value)}
                    style={{ flex: 1 }}
                  />
                  <button type="button" className="uam-btn uam-btn--save" onClick={searchAssets} disabled={searching}>
                    {searching ? "Searching..." : "Search"}
                  </button>
                </div>

                {assetOptions.length > 0 && (
                  <div className="request-asset-results">
                    {assetOptions.map((a) => (
                      <button
                        type="button"
                        key={a.id}
                        className={`request-asset-option${selectedAsset?.id === a.id ? " request-asset-option--selected" : ""}`}
                        onClick={() => setSelectedAsset(a)}
                      >
                        <span className="request-asset-option-id">{a.entity_id || a.serial_number || `Asset #${a.id}`}</span>
                        <span className="request-asset-option-meta">
                          {a.assign_to ? `Assigned to: ${a.assign_to}` : "Unassigned"}
                          {a.dept ? ` • ${a.dept}` : ""}
                        </span>
                      </button>
                    ))}
                  </div>
                )}
                {selectedAsset && (
                  <span className="field-hint">
                    Selected: <b>{selectedAsset.entity_id || selectedAsset.serial_number}</b>
                  </span>
                )}
              </div>
            )}

            <div className="uam-field">
              <label>Item Description</label>
              <input
                type="text"
                className="field-input"
                placeholder="e.g. Kingston 8GB DDR4 RAM"
                value={itemDescription}
                onChange={(e) => setItemDescription(e.target.value)}
              />
            </div>

            <div className="uam-field">
              <label>Quantity</label>
              <input
                type="number"
                min={1}
                className="field-input"
                value={quantity}
                onChange={(e) => setQuantity(e.target.value)}
              />
            </div>

            <div className="uam-field">
              <label>Reason *</label>
              <textarea
                className="field-input"
                rows={3}
                placeholder="Explain why this request is needed..."
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                required
              />
            </div>

            {error && <span className="field-error">{error}</span>}

            <div className="uam-modal-actions">
              <button type="button" className="uam-btn uam-btn--cancel" onClick={onClose} disabled={isSubmitting}>
                Cancel
              </button>
              <button type="submit" className="uam-btn uam-btn--save" disabled={isSubmitting}>
                {isSubmitting ? "Submitting..." : "Submit Request"}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
