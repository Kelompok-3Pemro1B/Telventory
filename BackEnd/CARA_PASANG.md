# Cara pasang: Sistem Pengajuan Akun (ganti self-register)

Struktur folder di dalam zip ini **sama persis** dengan struktur repo
`KP-PTTEL` — tinggal copy-timpa file yang namanya sama ke project kamu,
dan tambah file yang baru.

## 1. File BARU (belum ada di repo, tinggal tambahkan)
- `BackEnd/scripts/migration_account_requests.sql`
- `BackEnd/app/services/email_service.py`
- `BackEnd/app/routers/account_requests.py`
- `FrontEnd/src/pages/RequestAccount.jsx`
- `FrontEnd/src/components/ForceChangePasswordModal.jsx`
- `FrontEnd/src/styles/forceChangePassword.css`

## 2. File yang DIUBAH (timpa yang lama)
- `BackEnd/app/core/config.py`
- `BackEnd/app/models/user.py`
- `BackEnd/app/utils/user_normalize.py`
- `BackEnd/app/core/deps.py`
- `BackEnd/app/routers/auth.py`
- `BackEnd/app/routers/users.py`
- `BackEnd/app/main.py`
- `FrontEnd/src/services/authService.js`
- `FrontEnd/src/App.jsx`
- `FrontEnd/src/pages/Login.jsx`
- `FrontEnd/src/layouts/MainLayout.jsx`
- `FrontEnd/src/pages/Admin.jsx`

## 3. File yang DIHAPUS
- `FrontEnd/src/pages/Register.jsx` (sudah tidak dipakai, diganti
  `RequestAccount.jsx`)

## 4. Jalankan migrasi SQL
Buka Supabase Dashboard project kamu -> SQL Editor -> paste isi
`BackEnd/scripts/migration_account_requests.sql` -> Run.

Ini akan:
- Membuat tabel `account_requests` (nama, email, departemen, status).
- Menambah kolom `users.must_change_password` (default `false`).

## 5. Setup email (Resend — paling gampang)
1. Daftar gratis di https://resend.com (tier gratis: 3.000 email/bulan,
   100/hari — lebih dari cukup untuk internal tool).
2. Ambil API key dari dashboard Resend.
3. Tambahkan ke `BackEnd/.env`:
   ```
   RESEND_API_KEY=re_xxxxxxxxxxxx
   EMAIL_FROM=Telventory Systems <onboarding@resend.dev>
   FRONTEND_URL=http://localhost:5173
   ```
   `onboarding@resend.dev` adalah alamat default Resend yang bisa
   langsung dipakai tanpa verifikasi domain dulu (cocok buat testing).
   Kalau nanti mau pakai email domain kantor sendiri (mis.
   `noreply@pttel.co.id`), tinggal verifikasi domain itu di dashboard
   Resend, lalu ganti `EMAIL_FROM`.
4. Kalau `RESEND_API_KEY` belum diisi, aplikasi tetap jalan normal —
   cuma email-nya di-skip (dicatat di log server), jadi aman untuk
   development.

## 6. Alur baru setelah ini terpasang
1. User buka `/request-account` -> isi Nama, Email, Departemen (tanpa
   password) -> submit -> masuk ke tabel `account_requests` (status
   `pending`) -> semua Admin/Superuser aktif dapat email notifikasi.
2. Admin buka Admin Portal -> lihat pengajuan di panel "Pending Account
   Requests" -> klik **APPROVE**.
3. Saat approve: backend baru membuat akun Supabase Auth dengan
   password default `telventory123`, membuat baris di `users`
   (`must_change_password = true`), dan mengirim email ke user berisi
   email + password tsb.
4. User login pertama kali dengan password default -> begitu masuk
   dashboard, langsung muncul popup **"Secure Your Account"** yang
   memaksa ganti password sebelum bisa memakai aplikasi (tidak bisa
   ditutup, kecuali logout). Setelah ganti password, popup tidak
   muncul lagi di login-login berikutnya.

## 7. Yang TIDAK berubah
- Fitur "Request Admin Access" (user yang minta naik jadi admin) tetap
  sama persis seperti sebelumnya — itu beda alur dari registrasi.
- Login, forgot password, reset password tetap lewat Supabase Auth
  langsung dari frontend seperti sebelumnya.

## 8. Sudah dicek
- Semua file Python baru/ubahan lolos `python -m py_compile` (sintaks
  valid).
- Semua file frontend baru/ubahan lolos `eslint` dan `npm run build`
  (build production sukses, tidak ada error import/compile).
- **Belum** dites end-to-end ke Supabase project beneran (butuh kredensial
  kamu) — jadi tetap coba dulu di environment development sebelum
  dipakai produksi, terutama alur approve -> kirim email -> login ->
  ganti password.
