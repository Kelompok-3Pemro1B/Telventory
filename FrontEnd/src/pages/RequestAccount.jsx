import { useState } from "react";
import { Link } from "react-router-dom";
import "../styles/auth.css";
import { authService } from "../services/authService";

/**
 * RequestAccount.jsx
 * ------------------------------------------------------------------
 * Menggantikan Register.jsx. User TIDAK membuat password sendiri di
 * sini — cuma mengajukan nama, email, dan departemen. Admin yang akan
 * membuatkan akunnya (dengan password default) lewat Admin Portal.
 * ------------------------------------------------------------------
 */
export default function RequestAccount() {
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [department, setDepartment] = useState("");
  const [agree, setAgree] = useState(true);
  const [error, setError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");

    if (!agree) {
      setError("You must agree to the processing of personal data.");
      return;
    }

    setIsSubmitting(true);
    try {
      const result = await authService.requestAccount({ fullName, email, department });
      setSuccessMessage(result.message);
    } catch (err) {
      setError(err.message || "Failed to submit account request.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="auth-layout register-layout page-enter">
      <div className="auth-right" style={{ borderRadius: "0 2rem 2rem 0" }}>
        <div className="auth-card">
          <h2 className="auth-title">Request an Account</h2>

          {successMessage ? (
            <div className="field-group">
              <p style={{ lineHeight: 1.6 }}>{successMessage}</p>
              <Link to="/" className="btn-primary" style={{ textAlign: "center", display: "block", textDecoration: "none" }}>
                Back to Sign In
              </Link>
            </div>
          ) : (
          <form className="field-group" onSubmit={handleSubmit} noValidate>
            <div className="field-wrap">
              <label className="field-label">Full Name *</label>
              <input
                type="text"
                className="field-input"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
              />
            </div>
            <div className="field-wrap">
              <label className="field-label">Email Address *</label>
              <input
                type="email"
                className="field-input"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
              <span className="field-hint">
                Your account details and default password will be sent here once approved.
              </span>
            </div>
            <div className="field-wrap">
              <label className="field-label">Department *</label>
              <input
                type="text"
                className="field-input"
                placeholder="e.g. MID, IT, EGD..."
                value={department}
                onChange={(e) => setDepartment(e.target.value)}
                required
              />
            </div>

            {error && <span className="field-error">{error}</span>}

            <label className="checkbox-row">
              <input type="checkbox" checked={agree} onChange={() => setAgree(!agree)} />
              <span>I agree to the processing of personal data</span>
            </label>

            <button type="submit" className="btn-primary" disabled={isSubmitting}>
              {isSubmitting ? "Submitting Request..." : "Submit Request"}
            </button>
          </form>
          )}

          {!successMessage && (
          <p className="auth-switch">
            Already Have An Account?{" "}
            <Link to="/" className="switch-link">
              Sign In
            </Link>
          </p>
          )}
        </div>
      </div>

      <div className="auth-left">
        <div className="auth-logo logo-right">
          <div className="logo-text text-right">
            <span className="logo-name">Telventory Systems</span>
            <span className="logo-sub">PT Tanjungenim Lestari Plup and Paper</span>
          </div>
          <img src="/logoaplikasi.svg" alt="Telventory Systems" className="logo-img" />
        </div>
        <div className="auth-hero">
          <h1>Join The Team!</h1>
          <p>Request an account and an admin will set it up for you</p>
        </div>
        <div className="auth-waves" />
      </div>
    </div>
  );
}
