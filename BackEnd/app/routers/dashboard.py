from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from app.core.deps import get_current_user
from app.core.supabase_client import get_supabase
from app.models.user import PublicUser
from app.utils.resources import (
    CATEGORY_MAP,
    LOW_STOCK_THRESHOLD,
    RESOURCE_LABELS,
    RESOURCE_TABLE_MAP,
    resource_from_table_location,
)
from app.utils.status import is_in_store, is_in_use

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

TABLE = "master_assets"
REQUESTS_TABLE = "asset_requests"


@router.get("/summary")
async def dashboard_summary(user: PublicUser = Depends(get_current_user)):
    supabase = get_supabase()

    # Ambil kolom yang relevan saja dari SELURUH baris master_assets sekali
    # jalan, lalu semua penghitungan (total, per kategori, low stock,
    # in-use) dilakukan di memori supaya tidak berkali-kali round-trip.
    all_rows = (
        supabase.table(TABLE)
        .select("category, sub_category, sub_sub, condition, action")
        .execute()
        .data
        or []
    )

    total_count = len(all_rows)
    in_use_count = 0
    in_store_count = 0
    broken_count = 0

    counts_by_resource: dict[str, int] = {}
    in_use_by_resource: dict[str, int] = {}
    in_store_by_resource: dict[str, int] = {}

    for row in all_rows:
        resource = resource_from_table_location(
            row.get("category"), row.get("sub_category"), row.get("sub_sub")
        )
        if not resource:
            continue  # baris dengan category/sub_category/sub_sub yang tidak dikenal, abaikan

        # Bentuk dict "gaya API" (status = kolom action) supaya bisa dipakai
        # langsung oleh helper is_in_use/is_in_store di utils/status.py.
        as_api = {"status": row.get("action"), "condition": row.get("condition")}

        counts_by_resource[resource] = counts_by_resource.get(resource, 0) + 1

        if is_in_use(as_api):
            in_use_count += 1
            in_use_by_resource[resource] = in_use_by_resource.get(resource, 0) + 1

        if is_in_store(as_api):
            in_store_count += 1
            in_store_by_resource[resource] = in_store_by_resource.get(resource, 0) + 1

        # Device Broken: dihitung dari kolom `action` (nilainya salah satu
        # dari "IN USE" / "IN STORE" / "BROKEN"), bukan dari `condition`.
        if (row.get("action") or "").strip().upper() == "BROKEN":
            broken_count += 1

    # Low Stock Alert: kategori (di luar pcAssets, yang punya kartu sendiri)
    # dengan TOTAL STOK (seluruh aset resource itu di master_assets, apa
    # pun status action-nya -- IN USE/IN STORE/BROKEN) di bawah atau sama
    # dengan ambang batas (default <= 5 unit) -- TERMASUK stok yang
    # PERSIS 0, karena itu justru kondisi paling kritis.
    #
    # category/sub_category disertakan langsung (bukan cuma "resource")
    # karena dipakai frontend (dashboardService.restockItem) buat tau
    # baris ini harus di-restock ke kategori/sub-kategori mana di
    # master_assets.
    all_tracked_resources = {
        r
        for resources in CATEGORY_MAP.values()
        for r in resources
        if r != "pcAssets"
    }
    low_stock = []
    for resource in all_tracked_resources:
        count = counts_by_resource.get(resource, 0)
        if count <= LOW_STOCK_THRESHOLD:
            loc = RESOURCE_TABLE_MAP[resource]
            low_stock.append(
                {
                    "id": resource,
                    "name": RESOURCE_LABELS.get(resource, resource),
                    "sisa": f"{count} pcs",
                    "qty": count,
                    "deficit": LOW_STOCK_THRESHOLD - count,
                    "category": loc["category"],
                    "sub_category": loc["sub_category"],
                    "sub_sub": loc.get("sub_sub"),
                }
            )
    low_stock.sort(key=lambda item: item["qty"])

    summary_cards = [
        {"label": "Device Broken", "value": f"{broken_count} Pcs", "color": "#e53935"},
        {"label": "Device in Use", "value": f"{in_use_count} Pcs", "color": "#f5a623"},
        {"label": "Total Item", "value": f"{total_count} Pcs", "color": "#43a047"},
        {"label": "Device in Store", "value": f"{in_store_count} Pcs", "color": "#1e88e5"},
    ]

    # "Availability Percentage" per kategori = persentase unit yang
    # BELUM terpakai / masih tersedia di gudang (In Store), BUKAN yang
    # sedang dipakai (In Use) — sengaja dibalik dari sebelumnya supaya
    # sesuai namanya: makin tinggi persennya, makin banyak stok yang
    # masih available/siap pakai.
    category_bars = []
    for label, resources in CATEGORY_MAP.items():
        total = sum(counts_by_resource.get(r, 0) for r in resources)
        in_store = sum(in_store_by_resource.get(r, 0) for r in resources)
        pct = round((in_store / total) * 100) if total > 0 else 0
        category_bars.append({"label": label, "pct": pct})

    # "Asset Mutation" feed (dulu bernama "Recent Activities") -- diambil
    # LANGSUNG dari asset_requests, TIDAK ADA input manual terpisah lagi.
    # Setiap baris di sini SUDAH otomatis berisi: tanggal (createdAt),
    # nama item, kategori/sub-kategori, jenis (requestType), departemen
    # asal & tujuan, siapa yang mengajukan, siapa yang menyetujui, dan
    # status (Pending/Approved/Rejected/Completed) -- lihat perhitungan
    # from_department/to_department otomatis di routers/requests.py.
    #
    # Ditampilkan ke SEMUA user yang login (bukan cuma request miliknya
    # sendiri) karena ini menggantikan fungsi "papan aktivitas seluruh
    # perusahaan" yang sebelumnya dipegang tabel `activities`.
    requests_res = (
        supabase.table(REQUESTS_TABLE).select("*").order("id", desc=True).limit(30).execute()
    )
    request_rows = requests_res.data or []

    asset_ids = [r["related_asset_id"] for r in request_rows if r.get("related_asset_id")]
    label_by_id: dict[int, str] = {}
    if asset_ids:
        assets_res = supabase.table(TABLE).select("id, entity_id, serial_number").in_("id", asset_ids).execute()
        for a in assets_res.data or []:
            label_by_id[a["id"]] = a.get("entity_id") or a.get("serial_number") or f"Asset #{a['id']}"

    status_colors = {
        "Pending": "#f5a623",
        "Approved": "#1e88e5",
        "Rejected": "#e53935",
        "Completed": "#43a047",
    }

    asset_mutations = []
    for r in request_rows:
        created_at = r.get("created_at")
        try:
            created_at_ms = int(datetime.fromisoformat(created_at.replace("Z", "+00:00")).timestamp() * 1000)
        except (ValueError, AttributeError, TypeError):
            created_at_ms = int(datetime.now(timezone.utc).timestamp() * 1000)

        related_id = r.get("related_asset_id")
        item_name = label_by_id.get(related_id) if related_id else (r.get("item_description") or r.get("sub_category"))

        asset_mutations.append(
            {
                "id": r["id"],
                "createdAt": created_at_ms,
                "itemName": item_name,
                "category": r.get("category"),
                "subCategory": r.get("sub_category"),
                "mutationType": r.get("request_type"),
                "fromDepartment": r.get("from_department") or "-",
                "toDepartment": r.get("to_department") or "-",
                "requestedBy": r.get("requested_by_name"),
                "approvedBy": r.get("reviewed_by_name"),
                "status": r.get("status") or "Pending",
                "color": status_colors.get(r.get("status") or "Pending", "#888"),
            }
        )

    return {
        "summaryCards": summary_cards,
        "categoryBars": category_bars,
        "assetMutations": asset_mutations,
        "lowStock": low_stock,
    }
