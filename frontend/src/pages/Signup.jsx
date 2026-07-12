import { Eye, EyeOff, LockKeyhole, Mail, UserRound } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { registerUser } from "../services/authService";


function validate(values) {
  if (!values.username.trim()) return "Full name is required.";
  if (!values.email.trim()) return "Email is required.";
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(values.email)) return "Enter a valid email address.";
  if (values.password.length < 8) return "Password must be at least 8 characters.";
  if (values.password !== values.confirmPassword) return "Passwords do not match.";
  return "";
}


export default function Signup() {
  const navigate = useNavigate();
  const [values, setValues] = useState({
    username: "",
    email: "",
    password: "",
    confirmPassword: "",
  });
  const [visible, setVisible] = useState({ password: false, confirmPassword: false });
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(false);

  function updateField(event) {
    const { name, value } = event.target;
    setValues((current) => ({ ...current, [name]: value }));
    setError("");
    setSuccess("");
  }

  async function handleSubmit(event) {
    event.preventDefault();
    const validationError = validate(values);

    if (validationError) {
      setError(validationError);
      return;
    }

    setLoading(true);
    setError("");
    setSuccess("");

    try {
      await registerUser({
        username: values.username,
        email: values.email,
        password: values.password,
      });
      setSuccess("Account created with $100000 virtual balance. Redirecting to login...");
      window.setTimeout(() => navigate("/", { replace: true }), 900);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  function toggleVisibility(field) {
    setVisible((current) => ({ ...current, [field]: !current[field] }));
  }

  return (
    <main className="auth-page">
      <section className="auth-panel wide" aria-label="Sign up">
        <div className="auth-brand">
          <span className="auth-brand-mark">100K</span>
          <div>
            <h1>Create Account</h1>
            <p>Start with $100000 virtual capital and a clean trading ledger.</p>
          </div>
        </div>

        <form className="auth-form" onSubmit={handleSubmit} noValidate>
          {error && <div className="auth-alert error">{error}</div>}
          {success && <div className="auth-alert success">{success}</div>}

          <label className="auth-field">
            <span>Full Name</span>
            <div className="auth-input-wrap">
              <UserRound size={18} aria-hidden="true" />
              <input
                type="text"
                name="username"
                value={values.username}
                onChange={updateField}
                placeholder="Your full name"
                autoComplete="name"
              />
            </div>
          </label>

          <label className="auth-field">
            <span>Email</span>
            <div className="auth-input-wrap">
              <Mail size={18} aria-hidden="true" />
              <input
                type="email"
                name="email"
                value={values.email}
                onChange={updateField}
                placeholder="you@example.com"
                autoComplete="email"
              />
            </div>
          </label>

          <label className="auth-field">
            <span>Password</span>
            <div className="auth-input-wrap">
              <LockKeyhole size={18} aria-hidden="true" />
              <input
                type={visible.password ? "text" : "password"}
                name="password"
                value={values.password}
                onChange={updateField}
                placeholder="At least 8 characters"
                autoComplete="new-password"
              />
              <button
                className="auth-icon-button"
                type="button"
                onClick={() => toggleVisibility("password")}
                aria-label={visible.password ? "Hide password" : "Show password"}
                title={visible.password ? "Hide password" : "Show password"}
              >
                {visible.password ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </label>

          <label className="auth-field">
            <span>Confirm Password</span>
            <div className="auth-input-wrap">
              <LockKeyhole size={18} aria-hidden="true" />
              <input
                type={visible.confirmPassword ? "text" : "password"}
                name="confirmPassword"
                value={values.confirmPassword}
                onChange={updateField}
                placeholder="Repeat password"
                autoComplete="new-password"
              />
              <button
                className="auth-icon-button"
                type="button"
                onClick={() => toggleVisibility("confirmPassword")}
                aria-label={visible.confirmPassword ? "Hide password" : "Show password"}
                title={visible.confirmPassword ? "Hide password" : "Show password"}
              >
                {visible.confirmPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </label>

          <button className="auth-submit" type="submit" disabled={loading}>
            {loading ? "Creating Account..." : "Create Account"}
          </button>
        </form>

        <p className="auth-switch">
          Already registered? <Link to="/">Login</Link>
        </p>
      </section>
    </main>
  );
}
