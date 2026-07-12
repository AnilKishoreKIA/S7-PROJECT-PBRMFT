import { Eye, EyeOff, LockKeyhole, Mail } from "lucide-react";
import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { useAuth } from "../hooks/useAuth";


function validate(values) {
  if (!values.email.trim()) return "Email is required.";
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(values.email)) return "Enter a valid email address.";
  if (!values.password) return "Password is required.";
  return "";
}


export default function Login() {
  const navigate = useNavigate();
  const location = useLocation();
  const { login } = useAuth();
  const [values, setValues] = useState({ email: "", password: "", remember: true });
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const redirectTo = location.state?.from?.pathname || "/terminal";

  function updateField(event) {
    const { name, value, type, checked } = event.target;
    setValues((current) => ({
      ...current,
      [name]: type === "checkbox" ? checked : value,
    }));
    setError("");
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

    try {
      await login({ email: values.email, password: values.password });
      navigate(redirectTo, { replace: true });
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Login failed. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-panel" aria-label="Login">
        <div className="auth-brand">
          <span className="auth-brand-mark">BTC</span>
          <div>
            <h1>Welcome Back</h1>
            <p>Sign in to your crypto paper trading terminal.</p>
          </div>
        </div>

        <form className="auth-form" onSubmit={handleSubmit} noValidate>
          {error && <div className="auth-alert error">{error}</div>}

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
                required
              />
            </div>
          </label>

          <label className="auth-field">
            <span>Password</span>
            <div className="auth-input-wrap">
              <LockKeyhole size={18} aria-hidden="true" />
              <input
                type={showPassword ? "text" : "password"}
                name="password"
                value={values.password}
                onChange={updateField}
                placeholder="Enter password"
                autoComplete="current-password"
                required
              />
              <button
                className="auth-icon-button"
                type="button"
                onClick={() => setShowPassword((visible) => !visible)}
                aria-label={showPassword ? "Hide password" : "Show password"}
                title={showPassword ? "Hide password" : "Show password"}
              >
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </label>

          <div className="auth-row">
            <label className="auth-check">
              <input type="checkbox" name="remember" checked={values.remember} onChange={updateField} />
              <span>Remember me</span>
            </label>
            <button className="auth-link-button" type="button">
              Forgot Password?
            </button>
          </div>

          <button className="auth-submit" type="submit" disabled={loading}>
            {loading ? "Signing In..." : "Login"}
          </button>
        </form>

        <p className="auth-switch">
          New to paper trading? <Link to="/signup">Create account</Link>
        </p>
      </section>
    </main>
  );
}
