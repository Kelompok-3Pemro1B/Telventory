# Cara Pasang — Laporan Mutasi & CSV Kolom Terisi Saja

Tidak ada migrasi SQL untuk perubahan ini — cukup copy-timpa 5 file di
zip ini, lalu jalankan seperti biasa.

---

## 1. Laporan sekarang bisa lihat Mutasi juga

Dropdown **"Export Data"** di Dashboard sekarang punya 2 opsi baru:
- **"Unduh Laporan Mutasi (PDF)"** — laporan PDF resmi (ReportLab),
  kolomnya: Date, Item, Category/Sub, Type, From Dept, To Dept,
  Requested By, Approved By, Status — **persis sama** dengan yang
  tampil di panel Asset Mutation Dashboard, supaya datanya tidak
  pernah beda antara yang dilihat di layar dan yang di-print.
- **"Asset Mutation (CSV)"** — versi CSV-nya, pakai data yang sudah
  ke-load di Dashboard (tidak fetch ulang ke server).

Laporan aset yang lama ("Unduh Laporan (PDF)") tetap ada, cuma
namanya diperjelas jadi **"Unduh Laporan Aset (PDF)"** supaya jelas
bedanya dari laporan mutasi.

Backend: endpoint `/api/reports/generate` sekarang menerima parameter
`report_type` (`assets` default, atau `mutations`) — 1 endpoint yang
sama, tinggal beda sumber data & kolomnya di dalam.

## 2. CSV sekarang cuma nampilin kolom yang ada isinya

**Sebelumnya**: semua CSV export (baik dari tiap halaman aset lewat
tombol Export CSV, maupun dari Dashboard) menampilkan **SEMUA** kolom
mentah dari database — termasuk yang kosong di semua baris (bikin CSV
penuh kolom kosong yang tidak berguna).

**Sekarang**: kolom CSV dihitung otomatis dengan 2 aturan, di 1 tempat
terpusat (`utils/csv.js`), berlaku ke **SEMUA** export CSV di seluruh
aplikasi sekaligus (tidak perlu ubah satu-satu per halaman):
1. **Kolom teknis selalu dibuang** — `id` (angka internal database)
   dan `photo` (data gambar, tidak berguna di CSV).
2. **Kolom yang kosong di SEMUA baris dibuang** — kalau ada 1 baris
   saja yang punya isi di kolom itu, kolomnya tetap dipertahankan;
   yang dibuang cuma kolom yang benar-benar kosong total.

Ini otomatis berlaku ke tombol Export CSV di semua 21 halaman aset
(SSD, HDD, Peripherals, dst — persis "pilihan di assetnya" yang kamu
maksud) DAN export CSV per-kategori di Dashboard, karena semuanya
lewat fungsi `downloadCsv()` yang sama.

---

## Yang sudah dicek
- Backend: `python -m py_compile` lolos, uji import penuh aplikasi
  (`import app.main`) — 24 route ter-registrasi termasuk
  `/api/reports/generate` yang sudah diperluas.
- Frontend: `eslint` 0 error, `npm run build` sukses.
- Logika filter kolom CSV sudah diuji manual dengan data contoh
  (kolom kosong-total terbuang, kolom sebagian-kosong tetap
  dipertahankan, `id`/`photo` selalu terbuang) — hasilnya sesuai
  yang diharapkan.
- **Belum** dites end-to-end ke Supabase project asli kamu (perlu
  data & kredensial kamu) — coba dulu di environment development,
  terutama unduh PDF/CSV mutasi dan cek isi CSV-nya di halaman aset
  yang datanya banyak kolom kosong.
