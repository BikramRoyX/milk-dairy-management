import { useEffect, useState } from 'react';
import { Navigate, useSearchParams } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { ArrowRight, Milk, ShieldCheck, Truck, Users } from 'lucide-react';
import { api } from '../api.js';
import { useAuth } from '../auth.jsx';
import { Button, FieldInput } from '../components/ui.jsx';

const PORTALS = [
  { role: 'CUSTOMER', label: 'Customer', detail: 'Shop and manage deliveries', icon: Users },
  { role: 'ADMIN', label: 'Dairy administrator', detail: 'Manage dairy operations', icon: Milk },
  { role: 'DELIVERY', label: 'Delivery executive', detail: 'View routes and verify drops', icon: Truck },
];
export default function LoginPage() {
  const { user, login } = useAuth();
  const [searchParams] = useSearchParams();
  const resetTokenFromLink = new URLSearchParams(window.location.hash.slice(1)).get('reset_token') || '';
  const [resetToken, setResetToken] = useState(resetTokenFromLink);
  const [mode, setMode] = useState(() => resetTokenFromLink ? 'reset-confirm' : searchParams.get('mode') === 'register' ? 'register' : 'login');
  const requestedPortal = (searchParams.get('portal') || '').toUpperCase();
  const [portalRole, setPortalRole] = useState(() => PORTALS.some((portal) => portal.role === requestedPortal) ? requestedPortal : 'CUSTOMER');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const { register, handleSubmit, formState: { errors } } = useForm();
  useEffect(() => {
    if (resetTokenFromLink) {
      window.history.replaceState(window.history.state, '', `${window.location.pathname}${window.location.search}`);
    }
  }, [resetTokenFromLink]);
  if (user) return <Navigate to={homeFor(user.role)} replace />;

  const submit = async (data) => {
    setBusy(true); setError(''); setMessage('');
    try {
      if (mode === 'login') {
        await login(data.email, data.password, portalRole);
      } else if (mode === 'register') {
        await api.post('/auth/register', data);
        setMessage('Your customer account is ready. You can sign in now.');
        setMode('login');
      } else if (mode === 'reset-request') {
        const result = await api.post('/auth/password-reset/request', { email: data.email });
        setMessage(result.message);
      } else {
        const result = await api.post('/auth/password-reset/confirm', { token: resetToken, password: data.password });
        setMessage(result.message);
        setResetToken('');
        setMode('login');
      }
    } catch (requestError) { setError(requestError.message); } finally { setBusy(false); }
  };

  const selectedPortal = PORTALS.find((portal) => portal.role === portalRole) || PORTALS[0];
  const title = mode === 'login' ? `Sign in · ${selectedPortal.label}` : mode === 'register' ? 'Create your customer account' : mode === 'reset-request' ? 'Reset your password' : 'Choose a new password';
  return <main className="auth-page">
    <section className="auth-brand-panel">
      <div className="brand-lockup"><span className="brand-mark"><Milk size={24} /></span><span>Milkroute</span></div>
      <div className="auth-brand-copy"><div className="eyebrow eyebrow-light">MILK DAIRY MANAGEMENT</div><h1>Good dairy, delivered with care.</h1><p>One dependable place to manage customers, recurring deliveries, stock and service.</p>
        <div className="auth-trust"><ShieldCheck size={17} /><span>Secure access for your dairy team</span></div>
      </div>
      <div className="auth-brand-foot">Milk Dairy Management and Home Delivery System</div>
    </section>
    <section className="auth-form-panel"><div className="auth-form-wrap">
      <div className="mobile-brand brand-lockup"><span className="brand-mark"><Milk size={22} /></span><span>Milkroute</span></div>
      <div className="eyebrow">MILKROUTE PORTAL</div><h2>{title}</h2><p className="muted">{mode === 'login' ? 'Choose the role portal for your account, then sign in.' : mode === 'register' ? 'Create a customer account to browse products, order and manage delivery.' : mode === 'reset-confirm' ? 'Choose a new password for your account.' : 'Enter your account email. If email recovery is configured, we will send a secure reset link.'}</p>
      {mode === 'login' && <fieldset className="portal-picker"><legend>Choose how you use Milkroute</legend><div className="portal-options">{PORTALS.map(({ role, label, detail, icon: Icon }) => <button key={role} type="button" className={`portal-option ${portalRole === role ? 'portal-option-active' : ''}`} aria-pressed={portalRole === role} onClick={() => { setPortalRole(role); setError(''); setMessage(''); }}><Icon size={17} /><span><strong>{label}</strong><small>{detail}</small></span></button>)}</div></fieldset>}
      <form onSubmit={handleSubmit(submit)} className="auth-form">
        {mode === 'register' && <>
          <FieldInput label="Full name" register={register('name', { required: 'Enter your name', maxLength: 100 })} error={errors.name?.message} autoComplete="name" />
          <FieldInput label="Phone number" register={register('phone', { required: 'Enter a phone number', maxLength: 15 })} error={errors.phone?.message} autoComplete="tel" />
          <FieldInput label="Delivery address" register={register('address', { required: 'Enter your address', maxLength: 2000 })} error={errors.address?.message} autoComplete="street-address" />
          <FieldInput label="Area" register={register('area', { required: 'Enter your area', maxLength: 60 })} error={errors.area?.message} />
        </>}
        {(mode === 'login' || mode === 'register' || mode === 'reset-request') && <FieldInput label="Email address" register={register('email', { required: 'Enter your email', pattern: { value: /^\S+@\S+\.\S+$/, message: 'Enter a valid email address' } })} error={errors.email?.message} type="email" autoComplete="email" />}
        {(mode === 'login' || mode === 'register' || mode === 'reset-confirm') && <FieldInput label={mode === 'login' ? 'Password' : 'New password'} register={register('password', { required: 'Enter a password', minLength: { value: 8, message: 'Use at least 8 characters' }, maxLength: 72 })} error={errors.password?.message} type="password" autoComplete={mode === 'login' ? 'current-password' : 'new-password'} />}
        {message && <div className="inline-success" role="status">{message}</div>}
        {error && <div className="inline-error" role="alert">{error}</div>}
        <Button type="submit" disabled={busy} className="auth-submit">{busy ? 'Please wait…' : mode === 'login' ? 'Sign in' : mode === 'register' ? 'Create account' : mode === 'reset-request' ? 'Send instructions' : 'Update password'} <ArrowRight size={17} /></Button>
      </form>
      <div className="auth-links">
        {mode === 'login' && <><button onClick={() => { setPortalRole('CUSTOMER'); setMode('register'); setMessage(''); setError(''); }}>Create a customer account</button><button onClick={() => { setMode('reset-request'); setMessage(''); setError(''); }}>Forgot password?</button></>}
        {mode !== 'login' && <button onClick={() => { setMode('login'); setMessage(''); setError(''); }}>Back to sign in</button>}
      </div>
      <p className="auth-footnote">Your access and records are protected by role-based permissions.</p>
    </div></section>
  </main>;
}

export function homeFor(role) {
  if (role === 'ADMIN') return '/admin/overview';
  if (role === 'DELIVERY') return '/delivery/today';
  return '/customer/home';
}
