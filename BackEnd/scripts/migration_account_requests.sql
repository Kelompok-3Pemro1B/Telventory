-- Migrasi: Sistem Pengajuan Akun (ganti self-register -> request + admin create)
-- ---------------------------------------------------------------------------
-- Cara pakai: Supabase Dashboard -> SQL Editor -> New query -> paste -> Run.
-- Aman dijalankan ulang (semua pakai IF NOT EXISTS).

-- 1) Tabel baru untuk pengajuan akun (nama, email, departemen saja —
--    TIDAK ada password, TIDAK langsung membuat akun Supabase Auth).
CREATE TABLE IF NOT EXISTS account_requests (
    id           BIGSERIAL PRIMARY KEY,
    full_name    TEXT NOT NULL,
    email        TEXT NOT NULL,
    department   TEXT NOT NULL,
    status       TEXT NOT NULL DEFAULT 'pending', -- 'pending' | 'approved' | 'declined'
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_account_requests_status ON account_requests (status);

-- Cegah orang yang sama mengajukan berkali-kali selagi masih pending.
CREATE UNIQUE INDEX IF NOT EXISTS uniq_account_requests_pending_email
    ON account_requests (email)
    WHERE status = 'pending';

-- 2) Kolom baru di `users`: flag wajib ganti password setelah login
--    pertama kali (dipakai buat munculin popup "Segera ganti password").
ALTER TABLE users ADD COLUMN IF NOT EXISTS must_change_password BOOLEAN NOT NULL DEFAULT false;

-- Catatan: `users.password_hash` sudah TIDAK dipakai lagi sejak proyek ini
-- pindah ke Supabase Auth (password disimpan & divalidasi oleh Supabase,
-- bukan tabel `users`). Kalau kolomnya masih NOT NULL di database kamu dan
-- bikin error saat insert, jalankan salah satu dari ini:
--   ALTER TABLE users ALTER COLUMN password_hash DROP NOT NULL;
--   -- atau, kalau memang mau bersih-bersih:
--   ALTER TABLE users DROP COLUMN IF EXISTS password_hash;

-- 3) Sistem sekarang HANYA punya 2 level akses: "Admin" dan "Staff"
--    (ditampilkan di frontend sebagai "admin"/"user") — role
--    "Superuser" dan fitur "Request Admin Access" sudah dihapus dari
--    aplikasi. Baris lama yang rolenya masih "Superuser" perlu
--    disamakan jadi "Admin" di sini, supaya akun itu TIDAK terkunci
--    keluar dari Admin Portal begitu kode baru dipasang.
UPDATE users SET role = 'Admin' WHERE role ILIKE 'superuser';

-- Kolom `admin_request_status` (kalau ada, dari fitur Request Admin
-- Access yang lama) sudah tidak dipakai kode manapun lagi. Aman
-- dihapus, atau biarkan saja (tidak mengganggu apa-apa).
-- ALTER TABLE users DROP COLUMN IF EXISTS admin_request_status;
