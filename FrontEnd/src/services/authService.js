import { supabase } from "../lib/supabaseClient";
import { apiClient } from "./apiClient";

/**
 * authService.js
 * ------------------------------------------------------------------
 * Login, forgot/reset password sekarang seluruhnya lewat Supabase Auth
 * langsung dari browser (supabase-js) — TIDAK lagi lewat backend
 * FastAPI untuk hal ini. Backend cuma dipakai untuk:
 *   - POST /auth/request-account -> catat pengajuan akun (nama, email,
 *                                    departemen) ke tabel `account_requests`.
 *                                    TIDAK membuat akun Supabase Auth di
 *                                    sini — itu baru terjadi saat admin
 *                                    approve lewat Admin Portal.
 *   - GET  /auth/me               -> ambil profil (nama, role, status, dst)
 *                                    berdasarkan token Supabase yang aktif
 *   - POST /auth/mark-password-changed -> tandai popup "ganti password
 *                                    default" tidak perlu muncul lagi
 * ------------------------------------------------------------------
 */
export const authService = {
  /**
   * Login ke Supabase Auth, lalu ambil profil dari backend (untuk tahu
   * role & status approval). Kalau akun masih "pending" (belum
   * di-approve admin), sesi langsung di-signOut lagi supaya user tidak
   * bisa "setengah login".
   */
  async login({ email, password }) {
    if (!email || !password) {
      throw new Error("Email and password are required.");
    }

    const { data, error } = await supabase.auth.signInWithPassword({
      email: email.trim().toLowerCase(),
      password,
    });

    if (error) {
      throw new Error(error.message || "Failed to sign in.");
    }

    try {
      const { user } = await apiClient.get("/auth/me");

      if (user.status === "pending") {
        await supabase.auth.signOut();
        throw new Error("Your account is still awaiting admin approval.");
      }

      return { user, session: data.session };
    } catch (err) {
      // Kalau gagal ambil profil (mis. baris di tabel users belum ada),
      // jangan tinggalkan sesi Supabase menggantung.
      await supabase.auth.signOut();
      throw err;
    }
  },

  /**
   * Ajukan akun (pengganti register lama): cuma kirim nama, email,
   * departemen — TIDAK ADA password di sini sama sekali. Backend cuma
   * mencatat pengajuan ini ke tabel `account_requests`; akun beneran
   * (Supabase Auth + password default) baru dibuat admin lewat Admin
   * Portal setelah pengajuan di-approve.
   */
  async requestAccount({ fullName, email, department }) {
    const missing = [];
    if (!fullName?.trim()) missing.push("Full name");
    if (!email?.trim()) missing.push("Email");
    if (!department?.trim()) missing.push("Department");
    if (missing.length > 0) {
      throw new Error(`${missing.join(", ")} ${missing.length > 1 ? "are" : "is"} required.`);
    }

    try {
      return await apiClient.post("/auth/request-account", { fullName, email, department });
    } catch (err) {
      const msg = (err.message || "").toLowerCase();
      if (msg.includes("already registered")) {
        throw new Error("This email is already registered. Please sign in instead.");
      }
      if (msg.includes("pending request")) {
        throw new Error("There is already a pending request for this email.");
      }
      throw err;
    }
  },

  /** Dipanggil TEPAT SETELAH updatePassword() sukses dari popup "Segera
   * ganti password", supaya popup itu tidak muncul lagi setelahnya. */
  async markPasswordChanged() {
    return apiClient.post("/auth/mark-password-changed");
  },

  async me() {
    return apiClient.get("/auth/me");
  },

  /** Kirim email berisi link reset password (Supabase yang kirim emailnya). */
  async sendResetLink({ email }) {
    if (!email) throw new Error("Email is required.");
    const redirectTo = `${window.location.origin}/update-password`;
    const { error } = await supabase.auth.resetPasswordForEmail(email.trim().toLowerCase(), {
      redirectTo,
    });
    if (error) throw new Error(error.message || "Failed to send reset link.");
    return { message: "Password reset link sent. Please check your email." };
  },

  /**
   * Dipanggil dari halaman /update-password SETELAH user klik link di
   * email. Supabase otomatis membuat sesi sementara dari link tsb
   * (lihat supabase.auth.onAuthStateChange -> event "PASSWORD_RECOVERY"),
   * jadi di sini kita cukup update password sesi yang sedang aktif.
   */
  async updatePassword({ password }) {
    if (!password) throw new Error("Password is required.");
    if (password.length < 8) {
      throw new Error("Password must be at least 8 characters.");
    }
    const { error } = await supabase.auth.updateUser({ password });
    if (error) throw new Error(error.message || "Failed to reset password.");
    return { message: "Password updated successfully." };
  },

  async logout() {
    await supabase.auth.signOut();
  },
};
