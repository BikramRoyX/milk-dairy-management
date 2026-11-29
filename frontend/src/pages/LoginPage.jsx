import { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { Eye, EyeOff, RefreshCw, ShieldCheck, Truck, Users } from 'lucide-react';
import { useAuth } from '../auth.jsx';
import { api } from '../api.js';
import { Button } from '../components/ui.jsx';
import AuthLayout from '../components/AuthLayout.jsx';

const ROLES = [
  { value: 'CUSTOMER', label: 'Customer', icon: Users, desc: 'Products, subscriptions & bills', destination: '/customer/home' },
  { value: 'ADMIN', label: 'Dairy Administrator', icon: ShieldCheck, desc: 'Staff, stock, billing & reports', destination: '/admin/overview' },
  { value: 'DELIVERY', label: 'Delivery Executive', icon: Truck, desc: "Today's route & QR confirmation", destination: '/delivery/today' },
];

export function homeFor(role) {
  switch (role) {
    case 'ADMIN': return '/admin/overview';
    case 'DELIVERY': return '/delivery/today';
    default: return '/customer/home';
  }
}

export default function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [portalRole, setPortalRole] = useState(searchParams.get('portal') || 'CUSTOMER');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const mode = searchParams.get('mode');
  const [resetSent, setResetSent] = useState(false);
  const { register, handleSubmit, formState: { errors } } = useForm({ defaultValues: { email: '', password: '' } });
  const resetForm = useForm({ defaultValues: { email: '' } });

  const role = ROLES.find((r) => r.value === portalRole) || ROLES[0];
  const isDelivery = role.value === 'DELIVERY';

  useEffect(() => {
    if (user) navigate(role.destination, { replace: true });
  }, [user, navigate, role.destination]);

  const submitReset = async (data) => {
    setBusy(true);
    setError('');
    try {
      await api.post('/auth/password-reset/request', { email: data.email });
      setResetSent(true);
    } catch (requestError) {
      setError(requestError.message || 'Unable to send a reset link. Please try again.');
    } finally {
      setBusy(false);
    }
  };

  const submit = async (data) => {
    setBusy(true);
    setError('');
    try {
      await login(data.email, data.password, portalRole);
      navigate(role.destination, { replace: true });
    } catch (requestError) {
      setError(requestError.message || 'Unable to sign in. Please try again.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthLayout
      headline="One workspace for daily milk operations"
      description="Manage customers, deliveries, stock, billing and reports from a single role-based dashboard built for Indian milk dairies."
    >
      {mode === 'reset-request' ? (
        resetSent ? (
          <div className="auth-session-card" style={{ border: 0, padding: 0, boxShadow: 'none', width: '100%' }}>
            <div className="auth-form-kicker"><span /> Check your inbox</div>
            <h2>Reset link sent</h2>
            <p className="muted">If an active account matches and email recovery is configured, a secure one-time reset link has been sent. Otherwise, contact your dairy administrator.</p>
            <div className="auth-session-actions"><Link to="/login" className="button button-primary">Back to sign in</Link></div>
          </div>
        ) : (
          <>
            <div className="auth-form-kicker"><span /> Password recovery</div>
            <h2>Forgot password?</h2>
            <p className="muted">Enter your account email to receive a one-time reset link.</p>
            {error && <div className="inline-error" role="alert" style={{ margin: '0 0 14px' }}>{error}</div>}
            <form className="auth-form" onSubmit={resetForm.handleSubmit(submitReset)}>
              <label className="form-field">
                <span>Email address</span>
                <input className="field" type="email" autoComplete="email" placeholder={`${role.value.toLowerCase()}@dairy.com`}
                  {...resetForm.register('email', { required: 'Email is required', pattern: { value: /^\S+@\S+\.\S+$/, message: 'Enter a valid email' } })} />
                {resetForm.formState.errors.email && <small className="field-error">{resetForm.formState.errors.email.message}</small>}
              </label>
              <Button type="submit" disabled={busy} className="auth-submit">
                {busy ? 'Sending…' : <>Send reset link <span aria-hidden="true">→</span></>}
              </Button>
            </form>
            <div className="auth-links"><Link to="/login">Back to sign in</Link></div>
          </>
        )
      ) : (
        <>
          <div className="auth-form-kicker"><span /> Secure sign in</div>
          <h2>Welcome back</h2>
          <p className="muted">Sign in to your {role.label.toLowerCase()} workspace.</p>

          {error && <div className="inline-error" role="alert" style={{ margin: '0 0 14px' }}>{error}</div>}

          <form className="auth-form" onSubmit={handleSubmit(submit)}>
            <fieldset className="portal-picker">
              <legend>Choose your portal</legend>
              <div className="portal-options">
                {ROLES.map((option) => {
                  const OptionIcon = option.icon;
                  const active = option.value === portalRole;
                  return (
                    <button
                      key={option.value}
                      type="button"
                      className={`portal-option${active ? ' portal-option-active' : ''}`}
                      aria-pressed={active}
                      onClick={() => { setPortalRole(option.value); setError(''); }}
                    >
                      <OptionIcon size={20} />
                      <span><strong>{option.label}</strong><small>{option.desc}</small></span>
                    </button>
                  );
                })}
              </div>
            </fieldset>

            <label className="form-field">
              <span>Email address</span>
              <input
                className="field"
                type="email"
                autoComplete="email"
                placeholder={`${role.value.toLowerCase()}@dairy.com`}
                {...register('email', { required: 'Email is required', pattern: { value: /^\S+@\S+\.\S+$/, message: 'Enter a valid email' } })}
              />
              {errors.email && <small className="field-error">{errors.email.message}</small>}
            </label>

            <label className="form-field">
              <span>Password</span>
              <span className="auth-password-input">
                <input
                  className="field"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  placeholder="••••••••"
                  {...register('password', { required: 'Password is required', minLength: { value: 8, message: 'Use at least 8 characters' } })}
                />
                <button
                  type="button"
                  className="auth-password-toggle"
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                  onClick={() => setShowPassword((value) => !value)}
                >
                  {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
                </button>
              </span>
              {errors.password && <small className="field-error">{errors.password.message}</small>}
            </label>

            {isDelivery && (
              <div className="auth-role-note">
                <ShieldCheck size={16} />
                <span>
                  <strong>Delivery accounts are created by your dairy administrator.</strong>
                  <small>Ask your administrator to add you in Admin → Employees, then sign in here with the details they provide.</small>
                </span>
              </div>
            )}

            <Button type="submit" disabled={busy} className="auth-submit">
              {busy ? <span className="button-row"><RefreshCw className="spin" size={16} /> Signing in…</span> : <>Sign in <span aria-hidden="true">→</span></>}
            </Button>
          </form>

          <div className="auth-links">
            {!isDelivery && <span>New to Milkroute? <Link to="/signup">Create account</Link></span>}
            <Link to="/login?mode=reset-request" className="auth-reset-link">Forgot password?</Link>
          </div>
        </>
      )}
    </AuthLayout>
  );
}