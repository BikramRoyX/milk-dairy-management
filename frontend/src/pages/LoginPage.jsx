import { useEffect, useState } from 'react';
import { Link, Navigate, useSearchParams } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { ArrowRight, Milk, ShieldCheck, ShoppingBasket, Repeat2, Truck, Users } from 'lucide-react';
import { api } from '../api.js';
import { useAuth } from '../auth.jsx';
import { Button, FieldInput } from '../components/ui.jsx';

const PORTALS = [
  { role: 'CUSTOMER', label: 'Customer', detail: 'Shop and manage deliveries', icon: Users },
  { role: 'ADMIN', label: 'Dairy administrator', detail: 'Manage dairy operations', icon: Milk },
  { role: 'DELIVERY', label: 'Delivery executive', detail: 'View routes and verify drops', icon: Truck },
];
export default function LoginPage() {
  const { user, login, logout } = useAuth();
  const [searchParams] = useSearchParams();
  const resetParams = new URLSearchParams(window.location.hash.slice(1));
  const resetTokenFromLink = resetParams.get('reset_token') || '';
  const [resetEmail] = useState(resetParams.get('email') || '');
  const [resetToken, setResetToken] = useState(resetTokenFromLink);
  const [mode, setMode] = useState(() => resetTokenFromLink ? 'reset-confirm' : searchParams.get('mode') === 'register' ? 'register' : 'login');
  const requestedPortal = (searchParams.get('portal') || '').toUpperCase();
  const [portalRole, setPortalRole] = useState(() => PORTALS.some((portal) => portal.role === requestedPortal) ? requestedPortal : 'CUSTOMER');
  const [busy, setBusy] = useState(false);
  const [switchingAccount, setSwitchingAccount] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const { register, handleSubmit, formState: { errors } } = useForm({ defaultValues: { email: resetEmail } });
  useEffect(() => {
    if (resetTokenFromLink) {
      window.history.replaceState(window.history.state, '', `${window.location.pathname}${window.location.search}`);
    }
  }, [resetTokenFromLink]);
  if (user) {
    const activePortal = PORTALS.find((portal) => portal.role === user.role);
    if (!activePortal) return <main className="auth-session-page">
      <section className="auth-session-card" aria-labelledby="unverified-role-title">
        <Link className="brand-lockup auth-session-brand" to="/"><span className="brand-mark"><Milk size={22} /></span><span>Milkroute</span></Link>
        <div className="eyebrow">ACCOUNT ACCESS</div>
        <h1 id="unverified-role-title">We couldn’t verify your account role.</h1>
        <p className="muted">For your security, Milkroute won’t open a workspace until the backend confirms whether this account is an administrator, customer, or delivery executive.</p>
        <div className="auth-session-actions"><Button disabled={switchingAccount} onClick={async () => { setSwitchingAccount(true); await logout(); }}>{switchingAccount ? 'Signing out…' : 'Sign out and sign in again'} <ArrowRight size={16} /></Button></div>
      </section>
    </main>;
    const ActiveIcon = activePortal.icon;
    return <main className="auth-session-page">
      <section className="auth-session-card" aria-labelledby="active-session-title">
        <Link className="brand-lockup auth-session-brand" to="/"><span className="brand-mark"><Milk size={22} /></span><span>Milkroute</span></Link>
        <div className="auth-session-icon"><ActiveIcon size={24} /></div>
        <div className="eyebrow">ACTIVE ACCOUNT</div>
        <h1 id="active-session-title">You’re signed in as {activePortal.label}.</h1>
        <p className="muted">This browser is currently using the {activePortal.label.toLowerCase()} workspace. Sign out before choosing a different role.</p>
        <div className="auth-session-actions">
          <Button disabled={switchingAccount} onClick={async () => { setSwitchingAccount(true); await logout(); }}>
            {switchingAccount ? 'Signing out…' : 'Sign out and switch account'} <ArrowRight size={16} />
          </Button>
          <Link to={homeFor(user.role)}>Continue to {activePortal.label} workspace</Link>
        </div>
      </section>
    </main>;
  }

  const submit = async (data) => {
    setBusy(true); setError(''); setMessage('');
    try {
      if (mode === 'login') {
        await login(data.email, data.password, portalRole);
      } else if (mode === 'register') {
        const result = await api.post('/auth/register', { ...data, role: portalRole });
        if (result.role !== portalRole) {
          throw new Error('The backend did not confirm the selected account role. The frontend and backend deployments may be out of sync; ask the administrator to align both deployments before using this account.');
        }
        setMessage(result.message || 'Your account is ready. You can sign in now.');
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
  const title = mode === 'login' ? `Sign in · ${selectedPortal.label}` : mode === 'register' ? `Create a ${selectedPortal.label.toLowerCase()} account` : mode === 'reset-request' ? 'Reset your password' : 'Set a new password';
  return <main className="auth-page" data-auth-mode={mode}>
    <section className="auth-brand-panel">
      <div className="brand-lockup"><span className="brand-mark"><Milk size={24} /></span><span>Milkroute</span></div>
      <div className="auth-brand-copy"><div className="eyebrow eyebrow-light">MILK DAIRY MANAGEMENT</div><h1>{mode === 'login' ? 'The right workspace for every dairy role.' : mode === 'register' ? 'A simpler way to manage dairy, together.' : mode === 'reset-confirm' ? 'Set a fresh password, then get back to work.' : 'Get secure access back to your account.'}</h1><p>{mode === 'login' ? 'Sign in to the workspace built for your role, with your dairy work and delivery records in one place.' : mode === 'register' ? 'Create your Milkroute account and start with the tools that fit the work you do.' : 'Milkroute uses a private, one-time email link to protect your account recovery.'}</p>
        {(mode === 'login' || mode === 'register') && <div className="auth-workflow" aria-label="Milkroute workflow overview">
          <div className="auth-workflow-heading"><span>ONE CONNECTED WORKFLOW</span><span className="auth-workflow-dot" aria-hidden="true" /></div>
          <div className="auth-workflow-item"><span className="auth-workflow-icon"><ShoppingBasket size={17} /></span><span><strong>Choose products</strong><small>Browse the dairy catalogue</small></span><ArrowRight size={15} className="auth-workflow-arrow" /></div>
          <div className="auth-workflow-item"><span className="auth-workflow-icon"><Repeat2 size={17} /></span><span><strong>Set a milk plan</strong><small>Manage recurring subscriptions</small></span><ArrowRight size={15} className="auth-workflow-arrow" /></div>
          <div className="auth-workflow-item"><span className="auth-workflow-icon"><Truck size={17} /></span><span><strong>Follow delivery</strong><small>Keep customer and team in sync</small></span><ShieldCheck size={15} className="auth-workflow-check" /></div>
        </div>}
        <div className="auth-trust"><ShieldCheck size={17} /><span>Secure access for your dairy team</span></div>
      </div>
      <div className="auth-brand-foot">Milk Dairy Management and Home Delivery System</div>
    </section>
    <section className="auth-form-panel"><div className="auth-form-wrap">
      <div className="mobile-brand brand-lockup"><span className="brand-mark"><Milk size={22} /></span><span>Milkroute</span></div>
      <div className="auth-form-kicker"><span /> MILKROUTE ACCOUNT</div><h2>{title}</h2><p className="muted">{mode === 'login' ? 'Choose the role portal for your account, then sign in.' : mode === 'register' ? 'Choose your account role. Delivery accounts need administrator approval before they can sign in.' : mode === 'reset-confirm' ? `Set a new password${resetEmail ? ` for ${resetEmail}` : ' for your account'}. The secure email link is single-use.` : 'Enter your account email. We will send a secure reset link if email recovery is configured.'}</p>
      {mode === 'login' && <fieldset className="portal-picker"><legend>Choose how you use Milkroute</legend><div className="portal-options">{PORTALS.map(({ role, label, detail, icon: Icon }) => <button key={role} type="button" className={`portal-option ${portalRole === role ? 'portal-option-active' : ''}`} aria-pressed={portalRole === role} onClick={() => { setPortalRole(role); setError(''); setMessage(''); }}><Icon size={17} /><span><strong>{label}</strong><small>{detail}</small></span></button>)}</div></fieldset>}
      {mode === 'register' && <fieldset className="portal-picker"><legend>Choose the account role</legend><div className="portal-options">{PORTALS.map(({ role, label, detail, icon: Icon }) => <button key={role} type="button" className={`portal-option ${portalRole === role ? 'portal-option-active' : ''}`} aria-pressed={portalRole === role} onClick={() => { setPortalRole(role); setError(''); setMessage(''); }}><Icon size={17} /><span><strong>{label}</strong><small>{detail}</small></span></button>)}</div>{portalRole === 'ADMIN' && <p className="auth-role-note">Administrator sign-up requires the registration key provided by the deployment owner.</p>}{portalRole === 'DELIVERY' && <p className="auth-role-note">New delivery accounts stay inactive until a dairy administrator reviews and activates them.</p>}</fieldset>}
      <form onSubmit={handleSubmit(submit)} className="auth-form">
        {mode === 'register' && <>
          <FieldInput label="Full name" register={register('name', { required: 'Enter your name', maxLength: 100 })} error={errors.name?.message} autoComplete="name" />
          <FieldInput label="Phone number" register={register('phone', { required: 'Enter a phone number', maxLength: 15 })} error={errors.phone?.message} autoComplete="tel" />
          <FieldInput label={portalRole === 'ADMIN' ? 'Dairy office address' : portalRole === 'DELIVERY' ? 'Home address' : 'Delivery address'} register={register('address', { required: 'Enter your address', maxLength: 2000 })} error={errors.address?.message} autoComplete="street-address" />
          <FieldInput label={portalRole === 'ADMIN' ? 'Dairy service area' : portalRole === 'DELIVERY' ? 'Assigned delivery area' : 'Delivery area'} register={register('area', { required: 'Enter your area', maxLength: 60 })} error={errors.area?.message} />
          {portalRole === 'DELIVERY' && <FieldInput label="Vehicle number (optional)" register={register('vehicle_number', { maxLength: 20 })} error={errors.vehicle_number?.message} />}
          {portalRole === 'ADMIN' && <FieldInput label="Administrator registration key" register={register('admin_registration_key', { required: 'Enter the administrator registration key' })} error={errors.admin_registration_key?.message} type="password" autoComplete="off" />}
        </>}
        {(mode === 'login' || mode === 'register' || mode === 'reset-request') && <FieldInput label="Email address" register={register('email', { required: 'Enter your email', pattern: { value: /^\S+@\S+\.\S+$/, message: 'Enter a valid email address' } })} error={errors.email?.message} type="email" autoComplete="email" />}
        {mode === 'reset-confirm' && <FieldInput label="Account email" register={register('email')} type="email" value={resetEmail} disabled autoComplete="email" />}
        {(mode === 'login' || mode === 'register' || mode === 'reset-confirm') && <FieldInput label={mode === 'login' ? 'Password' : 'New password'} register={register('password', { required: 'Enter a password', minLength: { value: 8, message: 'Use at least 8 characters' }, maxLength: 72 })} error={errors.password?.message} type="password" autoComplete={mode === 'login' ? 'current-password' : 'new-password'} />}
        {message && <div className="inline-success" role="status">{message}</div>}
        {error && <div className="inline-error" role="alert">{error}</div>}
        <Button type="submit" disabled={busy} className="auth-submit">{busy ? 'Please wait…' : mode === 'login' ? 'Sign in' : mode === 'register' ? 'Create account' : mode === 'reset-request' ? 'Reset password' : 'Set new password'} <ArrowRight size={17} /></Button>
      </form>
      <div className="auth-links">
        {mode === 'login' && <><span>New to Milkroute?</span><button onClick={() => { setPortalRole('CUSTOMER'); setMode('register'); setMessage(''); setError(''); }}>Create an account</button><button className="auth-reset-link" onClick={() => { setMode('reset-request'); setMessage(''); setError(''); }}>Forgot password?</button></>}
        {mode === 'register' && <><span>Already have an account?</span><button onClick={() => { setMode('login'); setMessage(''); setError(''); }}>Sign in</button></>}
        {(mode === 'reset-request' || mode === 'reset-confirm') && <button onClick={() => { setMode('login'); setMessage(''); setError(''); }}>Back to sign in</button>}
      </div>
      <p className="auth-footnote">Your access and records are protected by role-based permissions.</p>
    </div></section>
  </main>;
}

export function homeFor(role) {
  if (role === 'ADMIN') return '/admin/overview';
  if (role === 'DELIVERY') return '/delivery/today';
  if (role === 'CUSTOMER') return '/customer/home';
  return '/login?error=unverified-role';
}
