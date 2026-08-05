import { useState } from "react";
import { FaEye, FaEyeSlash } from "react-icons/fa";
import { authService } from "../services/authService";
import { useAuth } from "../context/AuthContext";
import "../styles/forceChangePassword.css";

/**
 * ForceChangePasswordModal.jsx
 * ------------------------------------------------------------------
 * Muncul otomatis (lewat MainLayout.jsx) kapan pun user.mustChangePassword
 * === true — yaitu tepat setelah admin membuatkan akun baru dengan
 * password default. TIDAK BISA di-dismiss tanpa mengganti password
 * (tidak ada tombol close/backdrop-click), satu-satunya jalan keluar
 * selain ganti password adalah logout.
 * ------------------------------------------------------------------
 */
export default function ForceChangePasswordModal() {
  const { user, updateProfile, logout } = useAuth();
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPass, setShowPass] = useState(false);
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  if (!user?.mustChangePassword) return null;

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");

    if (!password || !confirmPassword) {
      setError("Please fill in both password fields.");
      return;
    }
    if (password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    if (/^[A-Za-z]+$/.test(password)) {
      setError("Password cannot be letters only — add a number or symbol too.");
      return;
    }
    if (password === "telventory123") {
      setError("Please choose a password different from the default one.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setIsSubmitting(true);
    try {
      await authService.updatePassword({ password });
      await authService.markPasswordChanged();
      updateProfile({ mustChangePassword: false });
    } catch (err) {
      setError(err.message || "Failed to update password.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="fcp-overlay">
      <div className="fcp-card">
        <h2 className="fcp-title">Secure Your Account</h2>
        <p className="fcp-subtitle">
          You're signing in with a default password. Please set a new password
          before continuing.
        </p>

        <form className="field-group" onSubmit={handleSubmit} noValidate>
          <div className="field-wrap">
            <label className="field-label">New Password</label>
            <div className="input-icon-wrap">
              <input
                type={showPass ? "text" : "password"}
                className="field-input"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoFocus
              />
              <button type="button" className="toggle-pass" onClick={() => setShowPass(!showPass)}>
                {showPass ? <FaEyeSlash color="#000" /> : <FaEye color="#000" />}
              </button>
            </div>
            <span className="field-hint">
              Min. 8 characters, and not letters-only — add at least one number or symbol.
            </span>
          </div>

          <div className="field-wrap">
            <label className="field-label">Confirm New Password</label>
            <input
              type={showPass ? "text" : "password"}
              className="field-input"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
            />
          </div>

          {error && <span className="field-error">{error}</span>}

          <button type="submit" className="btn-primary" disabled={isSubmitting}>
            {isSubmitting ? "Updating..." : "Update Password"}
          </button>

          <button type="button" className="fcp-logout-link" onClick={logout}>
            Log out instead
          </button>
        </form>
      </div>
    </div>
  );
}
