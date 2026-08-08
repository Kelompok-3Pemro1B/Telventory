import { useState } from "react";
import { ClipboardPlus } from "lucide-react";
import RequestModal from "./RequestModal";

/**
 * MasterTableSectionHeader
 * ------------------------------------------------------------------
 * Baris judul "Master Tabel Data [X]" di tiap halaman aset, dengan
 * tombol "Request" di UJUNG (kanan) baris yang sama — bukan lagi di
 * toolbar atas bareng Export CSV.
 *
 * Props:
 *  - icon: komponen ikon (lucide-react), opsional
 *  - iconSize: default 22
 *  - title: teks judul, mis. "Master Tabel Data Printer"
 *  - titleClassName: class asli halaman (mis. "printer-section-title")
 *    supaya styling warna/font ikon+teks tetap sama seperti sebelumnya
 *  - category / subCategory: buat prefill form Request
 * ------------------------------------------------------------------
 */
export default function MasterTableSectionHeader({
  icon: Icon,
  iconSize = 22,
  title,
  titleClassName,
  category,
  subCategory,
}) {
  const [showRequest, setShowRequest] = useState(false);

  return (
    <div className="master-table-header-row">
      <h2 className={titleClassName}>
        {Icon && <Icon size={iconSize} />}
        {title}
      </h2>

      <button type="button" className="btn-add-dashboard master-table-request-btn" onClick={() => setShowRequest(true)}>
        <ClipboardPlus size={18} />
        Request
      </button>

      <RequestModal
        open={showRequest}
        onClose={() => setShowRequest(false)}
        category={category}
        subCategory={subCategory}
      />
    </div>
  );
}
