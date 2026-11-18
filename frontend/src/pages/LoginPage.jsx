import { useState } from 'react';
import { Navigate, useSearchParams } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { ArrowRight, Milk, ShieldCheck } from 'lucide-react';
import { api } from '../api.js';
import { useAuth } from '../auth.jsx';
import { Button, FieldInput } from '../components/ui.jsx';

const REVIEW_DEMO_ACCOUNTS = [
  { label: 'Administrator · full synthetic workspace', email: 'admin@example.test', password: 'DemoAdmin!234' },
  { label: 'Delivery executive · North route', email: 'executive1@example.test', password: 'DemoExec!1234' },
  { label: 'Customer · orders and subscriptions', email: 'customer1@example.test', password: 'DemoCustomer!234' },
];

export default function LoginPage() {
  const { user, login } = useAuth();
  const [searchParams] = useSearchParams();
  const [mode, setMode] = useState(() => searchParams.get('mode') === 'register' ? 'register' : 'login');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const { register, handleSubmit, setValue, formState: { errors } } = useForm();
  const reviewDemoEnabled = import.meta.env.VITE_REVIEW_DEMO === 'true';
  if (user) return <Navigate to={homeFor(user.role)} replace />;

  const submit = async (data) => {
    setBusy(true); setError(''); setMessage('');
    try {
      if (mode === 'login') {
        await login(data.email, data.password);
      } else if (mode === 'register') {
        await api.post('/auth/register', data);
        setMessage('Your customer account is ready. You can sign in now.');
        setMode('login');
      } else if (mode === 'reset-request') {
        const result = await api.post('/auth/password-reset/request', { email: data.email });
        setMessage(result.message);
        setMode('reset-confirm');
      } else {
        const result = await api.post('/auth/password-reset/confirm', { token: data.token, password: data.password });
        setMessage(result.message);
        setMode('login');
      }
    } catch (requestError) { setError(requestError.message); } finally { setBusy(false); }
  };

  const title = mode === 'login' ? 'Welcome back' : mode === 'register' ? 'Create your account' : mode === 'reset-request' ? 'Reset your password' : 'Choose a new password';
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
      <div className="eyebrow">MILKROUTE PORTAL</div><h2>{title}</h2><p className="muted">{mode === 'login' ? 'Sign in with the account provided by your dairy.' : mode === 'register' ? 'Create a customer account to place orders and manage delivery.' : 'We will send reset instructions when email delivery is configured.'}</p>
      {mode === 'login' && reviewDemoEnabled && <section className="review-demo-panel" aria-labelledby="review-demo-title">
        <div className="review-demo-heading"><div><span className="eyebrow">COLLEGE PROJECT REVIEW</span><h3 id="review-demo-title">Shared demo access</h3></div><span className="review-demo-badge">SYNTHETIC DATA</span></div>
        <p>These accounts share a fictional sandbox. Changes are visible to other reviewers and may be reset. Do not enter real personal or payment information.</p>
        <div className="review-demo-accounts">{REVIEW_DEMO_ACCOUNTS.map((account) => <button key={account.email} type="button" onClick={() => { setValue('email', account.email, { shouldValidate: true }); setValue('password', account.password); setError(''); setMessage('Demo credentials filled. Select Sign in to continue.'); }}>
          <span><strong>{account.label}</strong><small>{account.email}</small></span><span className="review-demo-use">Use</span>
        </button>)}</div>
      </section>}
      <form onSubmit={handleSubmit(submit)} className="auth-form">
        {mode === 'register' && <>
          <FieldInput label="Full name" register={register('name', { required: 'Enter your name', maxLength: 100 })} error={errors.name?.message} autoComplete="name" />
          <FieldInput label="Phone number" register={register('phone', { required: 'Enter a phone number', maxLength: 15 })} error={errors.phone?.message} autoComplete="tel" />
          <FieldInput label="Delivery address" register={register('address', { required: 'Enter your address', maxLength: 2000 })} error={errors.address?.message} autoComplete="street-address" />
          <FieldInput label="Area" register={register('area', { required: 'Enter your area', maxLength: 60 })} error={errors.area?.message} />
        </>}
        {mode !== 'reset-confirm' && <FieldInput label="Email address" register={register('email', { required: 'Enter your email', pattern: { value: /^\S+@\S+\.\S+$/, message: 'Enter a valid email address' } })} error={errors.email?.message} type="email" autoComplete="email" />}
        {mode === 'reset-confirm' && <FieldInput label="Reset token" register={register('token', { required: 'Paste the token from your email' })} error={errors.token?.message} autoComplete="one-time-code" />}
        {(mode === 'login' || mode === 'register' || mode === 'reset-confirm') && <FieldInput label={mode === 'login' ? 'Password' : 'New password'} register={register('password', { required: 'Enter a password', minLength: { value: 8, message: 'Use at least 8 characters' }, maxLength: 72 })} error={errors.password?.message} type="password" autoComplete={mode === 'login' ? 'current-password' : 'new-password'} />}
        {message && <div className="inline-success" role="status">{message}</div>}
        {error && <div className="inline-error" role="alert">{error}</div>}
        <Button type="submit" disabled={busy} className="auth-submit">{busy ? 'Please wait…' : mode === 'login' ? 'Sign in' : mode === 'register' ? 'Create account' : mode === 'reset-request' ? 'Send instructions' : 'Update password'} <ArrowRight size={17} /></Button>
      </form>
      <div className="auth-links">
        {mode === 'login' && <><button onClick={() => { setMode('register'); setMessage(''); setError(''); }}>Create a customer account</button><button onClick={() => { setMode('reset-request'); setMessage(''); setError(''); }}>Forgot password?</button></>}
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
