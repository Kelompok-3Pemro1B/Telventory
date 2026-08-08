-- Migrasi: Asset Mutation History, Request Workflow, Purchase Order & Vendor
-- ---------------------------------------------------------------------------
-- Cara pakai: Supabase Dashboard -> SQL Editor -> New query -> paste -> Run.
-- Aman dijalankan ulang (semua pakai IF NOT EXISTS).

-- =====================================================================
-- 1) ASSET MUTATION HISTORY
-- =====================================================================
-- Mencatat setiap kali sebuah unit aset (RAM/SSD/dst) berpindah tangan:
-- siapa/apa yang pegang (assign_to), PC mana, departemen mana, lokasi
-- mana. Baris di sini TIDAK PERNAH diubah/dihapus setelah dibuat (append
-- only) — itulah yang membuatnya jadi audit trail.
CREATE TABLE IF NOT EXISTS asset_mutations (
    id              BIGSERIAL PRIMARY KEY,
    asset_id        BIGINT REFERENCES master_assets(id) ON DELETE SET NULL,
    -- Snapshot label aset (entity_id/serial) disimpan terpisah supaya
    -- riwayat tetap terbaca walau baris master_assets-nya suatu saat
    -- dihapus (asset_id jadi NULL, tapi asset_label tetap ada).
    asset_label     TEXT,
    category        TEXT,
    sub_category    TEXT,
    mutation_type   TEXT NOT NULL, -- 'Assign' | 'Transfer' | 'Return' | 'Repair' | 'Retire'
    from_assign_to  TEXT,
    to_assign_to    TEXT,
    from_pc_name    TEXT,
    to_pc_name      TEXT,
    from_dept       TEXT,
    to_dept         TEXT,
    from_location   TEXT,
    to_location     TEXT,
    reason          TEXT,
    processed_by    TEXT, -- nama admin yang memproses
    mutation_date   DATE NOT NULL DEFAULT CURRENT_DATE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_asset_mutations_asset_id ON asset_mutations (asset_id);
CREATE INDEX IF NOT EXISTS idx_asset_mutations_created_at ON asset_mutations (created_at DESC);

-- =====================================================================
-- 2) REQUEST WORKFLOW (New Installation / Replacement / Return)
-- =====================================================================
CREATE TABLE IF NOT EXISTS asset_requests (
    id                BIGSERIAL PRIMARY KEY,
    request_type      TEXT NOT NULL, -- 'New Installation' | 'Replacement' | 'Return'
    category          TEXT NOT NULL,
    sub_category      TEXT NOT NULL,
    item_description  TEXT,
    quantity          INTEGER NOT NULL DEFAULT 1,
    reason            TEXT,
    -- Diisi kalau request-nya soal aset yang SUDAH ada (Replacement/Return).
    -- Kosong untuk New Installation (belum ada unit fisiknya).
    related_asset_id  BIGINT REFERENCES master_assets(id) ON DELETE SET NULL,
    requested_by      BIGINT REFERENCES users(id) ON DELETE SET NULL,
    requested_by_name TEXT,
    department        TEXT,
    status            TEXT NOT NULL DEFAULT 'Pending', -- 'Pending' | 'Approved' | 'Rejected'
    reviewed_by_name  TEXT,
    review_note       TEXT,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    reviewed_at       TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_asset_requests_status ON asset_requests (status);
CREATE INDEX IF NOT EXISTS idx_asset_requests_requested_by ON asset_requests (requested_by);

-- =====================================================================
-- 3) PURCHASE ORDER & VENDOR
-- =====================================================================
CREATE TABLE IF NOT EXISTS vendors (
    id             BIGSERIAL PRIMARY KEY,
    name           TEXT NOT NULL,
    contact_person TEXT,
    phone          TEXT,
    email          TEXT,
    address        TEXT,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS purchase_orders (
    id                 BIGSERIAL PRIMARY KEY,
    po_number          TEXT NOT NULL UNIQUE,
    vendor_id          BIGINT REFERENCES vendors(id) ON DELETE SET NULL,
    status             TEXT NOT NULL DEFAULT 'Ordered', -- 'Ordered' | 'Received' | 'Cancelled'
    order_date         DATE NOT NULL DEFAULT CURRENT_DATE,
    estimated_arrival  DATE,
    received_at        TIMESTAMPTZ,
    notes              TEXT,
    created_by         TEXT, -- nama admin pembuat PO
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_purchase_orders_status ON purchase_orders (status);

CREATE TABLE IF NOT EXISTS purchase_order_items (
    id            BIGSERIAL PRIMARY KEY,
    po_id         BIGINT NOT NULL REFERENCES purchase_orders(id) ON DELETE CASCADE,
    category      TEXT NOT NULL,
    sub_category  TEXT NOT NULL,
    item_name     TEXT,
    brand         TEXT,
    quantity      INTEGER NOT NULL DEFAULT 1,
    unit_price    NUMERIC(14, 2) DEFAULT 0,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_po_items_po_id ON purchase_order_items (po_id);
