import { useState, useEffect } from "react";
import { ArrowLeftRight, X } from "lucide-react";
import "../styles/admin.css";
import { useAuth } from "../context/AuthContext";
import { mutationService } from "../services/mutationService";
import { apiClient } from "../services/apiClient";
import { CATEGORY_OPTIONS } from "../constants/resourceCategories";

const MUTATION_TYPES = ["Assign", "Transfer", "Return", "Repair", "Retire"];

function fieldChangeLabel(from, to) {
  const f = from || "-";
  const t = to || "-";
  if (f === t) return f;
  return `${f} → ${t}`;
}

export default function AssetMutations() {
  const { isAdmin } = useAuth();
  const [mutations, setMutations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [showModal, setShowModal] = useState(false);

  // --- form state (Record Mutation) ---
  const [category, setCategory] = useState("");
  const [subCategory, setSubCategory] = useState("");
  const [assetQuery, setAssetQuery] = useState("");
  const [assetOptions, setAssetOptions] = useState([]);
  const [selectedAsset, setSelectedAsset] = useState(null);
  const [searching, setSearching] = useState(false);
  const [mutationType, setMutationType] = useState("Transfer");
  const [toAssignTo, setToAssignTo] = useState("");
  const [toPcName, setToPcName] = useState("");
  const [toDept, setToDept] = useState("");
  const [toLocation, setToLocation] = useState("");
  const [reason, setReason] = useState("");
  const [mutationDate, setMutationDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [formError, setFormError] = useState("");
  const [isSaving, setIsSaving] = useState(false);

  async function load() {
    setLoading(true);
    try {
      const rows = await mutationService.list();
      setMutations(rows);
    } catch (err) {
      setError(err.message || "Failed to load mutation history.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  function resetForm() {
    setCategory("");
    setSubCategory("");
    setAssetQuery("");
    setAssetOptions([]);
    setSelectedAsset(null);
    setMutationType("Transfer");
    setToAssignTo("");
    setToPcName("");
    setToDept("");
    setToLocation("");
    setReason("");
    setMutationDate(new Date().toISOString().slice(0, 10));
    setFormError("");
  }

  function openModal() {
    resetForm();
    setShowModal(true);
  }

  async function searchAssets() {
    if (!category || !subCategory) {
      setFormError("Please select a category and sub-category first.");
      return;
    }
    setSearching(true);
    setFormError("");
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
      setFormError(err.message || "Failed to search assets.");
    } finally {
      setSearching(false);
    }
  }

  function selectAsset(asset) {
    setSelectedAsset(asset);
    // Prefill "to" fields dengan nilai SAAT INI dari asset yang dipilih,
    // supaya admin tinggal ubah yang perlu berubah saja.
    setToAssignTo(asset.assign_to || "");
    setToPcName(asset.pc_name || "");
    setToDept(asset.dept || "");
    setToLocation(asset.location || "");
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setFormError("");
    if (!selectedAsset) {
      setFormError("Please search and select an asset first.");
      return;
    }
    setIsSaving(true);
    try {
      await mutationService.create({
        assetId: selectedAsset.id,
        mutationType,
        toAssignTo,
        toPcName,
        toDept,
        toLocation,
        reason,
        mutationDate,
      });
      setShowModal(false);
      load();
    } catch (err) {
      setFormError(err.message || "Failed to record mutation.");
    } finally {
      setIsSaving(false);
    }
  }

  const subCategoryOptions = category ? CATEGORY_OPTIONS[category] || [] : [];

  return (
    <div className="uam-page">
      <header className="uam-header">
        <h1 className="uam-title">Asset Mutation History</h1>
      </header>
      <div className="uam-header-rule" />

      <section className="uam-panel stagger-item">
        <div className="uam-panel-header-row">
          <h2 className="uam-panel-title">
            <ArrowLeftRight size={20} />
            Movement Log
          </h2>
          {isAdmin && (
            <button type="button" className="btn-add-dashboard" onClick={openModal}>
              Record Mutation
            </button>
          )}
        </div>

        {error && <span className="field-error">{error}</span>}

        <div className="uam-table-wrap">
          <table className="uam-table">
            <thead>
              <tr>
                <th>Date</th>
                <th>Asset</th>
                <th>Type</th>
                <th>Assign To</th>
                <th>PC Name</th>
                <th>Department</th>
                <th>Location</th>
                <th>Reason</th>
                <th>Processed By</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={9} className="uam-empty-row">
                    Loading...
                  </td>
                </tr>
              ) : mutations.length === 0 ? (
                <tr>
                  <td colSpan={9} className="uam-empty-row">
                    No mutation history yet.
                  </td>
                </tr>
              ) : (
                mutations.map((m) => (
                  <tr key={m.id}>
                    <td>{m.mutationDate}</td>
                    <td>
                      <b>{m.assetLabel}</b>
                      <br />
                      <span style={{ fontSize: "0.78rem", color: "#888" }}>
                        {m.category} • {m.subCategory}
                      </span>
                    </td>
                    <td>{m.mutationType}</td>
                    <td>{fieldChangeLabel(m.fromAssignTo, m.toAssignTo)}</td>
                    <td>{fieldChangeLabel(m.fromPcName, m.toPcName)}</td>
                    <td>{fieldChangeLabel(m.fromDept, m.toDept)}</td>
                    <td>{fieldChangeLabel(m.fromLocation, m.toLocation)}</td>
                    <td>{m.reason || "-"}</td>
                    <td>{m.processedBy || "-"}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>

      {showModal && (
        <div className="uam-modal-overlay" onClick={() => setShowModal(false)}>
          <div className="uam-modal" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <div className="uam-modal-header-row">
              <h2 className="uam-modal-title">Record Mutation</h2>
              <button type="button" className="uam-modal-close" onClick={() => setShowModal(false)} aria-label="Close">
                <X size={18} />
              </button>
            </div>
            <div className="uam-modal-rule" />

            <form className="field-group" onSubmit={handleSubmit} noValidate>
              <div className="request-modal-grid">
                <div className="uam-field">
                  <label>Category *</label>
                  <select
                    value={category}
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
                    disabled={!category}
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

              <div className="uam-field">
                <label>Asset *</label>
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
                        onClick={() => selectAsset(a)}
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

              <div className="uam-field">
                <label>Mutation Type *</label>
                <select value={mutationType} onChange={(e) => setMutationType(e.target.value)}>
                  {MUTATION_TYPES.map((t) => (
                    <option key={t} value={t}>
                      {t}
                    </option>
                  ))}
                </select>
              </div>

              <div className="request-modal-grid">
                <div className="uam-field">
                  <label>Assign To</label>
                  <input type="text" className="field-input" value={toAssignTo} onChange={(e) => setToAssignTo(e.target.value)} />
                </div>
                <div className="uam-field">
                  <label>PC Name</label>
                  <input type="text" className="field-input" value={toPcName} onChange={(e) => setToPcName(e.target.value)} />
                </div>
                <div className="uam-field">
                  <label>Department</label>
                  <input type="text" className="field-input" value={toDept} onChange={(e) => setToDept(e.target.value)} />
                </div>
                <div className="uam-field">
                  <label>Location</label>
                  <input type="text" className="field-input" value={toLocation} onChange={(e) => setToLocation(e.target.value)} />
                </div>
              </div>

              <div className="uam-field">
                <label>Mutation Date</label>
                <input
                  type="date"
                  className="field-input"
                  value={mutationDate}
                  onChange={(e) => setMutationDate(e.target.value)}
                />
              </div>

              <div className="uam-field">
                <label>Reason</label>
                <textarea
                  className="field-input"
                  rows={3}
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  placeholder="e.g. Moved to Finance dept due to workstation upgrade"
                />
              </div>

              {formError && <span className="field-error">{formError}</span>}

              <div className="uam-modal-actions">
                <button type="button" className="uam-btn uam-btn--cancel" onClick={() => setShowModal(false)} disabled={isSaving}>
                  Cancel
                </button>
                <button type="submit" className="uam-btn uam-btn--save" disabled={isSaving}>
                  {isSaving ? "Saving..." : "Save Mutation"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
