import { useState, useEffect } from "react";
import { ClipboardList, X } from "lucide-react";
import "../styles/admin.css";
import { useAuth } from "../context/AuthContext";
import { requestService } from "../services/requestService";
import RequestModal from "../components/RequestModal";

function statusBadgeClass(status) {
  if (status === "Approved") return "uam-status-badge--admin";
  if (status === "Rejected") return "uam-status-badge--reject";
  return "uam-status-badge--guest";
}

export default function Requests() {
  const { isAdmin, user } = useAuth();
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [showNewRequest, setShowNewRequest] = useState(false);
  const [pendingActionId, setPendingActionId] = useState(null);

  // Modal review (approve/reject) khusus admin, supaya bisa isi catatan.
  const [reviewTarget, setReviewTarget] = useState(null); // { id, action: 'approve'|'reject' }
  const [reviewNote, setReviewNote] = useState("");

  async function load() {
    setLoading(true);
    try {
      const rows = await requestService.list(statusFilter ? { status: statusFilter } : {});
      setRequests(rows);
    } catch (err) {
      setError(err.message || "Failed to load requests.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter]);

  function openReview(id, action) {
    setReviewTarget({ id, action });
    setReviewNote("");
  }

  async function submitReview() {
    if (!reviewTarget) return;
    setPendingActionId(reviewTarget.id);
    try {
      if (reviewTarget.action === "approve") {
        await requestService.approve(reviewTarget.id, reviewNote);
      } else {
        await requestService.reject(reviewTarget.id, reviewNote);
      }
      setReviewTarget(null);
      load();
    } catch (err) {
      alert(err.message || "Failed to process this request.");
    } finally {
      setPendingActionId(null);
    }
  }

  return (
    <div className="uam-page">
      <header className="uam-header">
        <h1 className="uam-title">{isAdmin ? "Asset Requests" : "My Requests"}</h1>
      </header>
      <div className="uam-header-rule" />

      <section className="uam-panel stagger-item">
        <div className="uam-panel-header-row">
          <h2 className="uam-panel-title">
            <ClipboardList size={20} />
            {isAdmin ? "All Requests" : `Requests by ${user?.name || "you"}`}
          </h2>

          <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
            <select
              className="field-input"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              style={{ width: 160 }}
            >
              <option value="">All Status</option>
              <option value="Pending">Pending</option>
              <option value="Approved">Approved</option>
              <option value="Rejected">Rejected</option>
            </select>
            <button type="button" className="btn-add-dashboard" onClick={() => setShowNewRequest(true)}>
              New Request
            </button>
          </div>
        </div>

        {error && <span className="field-error">{error}</span>}

        <div className="uam-table-wrap">
          <table className="uam-table">
            <thead>
              <tr>
                <th>Date</th>
                <th>Type</th>
                <th>Category</th>
                <th>Item</th>
                <th>From Dept</th>
                <th>To Dept</th>
                <th>Reason</th>
                <th>Qty</th>
                {isAdmin && <th>Requested By</th>}
                <th>Status</th>
                {isAdmin && <th>Action</th>}
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={isAdmin ? 11 : 9} className="uam-empty-row">
                    Loading...
                  </td>
                </tr>
              ) : requests.length === 0 ? (
                <tr>
                  <td colSpan={isAdmin ? 11 : 9} className="uam-empty-row">
                    No requests found.
                  </td>
                </tr>
              ) : (
                requests.map((r) => (
                  <tr key={r.id}>
                    <td>{r.createdAt ? new Date(r.createdAt).toLocaleDateString() : "-"}</td>
                    <td>{r.requestType}</td>
                    <td>
                      {r.category}
                      <br />
                      <span style={{ fontSize: "0.78rem", color: "#888" }}>{r.subCategory}</span>
                    </td>
                    <td>
                      {r.itemDescription || "-"}
                      {r.relatedAssetLabel && (
                        <>
                          <br />
                          <span style={{ fontSize: "0.78rem", color: "#888" }}>Asset: {r.relatedAssetLabel}</span>
                        </>
                      )}
                    </td>
                    <td>{r.fromDepartment || "-"}</td>
                    <td>{r.toDepartment || "-"}</td>
                    <td style={{ maxWidth: 220, whiteSpace: "normal" }}>{r.reason || "-"}</td>
                    <td>{r.quantity}</td>
                    {isAdmin && (
                      <td>
                        {r.requestedByName}
                        <br />
                        <span style={{ fontSize: "0.78rem", color: "#888" }}>{r.department || "-"}</span>
                      </td>
                    )}
                    <td>
                      <span className={`uam-status-badge ${statusBadgeClass(r.status)}`}>{r.status.toUpperCase()}</span>
                      {r.status !== "Pending" && r.reviewNote && (
                        <div style={{ fontSize: "0.78rem", color: "#888", marginTop: 4 }}>"{r.reviewNote}"</div>
                      )}
                    </td>
                    {isAdmin && (
                      <td>
                        {r.status === "Pending" ? (
                          <div className="uam-action-buttons">
                            <button
                              type="button"
                              className="uam-btn uam-btn--approve"
                              onClick={() => openReview(r.id, "approve")}
                              disabled={pendingActionId === r.id}
                            >
                              APPROVE
                            </button>
                            <button
                              type="button"
                              className="uam-btn uam-btn--reject"
                              onClick={() => openReview(r.id, "reject")}
                              disabled={pendingActionId === r.id}
                            >
                              REJECT
                            </button>
                          </div>
                        ) : (
                          <span style={{ fontSize: "0.78rem", color: "#888" }}>by {r.reviewedByName || "-"}</span>
                        )}
                      </td>
                    )}
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>

      <RequestModal open={showNewRequest} onClose={() => { setShowNewRequest(false); load(); }} />

      {reviewTarget && (
        <div className="uam-modal-overlay" onClick={() => setReviewTarget(null)}>
          <div className="uam-modal" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <div className="uam-modal-header-row">
              <h2 className="uam-modal-title">
                {reviewTarget.action === "approve" ? "Approve Request" : "Reject Request"}
              </h2>
              <button type="button" className="uam-modal-close" onClick={() => setReviewTarget(null)} aria-label="Close">
                <X size={18} />
              </button>
            </div>
            <div className="uam-modal-rule" />

            <div className="uam-field">
              <label>Note (optional)</label>
              <textarea
                className="field-input"
                rows={3}
                value={reviewNote}
                onChange={(e) => setReviewNote(e.target.value)}
                placeholder={
                  reviewTarget.action === "approve"
                    ? "Any note for this approval..."
                    : "Reason for rejecting this request..."
                }
              />
            </div>

            {reviewTarget.action === "approve" && (
              <p style={{ fontSize: "0.85rem", color: "#888", lineHeight: 1.5 }}>
                For Replacement/Return requests, approving this will immediately return the related
                asset to the warehouse (unassigned) and appear automatically in the Asset
                Mutation feed on the Dashboard.
              </p>
            )}

            <div className="uam-modal-actions">
              <button type="button" className="uam-btn uam-btn--cancel" onClick={() => setReviewTarget(null)}>
                Cancel
              </button>
              <button
                type="button"
                className={reviewTarget.action === "approve" ? "uam-btn uam-btn--save" : "uam-btn uam-btn--reject"}
                onClick={submitReview}
                disabled={pendingActionId === reviewTarget.id}
              >
                {reviewTarget.action === "approve" ? "Confirm Approve" : "Confirm Reject"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
