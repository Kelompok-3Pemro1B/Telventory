-- Migrasi: Hapus modul Purchase Order & Vendor
-- ---------------------------------------------------------------------------
-- Cara pakai: Supabase Dashboard -> SQL Editor -> New query -> paste -> Run.
--
-- CATATAN: kalau ada PO yang statusnya sudah "Received" (artinya sudah
-- menambah unit ke master_assets), unit-unit itu TETAP ADA di
-- master_assets setelah migrasi ini -- yang dihapus cuma tabel
-- purchase_orders/purchase_order_items/vendors-nya sendiri, bukan aset
-- yang sudah kadung tercatat sebagai stok. Migrasi ini AMAN dari sisi
-- itu, tapi TIDAK BISA di-undo (drop table menghapus semua riwayat PO
-- & vendor permanen) -- backup dulu datanya via Table Editor -> Export
-- kalau riwayat itu masih mau disimpan.

DROP TABLE IF EXISTS purchase_order_items;
DROP TABLE IF EXISTS purchase_orders;
DROP TABLE IF EXISTS vendors;
