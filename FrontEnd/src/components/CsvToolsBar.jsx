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
 * Kolom CSV-nya TIDAK dihitung manual di sini lagi — cukup kirim data
 * mentahnya ke downloadCsv(), dan utils/csv.js otomatis membuang kolom
 * teknis (id/photo) serta kolom yang kosong di semua baris. Lihat
 * resolveColumns() di utils/csv.js.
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
    downloadCsv(`${exportFileName}-${Date.now()}`, data);
  }

  return (
    <button className="btn-add-dashboard" onClick={handleExport}>
      <Download size={18} />
      Export CSV
    </button>
  );
}
