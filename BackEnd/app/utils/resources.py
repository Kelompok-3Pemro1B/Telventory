"""
utils/resources.py
------------------------------------------------------------------
Daftar resmi seluruh resource inventory yang didukung backend, port
1:1 dari server/resources.js (backend Node.js lama). Key HARUS sama
persis dengan `storageKey` yang dipakai di masing-masing
src/services/*AssetService.js (lihat createCrudService(storageKey)).

RESOURCE_LABELS dipakai untuk kartu "Low Stock Alert" di dashboard
dan sebagai nama kategori pada laporan PDF (app/routers/reports.py).
------------------------------------------------------------------
"""

RESOURCES: set[str] = {
    "ramAssets",
    "batteryAssets",
    "ssdAssets",
    "hddAssets",
    "flashdiskAssets",
    "keyboardAssets",
    "comboAssets",
    "webcamAssets",
    "headphoneAssets",
    "multiportUsbAssets",
    "hubAdaptorAssets",
    "hdmiPortAssets",
    "mswAssets",
    "mouseAssets",
    "dongleWifiAssets",
    "networkPortAssets",
    "fortiSwitchAssets",
    "tabletAssets",
    "castAssets",
    "printerAssets",
    "upsAssets",
    "pcAssets",
}


def is_valid_resource(resource: str) -> bool:
    return resource in RESOURCES


# Label yang enak dibaca manusia, dipakai di dashboard & laporan PDF.
RESOURCE_LABELS: dict[str, str] = {
    "ssdAssets": "SSD",
    "hddAssets": "HDD",
    "flashdiskAssets": "Flashdisk",
    "ramAssets": "RAM",
    "batteryAssets": "Battery NB",
    "keyboardAssets": "Keyboard",
    "comboAssets": "Combo (Keyboard+Mouse)",
    "webcamAssets": "Webcam",
    "headphoneAssets": "Headphone",
    "multiportUsbAssets": "Multiport USB",
    "hubAdaptorAssets": "Hub/Adaptor",
    "hdmiPortAssets": "HDMI Port",
    "mswAssets": "Mouse+Keyboard (MSW)",
    "mouseAssets": "Mouse",
    "dongleWifiAssets": "Dongle WiFi",
    "networkPortAssets": "Network Port",
    "fortiSwitchAssets": "FortiSwitch",
    "tabletAssets": "Tablet",
    "castAssets": "Cast Device",
    "printerAssets": "Printer",
    "upsAssets": "UPS",
    "pcAssets": "PC & Workstation",
}

# Pengelompokan kategori -> daftar resource, port dari
# src/constants/resourceCategories.js (dipakai dashboard & laporan).
CATEGORY_MAP: dict[str, list[str]] = {
    "Storage Management": ["ssdAssets", "hddAssets", "flashdiskAssets"],
    "Hardware & Components": ["ramAssets", "batteryAssets"],
    "Peripherals & Accessories": [
        "keyboardAssets",
        "comboAssets",
        "webcamAssets",
        "headphoneAssets",
        "multiportUsbAssets",
        "hubAdaptorAssets",
        "hdmiPortAssets",
        "mswAssets",
        "mouseAssets",
    ],
    "Network Infrastructure": ["dongleWifiAssets", "networkPortAssets", "fortiSwitchAssets"],
    "Devices & Office Output": ["tabletAssets", "castAssets", "printerAssets", "upsAssets"],
}

LOW_STOCK_THRESHOLD = 5

# ---------------------------------------------------------------------
# RESOURCE_TABLE_MAP
# ---------------------------------------------------------------------
# Tabel `master_assets` di Supabase TIDAK punya kolom "resource" — yang
# ada adalah `category` + `sub_category` (+ kadang `sub_sub`) untuk
# membedakan jenis aset.
#
# NILAI DI BAWAH INI DIAMBIL LANGSUNG DARI DATA ASLI DI SUPABASE (hasil
# export CSV kamu), BUKAN dari tebakan/kode frontend — termasuk semua
# typo yang memang ada di datanya ("Dogle Wi-Fi" bukan "Dongle Wi-Fi",
# "Network Part" bukan "Network Port", "Fortiswitch" huruf kecil, dst).
# Backend SELALU menulis nilai persis ini setiap kali membuat baris baru
# (create/bulk-restock), jadi form di frontend boleh kirim
# apa saja di field category/subCategory — akan ditimpa otomatis oleh
# nilai yang benar di sini, supaya data baru selalu konsisten dengan
# data lama.
#
# Kalau ternyata sebuah halaman masih menampilkan data kosong padahal
# ada datanya di Supabase, cek dulu dengan query ini di SQL Editor:
#   SELECT DISTINCT category, sub_category, sub_sub FROM master_assets;
# lalu bandingkan & perbaiki baris yang bersangkutan di bawah.
#
# Field opsional per resource:
#   - "sub_sub"        : hanya baris dengan sub_sub PERSIS ini yang masuk
#                         resource ini.
#   - "exclude_sub_sub" : baris dengan sub_sub PERSIS nilai ini DIKELUARKAN
#                         dari resource ini.
#   - Kalau keduanya tidak diisi, sub_sub bebas apa saja / tidak
#     dipakai untuk filter (mis. networkPortAssets: sub_sub-nya boleh
#     "Access Point"/"Converter"/"Switch"/apa pun, tetap 1 resource yang
#     sama — sub_sub di sana murni data tambahan per baris, bukan
#     pembeda kategori).
# ---------------------------------------------------------------------
RESOURCE_TABLE_MAP: dict[str, dict[str, str]] = {
    "pcAssets": {"category": "List PC & Workstation", "sub_category": "PC"},
    "ramAssets": {"category": "Hardware & Components", "sub_category": "RAM"},
    "batteryAssets": {"category": "Hardware & Components", "sub_category": "Battery NB"},
    "ssdAssets": {"category": "Storage Management", "sub_category": "SSD"},
    # Fitur "HDD Health" (laporan kondisi HDD terpisah) sudah dihapus —
    # hddAssets sekarang menampung SEMUA baris HDD apa adanya, termasuk
    # baris lama yang dulu ditandai sub_sub="Health" (tidak lagi
    # disaring keluar).
    "hddAssets": {"category": "Storage Management", "sub_category": "HDD"},
    "flashdiskAssets": {"category": "Storage Management", "sub_category": "Flashdisk"},
    "keyboardAssets": {"category": "Peripherals & Accessories", "sub_category": "Keyboard"},
    "comboAssets": {"category": "Peripherals & Accessories", "sub_category": "Combo"},
    "webcamAssets": {"category": "Peripherals & Accessories", "sub_category": "Webcam"},
    "headphoneAssets": {"category": "Peripherals & Accessories", "sub_category": "Headphone"},
    # Belum ada contoh datanya di Supabase saat ini — nilai di bawah
    # masih asumsi, cek lagi kalau halaman "Multiport USB" kosong.
    "multiportUsbAssets": {"category": "Peripherals & Accessories", "sub_category": "Multiport USB"},
    "hubAdaptorAssets": {"category": "Peripherals & Accessories", "sub_category": "Hub / Adapter"},
    "hdmiPortAssets": {"category": "Peripherals & Accessories", "sub_category": "HDMIPort"},
    "mswAssets": {"category": "Peripherals & Accessories", "sub_category": "MSW"},
    "mouseAssets": {"category": "Peripherals & Accessories", "sub_category": "MS"},
    "dongleWifiAssets": {"category": "Network Infrastructure", "sub_category": "Dogle Wi-Fi"},
    "networkPortAssets": {"category": "Network Infrastructure", "sub_category": "Network Part"},
    "fortiSwitchAssets": {"category": "Network Infrastructure", "sub_category": "Fortiswitch"},
    "tabletAssets": {"category": "Devices & Office Output", "sub_category": "Tablet"},
    "castAssets": {"category": "Devices & Office Output", "sub_category": "Cast"},
    "printerAssets": {"category": "Devices & Office Output", "sub_category": "Printer"},
    "upsAssets": {"category": "Devices & Office Output", "sub_category": "UPS"},
}


def get_table_location(resource: str) -> dict[str, str]:
    """category + sub_category (+ sub_sub/exclude_sub_sub) asli di
    master_assets untuk 1 resource."""
    return RESOURCE_TABLE_MAP[resource]


def location_matches(loc: dict[str, str], category: str | None, sub_category: str | None, sub_sub: str | None) -> bool:
    """True kalau 1 baris master_assets (category/sub_category/sub_sub)
    termasuk resource yang lokasinya `loc`."""
    if (category or "").strip() != loc["category"] or (sub_category or "").strip() != loc["sub_category"]:
        return False
    row_sub_sub = (sub_sub or "").strip()
    if "sub_sub" in loc:
        return row_sub_sub.lower() == loc["sub_sub"].strip().lower()
    if "exclude_sub_sub" in loc:
        return row_sub_sub.lower() != loc["exclude_sub_sub"].strip().lower()
    return True


def resource_from_table_location(category: str | None, sub_category: str | None, sub_sub: str | None = None) -> str | None:
    """Kebalikan dari get_table_location: dari (category, sub_category,
    sub_sub) 1 baris, cari tahu ini termasuk resource key yang mana."""
    for resource, loc in RESOURCE_TABLE_MAP.items():
        if location_matches(loc, category, sub_category, sub_sub):
            return resource
    return None
