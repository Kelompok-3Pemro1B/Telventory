import { useState, useEffect } from "react";
import "../styles/dashboard.css";
import "../styles/admin.css";
import {
  BarChart3,
  ClipboardList,
  TriangleAlert,
  Download,
  FileText,
  FileSpreadsheet,
  PackageX,
  PackageMinus,
  Package,
} from "lucide-react";
import PageHeader from "../components/PageHeader";
import NotFoundState from "../components/NotFoundState";
import { dashboardService } from "../services/dashboardService";

const getBarColor = (pct) => {
  if (pct <= 30) return "#FF0000";
  if (pct <= 60) return "#FFEA00";
  return "#32CD32"; 
};

const getStockSeverity = (sisa) => {
  const numeric = parseInt(sisa, 10) || 0;
  if (numeric <= 1) {
    return { level: "critical", label: "Critical", color: "#E53935", bg: "#FDECEC", icon: PackageX };
  }
  if (numeric <= 3) {
    return { level: "warning", label: "Warning", color: "#FF9920", bg: "#FFF3E0", icon: PackageMinus };
  }
  return { level: "Monitor", label: "Monitor", color: "#D6A100", bg: "#FFFBEA", icon: Package };
};

function formatTimeAgo(time) {
  const seconds = Math.floor((Date.now() - time) / 1000);
  if (seconds < 60) return "Just now";
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60)
    return `${minutes} minute${minutes > 1 ? "s" : ""} ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24)
    return `${hours} hour${hours > 1 ? "s" : ""} ago`;
  const days = Math.floor(hours / 24);
  return `${days} day${days > 1 ? "s" : ""} ago`;
}

export default function Dashboard() {
  const [search, setSearch] = useState("");
  const [summaryCards, setSummaryCards] = useState([]);
  const [bars, setBars] = useState([]);
  const [assetMutations, setAssetMutations] = useState([]);
  const [lowStock, setLowStock] = useState([]);
  const [loading, setLoading] = useState(true);
  const [historyModal, setHistoryModal] = useState(null);
  const [showLowStockModal, setShowLowStockModal] = useState(false);
  const [showExportMenu, setShowExportMenu] = useState(false);
  const [isDownloadingReport, setIsDownloadingReport] = useState(false);
  const [isDownloadingMutationReport, setIsDownloadingMutationReport] = useState(false);

  useEffect(() => {
    let isMounted = true;

    async function loadDashboard() {
      setLoading(true);
      const [summary, categoryBars, mutationList, lowStockList] = await Promise.all([
        dashboardService.getSummary(),
        dashboardService.getCategoryBars(),
        dashboardService.getAssetMutations(),
        dashboardService.getLowStock(),
      ]);

      if (!isMounted) return;
      setSummaryCards(summary);
      setBars(categoryBars);
      setAssetMutations(mutationList);
      setLowStock(lowStockList);
      setLoading(false);
    }

    loadDashboard();
    return () => {
      isMounted = false;
    };
  }, []);

  const keyword = search.trim().toLowerCase();
  const filteredMutations = assetMutations.filter((item) => {
    const searchTarget = `
      ${item.itemName}
      ${item.category}
      ${item.subCategory}
      ${item.mutationType}
      ${item.requestedBy}
      ${item.approvedBy}
      ${item.fromDepartment}
      ${item.toDepartment}
      ${item.status}
    `.toLowerCase();

    return searchTarget.includes(keyword);
  });
  const filteredLowStock = lowStock.filter((item) =>
    item.name.toLowerCase().includes(keyword)
  );
  const filteredBars = bars.filter((item) =>
    item.label.toLowerCase().includes(keyword)
  );

  const hasResult =
    filteredBars.length > 0 ||
    filteredMutations.length > 0 ||
    filteredLowStock.length > 0;

  const exportMenus = [
    { id: "all", label: "All Assets" },
    { id: "pc", label: "PC & Workstation" },
    { id: "storage", label: "Storage Management" },
    { id: "hardware", label: "Hardware & Components" },
    { id: "peripherals", label: "Peripherals & Accessories" },
    { id: "network", label: "Network Infrastructure" },
    { id: "devices", label: "Devices & Office Output" },
  ];

  function openHistory(type) {
    setHistoryModal(type);
  }

  function closeHistory() {
    setHistoryModal(null);
  }

  async function handleExport(category) {
    try {
      await dashboardService.exportReport(category);
      setShowExportMenu(false);
    } catch (err) {
      alert(err.message || "Failed to export report.");
    }
  }

  async function handleDownloadReport() {
    setIsDownloadingReport(true);
    try {
      await dashboardService.downloadReport();
      setShowExportMenu(false);
    } catch (err) {
      alert(err.message || "Failed to download PDF report.");
    } finally {
      setIsDownloadingReport(false);
    }
  }

  async function handleDownloadMutationReport() {
    setIsDownloadingMutationReport(true);
    try {
      await dashboardService.downloadMutationReport();
      setShowExportMenu(false);
    } catch (err) {
      alert(err.message || "Failed to download mutation PDF report.");
    } finally {
      setIsDownloadingMutationReport(false);
    }
  }

  function handleExportMutationsCsv() {
    dashboardService.exportMutationsCsv(assetMutations);
    setShowExportMenu(false);
  }

  return (
    <>
      <PageHeader search={search} onSearchChange={setSearch} />

      {loading ? (
        <p className="dash-loading-text">Loading dashboard...</p>
      ) : hasResult ? (
        <>
          <div className="dashboard-top">
            <div className="dashboard-title">
              <h1 className="dash-title">Dashboard</h1>
            </div>
            <div className="dashboardsummary-grid">
              {summaryCards.map((c) => (
                <div key={c.label} className="dashboardsummary-card stagger-item">
                  <div className="dashboardsummary-bar" style={{ background: c.color }} />
                  <p className="dashboardsummary-label">{c.label}</p>
                  <p className="dashboardsummary-value">{c.value}</p>
                </div>
              ))}
            </div>
            <div className="dashboard-actions" style={{ gap: "10px" }}>
            <button
              className="btn-add-dashboard"
              onClick={() => setShowExportMenu(!showExportMenu)}
            >
              <Download size={18}/>
              Export Data
            </button>
            {showExportMenu && (
              <div className="export-dropdown" >
              <button
                className="export-dropdown-item"
                onClick={() => handleDownloadReport()}
                disabled={isDownloadingReport}
              >
                <FileText size={16} />
                <span>{isDownloadingReport ? "Preparing PDF..." : "Unduh Laporan Aset (PDF)"}</span>
              </button>
              <button
                className="export-dropdown-item"
                onClick={() => handleDownloadMutationReport()}
                disabled={isDownloadingMutationReport}
              >
                <FileText size={16} />
                <span>{isDownloadingMutationReport ? "Preparing PDF..." : "Unduh Laporan Mutasi (PDF)"}</span>
              </button>
              <button
                className="export-dropdown-item"
                onClick={handleExportMutationsCsv}
              >
                <FileSpreadsheet size={16} />
                <span>Asset Mutation (CSV)</span>
              </button>
              {exportMenus.map((menu) => (
                <button
                  key={menu.id}
                  className="export-dropdown-item"
                  onClick={() => handleExport(menu.id)}
                >
                  <FileSpreadsheet size={16} />
                  <span>{menu.label} (CSV)</span>
                </button>
              ))}
              </div>
            )}
          </div>
        </div>

          <section className="section viz-section stagger-item">
            <h2 className="section-title">
              <BarChart3 size={22} />
              Visualisation Quick Summary
            </h2>
            <div className="bar-list">
              {filteredBars.map((b) => (
                <div key={b.label} className="bar-row">
                  <p className="bar-label">{b.label}</p>
                  <div className="bar-track">
                    <div
                      className="bar-fill"
                      style={{ width: `${b.pct}%`, background: getBarColor(b.pct) }}
                    />
                  </div>
                  <span className="bar-pct" style={{ color: getBarColor(b.pct) }}>
                    {b.pct}%
                  </span>
                </div>
              ))}
            </div>
          </section>

          <div className="bottom-grid">
            <section className="section activities-section stagger-item">
              <div className="section-header-row">
                <h2 className="section-title" style={{ marginBottom: 0 }}>
                  <ClipboardList size={22} />
                  Asset Mutation
                </h2>
                <button
                  className="activity-badge"
                  style={{
                    background: "#24437C",
                    border: "none",
                    cursor: "pointer",
                  }}
                  onClick={() => openHistory("all")}
                >
                  All
                </button>
              </div>
              <div className="activity-list">
                {filteredMutations.slice(0, 3).map((m, i, arr) => (
                  <div key={m.id ?? i} className="activity-item">
                    <button
                      className="activity-badge"
                      style={{
                        background: m.color,
                        border: "none",
                        cursor: "pointer",
                      }}
                      onClick={() => openHistory(m.status.toLowerCase())}
                    >
                      {m.status}
                    </button>
                    <div className="activity-content">
                      <div className="activity-row">
                        <p className="activity-title">
                          {m.itemName} — {m.mutationType}
                        </p>
                        <small className="activity-meta">{formatTimeAgo(m.createdAt)}</small>
                      </div>
                      <div className="activity-row">
                        <p className="activity-description">
                          {m.category} / {m.subCategory} • {m.fromDepartment} → {m.toDepartment}
                        </p>
                        <small className="activity-user">
                          {m.requestedBy}
                          {m.approvedBy ? ` → ${m.approvedBy}` : ""}
                        </small>
                      </div>
                    </div>
                    {i < arr.length - 1 && <hr className="activity-divider" />}
                  </div>
                ))}
              </div>
            </section>

            <section className="section lowstock-section stagger-item">
              <div className="section-header-row">
                <h2 className="section-title" style={{ marginBottom: 0 }}>
                  <TriangleAlert size={22} />
                  Low Stock Alert
                </h2>
                <button
                  className="activity-badge"
                  style={{ background: "#24437C", border: "none", cursor: "pointer" }}
                  onClick={() => setShowLowStockModal(true)}
                >
                  All
                </button>
              </div>
              <ol className="lowstock-list">
                {filteredLowStock.slice(0, 3).map((item) => {
                  const severity = getStockSeverity(item.sisa);
                  const Icon = severity.icon;
                  return (
                    <li
                      key={item.id}
                      className={`lowstock-item lowstock-item--${severity.level}`}
                      style={{ background: severity.bg }}
                    >
                      <div className="lowstock-icon" style={{ background: severity.color }}>
                        <Icon size={18} color="#fff" />
                      </div>
                      <div className="lowstock-info">
                        <span className="lowstock-name">{item.name}</span>
                        <span className="lowstock-sisa" style={{ color: severity.color }}>
                          Sisa: {item.sisa}
                        </span>
                      </div>
                      <span className="lowstock-tag" style={{ color: severity.color, borderColor: severity.color }}>
                        {severity.label}
                      </span>
                    </li>
                  );
                })}
              </ol>
            </section>
          </div>
        </>
      ) : (
        <NotFoundState />
      )}

      {historyModal && (
        <div
          className="dash-modal-overlay"
          onClick={closeHistory}
        >
          <div
            className="dash-modal-box"
            onClick={(e) => e.stopPropagation()}
            style={{
              width: "95vw",
              maxWidth: "1400px",
            }}
          >
            <div className="dash-modal-header">
              <h2 className="dash-modal-title">
                {historyModal === "all"
                  ? "Asset Mutation History"
                  : `${historyModal.charAt(0).toUpperCase() + historyModal.slice(1)} Mutations`}
              </h2>
              <button
                className="dash-modal-close"
                onClick={closeHistory}
              >
                ×
              </button>
            </div>
            <div className="dash-modal-body">
              <div className="uam-table-wrap">
                <table className="uam-table">
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Item</th>
                      <th>Category</th>
                      <th>Type</th>
                      <th>From Dept</th>
                      <th>To Dept</th>
                      <th>Requested By</th>
                      <th>Approved By</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {assetMutations
                      .filter(
                        (item) =>
                          historyModal === "all" ||
                          item.status.toLowerCase() === historyModal
                      )
                      .map((item) => (
                        <tr key={item.id}>
                          <td>{new Date(item.createdAt).toLocaleDateString()}</td>
                          <td>{item.itemName}</td>
                          <td>
                            {item.category}
                            <br />
                            <span style={{ fontSize: "0.78rem", color: "#888" }}>{item.subCategory}</span>
                          </td>
                          <td>{item.mutationType}</td>
                          <td>{item.fromDepartment}</td>
                          <td>{item.toDepartment}</td>
                          <td>{item.requestedBy || "-"}</td>
                          <td>{item.approvedBy || "-"}</td>
                          <td>
                            <span className="activity-badge" style={{ background: item.color }}>
                              {item.status}
                            </span>
                          </td>
                        </tr>
                      ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      )}
      {showLowStockModal && (
        <div className="dash-modal-overlay" onClick={() => setShowLowStockModal(false)}>
          <div
            className="dash-modal-box"
            onClick={(e) => e.stopPropagation()}
            style={{ maxWidth: "600px" }}
          >
            <div className="dash-modal-header">
              <h2 className="dash-modal-title">Low Stock Alert — All Items</h2>
              <button className="dash-modal-close" onClick={() => setShowLowStockModal(false)}>
                ×
              </button>
            </div>
            <div className="dash-modal-body">
              {lowStock.length === 0 ? (
                <p>No low stock items.</p>
              ) : (
                <ol className="lowstock-list">
                  {lowStock.map((item) => {
                    const severity = getStockSeverity(item.sisa);
                    const Icon = severity.icon;
                    return (
                      <li
                        key={item.id}
                        className={`lowstock-item lowstock-item--${severity.level}`}
                        style={{ background: severity.bg }}
                      >
                        <div className="lowstock-icon" style={{ background: severity.color }}>
                          <Icon size={18} color="#fff" />
                        </div>
                        <div className="lowstock-info">
                          <span className="lowstock-name">{item.name}</span>
                          <span className="lowstock-sisa" style={{ color: severity.color }}>
                            Sisa: {item.sisa}
                          </span>
                        </div>
                        <span className="lowstock-tag" style={{ color: severity.color, borderColor: severity.color }}>
                          {severity.label}
                        </span>
                      </li>
                    );
                  })}
                </ol>
              )}
            </div>
          </div>
        </div>
      )}
    </>
  );
}
