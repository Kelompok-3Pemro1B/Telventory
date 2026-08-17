-- Migrasi: Asset Mutation dipindah jadi otomatis dari Request Workflow
-- ---------------------------------------------------------------------------
-- Cara pakai: Supabase Dashboard -> SQL Editor -> New query -> paste -> Run.
--
-- Latar belakang: sebelumnya ada 2 sistem terpisah -- "Asset Mutations"
-- (halaman sendiri, dicatat MANUAL oleh admin) dan "Requests" (alur
-- pengajuan/approval). Sekarang keduanya digabung: begitu sebuah
-- request di-approve, datanya OTOMATIS dianggap sebagai catatan mutasi
-- -- tidak ada lagi input manual terpisah. Tabel `asset_mutations`
-- yang lama jadi tidak dipakai lagi.

-- 1) Kolom baru di asset_requests: departemen ASAL dan TUJUAN, dihitung
--    OTOMATIS oleh backend saat request dibuat (bukan diisi manual):
--      - New Installation : from = NULL (belum ada unit), to = departemen pemohon
--      - Replacement/Return : from = departemen aset yang bersangkutan SAAT INI,
--                              to = NULL (kembali ke gudang)
ALTER TABLE asset_requests ADD COLUMN IF NOT EXISTS from_department TEXT;
ALTER TABLE asset_requests ADD COLUMN IF NOT EXISTS to_department TEXT;

-- 2) Tabel asset_mutations LAMA (dari fitur "Record Mutation" manual)
--    sudah tidak dipakai kode manapun lagi -- aman di-drop.
--    CATATAN: ini permanen, riwayat mutasi manual yang lama (kalau ada)
--    akan hilang. Backup dulu via Table Editor -> Export kalau perlu.
DROP TABLE IF EXISTS asset_mutations;
