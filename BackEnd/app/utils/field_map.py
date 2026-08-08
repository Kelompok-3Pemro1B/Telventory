"""
utils/field_map.py
------------------------------------------------------------------
Pemetaan antara nama kolom ASLI tabel Supabase `master_assets`
(snake_case, termasuk beberapa "typo" yang memang sudah ada di skema
aslinya: `manufacture` tanpa "r", `employed_name` bukan
`employee_name`) dan nama field camelCase yang SUDAH DIPAKAI DULUAN
oleh frontend (lihat `emptyForm` di tiap src/pages/*.jsx).

PENTING: frontend TIDAK diubah sama sekali. Semua penyesuaian nama
kolom vs nama field ada di sini, satu tempat, mudah diperbaiki kalau
ternyata ada kolom yang meleset.
------------------------------------------------------------------
"""
from typing import Any

# api_field (camelCase, persis seperti dipakai frontend) -> kolom asli
# di tabel master_assets.
GLOBAL_FIELD_MAP: dict[str, str] = {
    "id": "id",
    "entityId": "entity_id",
    "serialNumber": "serial_number",
    "category": "category",
    "subCategory": "sub_category",
    "subSub": "sub_sub",
    "condition": "condition",
    "lastCheckDate": "last_check_date",
    "year": "year",
    "dept": "dept",
    "health": "health",
    # Kolom DB namanya "action", tapi ini adalah konsep "status"
    # (IN USE / IN STORE / BROKEN) yang dipakai di seluruh halaman
    # frontend (lihat mis. RAM_STATUSES di ramAssetService.js).
    "status": "action",
    # Frontend menulis "manufactur" (tanpa "er") di banyak halaman
    # (PeripheralsWebcam.jsx, dst) — kolom DB-nya "manufacture" (tanpa
    # "r"). Keduanya sudah salah ketik sejak awal; disamakan apa adanya.
    "manufactur": "manufacture",
    "capacity": "capacity",
    "speed": "speed",
    "brand": "brand",
    "charger": "charger_tab",
    "case": "casing_tab",
    "mac": "mac",
    "port": "port",
    "type": "type",
    "size": "size",
    "location": "location",
    "deviceType": "device_type",
    "assignTo": "assign_to",
    "quantity": "quantity",
    "notes": "notes",
    "pcName": "pc_name",
    "employeeName": "employed_name",
    "pic": "pic",
    "username": "username",
    "photo": "photo",  # base64 data URI (mis. "data:image/png;base64,...") atau URL
    "createdAt": "created_at",
    "updatedAt": "updated_at",
}

# Field yang cuma dipakai di UI (warna badge, dsb) dan TIDAK disimpan ke
# database — jangan dianggap error kalau tidak ketemu kolomnya.
CLIENT_ONLY_FIELDS = {"badge"}

# Override PER RESOURCE: beberapa halaman memakai nama field yang beda
# untuk kolom Postgres yang SAMA persis.
RESOURCE_FIELD_ALIASES: dict[str, dict[str, str]] = {
    # HardwareRAM.jsx memakai field `entityPc` (bukan `pcName`) untuk
    # kolom pc_name -> "modul RAM ini terpasang di PC yang mana".
    "ramAssets": {"entityPc": "pc_name"},
}


def get_field_map(resource: str) -> dict[str, str]:
    """api_field -> db_column, untuk 1 resource tertentu (termasuk alias)."""
    mapping = dict(GLOBAL_FIELD_MAP)
    mapping.update(RESOURCE_FIELD_ALIASES.get(resource, {}))
    return mapping


def get_reverse_field_map(resource: str) -> dict[str, str]:
    """db_column -> api_field, untuk 1 resource tertentu (alias menang)."""
    reverse: dict[str, str] = {}
    for api_field, column in GLOBAL_FIELD_MAP.items():
        reverse[column] = api_field
    for api_field, column in RESOURCE_FIELD_ALIASES.get(resource, {}).items():
        reverse[column] = api_field
    return reverse


def to_db_row(resource: str, api_payload: dict[str, Any]) -> dict[str, Any]:
    """Konversi payload dari frontend (camelCase) -> row siap
    INSERT/UPDATE ke master_assets (nama kolom asli, snake_case)."""
    mapping = get_field_map(resource)
    row: dict[str, Any] = {}
    for api_field, value in api_payload.items():
        if api_field in CLIENT_ONLY_FIELDS or api_field in ("id", "createdAt", "updatedAt"):
            continue
        column = mapping.get(api_field)
        if column:
            row[column] = value
    return row


def to_api_dict(resource: str, db_row: dict[str, Any]) -> dict[str, Any]:
    """Konversi 1 baris master_assets (kolom asli) -> dict camelCase
    persis seperti yang diharapkan frontend."""
    reverse = get_reverse_field_map(resource)
    result: dict[str, Any] = {}
    for column, value in db_row.items():
        api_field = reverse.get(column)
        if api_field:
            result[api_field] = value
    return result
