"""
services/email_service.py
------------------------------------------------------------------
Pengiriman email transaksional lewat Resend (https://resend.com) pakai
HTTP API langsung (via httpx, sudah ada di requirements.txt — tidak
perlu tambah dependency baru).

Dipakai untuk 2 hal saja:
  1. send_account_created_email  -> ke USER, isinya email login +
     password default, dikirim SAAT admin approve pengajuan akun.
  2. notify_admins_new_request   -> ke SEMUA Admin/Superuser aktif,
     isinya pemberitahuan ada pengajuan akun baru yang perlu ditinjau.

Kalau RESEND_API_KEY belum diisi di .env, fungsi-fungsi di bawah tidak
melempar error — cuma di-skip (di-print ke console) supaya development
lokal tanpa API key tetap bisa jalan tanpa email beneran terkirim.
------------------------------------------------------------------
"""
from typing import Iterable

import httpx

from app.core.config import settings

RESEND_ENDPOINT = "https://api.resend.com/emails"


def _send(to: list[str], subject: str, html: str) -> None:
    if not settings.resend_api_key:
        print(f"[email_service] RESEND_API_KEY belum diset — skip kirim email ke {to}: {subject}")
        return
    if not to:
        return

    try:
        httpx.post(
            RESEND_ENDPOINT,
            headers={"Authorization": f"Bearer {settings.resend_api_key}"},
            json={
                "from": settings.email_from,
                "to": to,
                "subject": subject,
                "html": html,
            },
            timeout=10,
        )
    except Exception as e:
        # Kegagalan kirim email TIDAK BOLEH menggagalkan alur utama
        # (approve akun / submit pengajuan) — cukup dicatat.
        print(f"[email_service] Gagal kirim email ke {to}: {e}")


def send_account_created_email(*, to_email: str, full_name: str, password: str) -> None:
    login_url = f"{settings.frontend_url.rstrip('/')}/"
    html = f"""
    <div style="font-family: Arial, sans-serif; max-width: 480px; margin: 0 auto;">
      <h2>Akun Telventory Systems Kamu Sudah Dibuat</h2>
      <p>Halo {full_name},</p>
      <p>Pengajuan akun kamu telah disetujui oleh admin. Berikut detail login kamu:</p>
      <table style="border-collapse: collapse; margin: 16px 0;">
        <tr><td style="padding: 4px 12px 4px 0;"><b>Email</b></td><td>{to_email}</td></tr>
        <tr><td style="padding: 4px 12px 4px 0;"><b>Password</b></td><td>{password}</td></tr>
      </table>
      <p>
        Untuk keamanan akun, kamu akan diminta mengganti password ini
        segera setelah login pertama kali.
      </p>
      <p><a href="{login_url}" style="background:#0b6b3a;color:#fff;padding:10px 18px;
         border-radius:6px;text-decoration:none;">Masuk ke Telventory Systems</a></p>
      <p style="color:#888; font-size:12px;">
        Kalau kamu tidak merasa mengajukan akun ini, abaikan email ini.
      </p>
    </div>
    """
    _send([to_email], "Akun Telventory Systems Kamu Sudah Dibuat", html)


def notify_admins_new_request(*, admin_emails: Iterable[str], requester_name: str, requester_email: str, requester_department: str) -> None:
    admin_emails = list(admin_emails)
    if not admin_emails:
        return

    admin_url = f"{settings.frontend_url.rstrip('/')}/admin"
    html = f"""
    <div style="font-family: Arial, sans-serif; max-width: 480px; margin: 0 auto;">
      <h2>Pengajuan Akun Baru</h2>
      <p>Ada pengajuan akun baru yang menunggu persetujuan kamu:</p>
      <table style="border-collapse: collapse; margin: 16px 0;">
        <tr><td style="padding: 4px 12px 4px 0;"><b>Nama</b></td><td>{requester_name}</td></tr>
        <tr><td style="padding: 4px 12px 4px 0;"><b>Email</b></td><td>{requester_email}</td></tr>
        <tr><td style="padding: 4px 12px 4px 0;"><b>Departemen</b></td><td>{requester_department}</td></tr>
      </table>
      <p><a href="{admin_url}" style="background:#0b6b3a;color:#fff;padding:10px 18px;
         border-radius:6px;text-decoration:none;">Tinjau di Admin Portal</a></p>
    </div>
    """
    _send(admin_emails, f"Pengajuan Akun Baru: {requester_name}", html)
