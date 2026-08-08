import { Download } from "lucide-react";
import { downloadCsv } from "../utils/csv";

/**
 * CsvToolsBar
 * ------------------------------------------------------------------
 * Toolbar Export CSV. Dipakai di semua halaman asset agar perilakunya
 * konsisten.
 *
 * "Import CSV" (bulk insert dari file) SUDAH DIHAPUS per permintaan —
 * penambahan aset sekarang hanya lewat "Add Asset".
 *
 * Tombol "Request" SUDAH DIPINDAH dari sini ke ujung baris judul
 * "Master Tabel Data [X]" masing-masing halaman — lihat
 * MasterTableSectionHeader.jsx.
 *
 * Props:
 *  - data: array baris yang sedang tampil (untuk Export)
 *  - exportFileName: nama file dasar untuk hasil export
 */
export default function CsvToolsBar({ data = [], exportFileName = "export" }) {
  function handleExport() {
    if (!data || data.length === 0) {
      alert("No data to export.");
      return;
    }
    const columns = Array.from(
      data.reduce((set, row) => {
        Object.keys(row).forEach((k) => {
          if (k !== "photo") set.add(k);
        });
        return set;
      }, new Set())
    );
    downloadCsv(`${exportFileName}-${Date.now()}`, data, columns);
  }

  return (
    <button className="btn-add-dashboard" onClick={handleExport}>
      <Download size={18} />
      Export CSV
    </button>
  );
}
