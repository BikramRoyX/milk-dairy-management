import { useEffect, useId, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { ArrowRight, Eye, EyeOff, Milk, ShieldCheck, ShoppingBasket, Repeat2, Truck, Users } from 'lucide-react';
import { api } from '../api.js';
import { useAuth } from '../auth.jsx';
import { Button, FieldInput } from '../components/ui.jsx';

const PORTALS = [
  { role: 'CUSTOMER', label: 'Customer', detail: 'Products, subscriptions & invoices', destination: '/customer/home', icon: Users },
  { role: 'ADMIN', label: 'Dairy administrator', detail: 'Staff, stock, billing & reports', destination: '/admin/overview', icon: Milk },
  { role: 'DELIVERY', label: 'Delivery executive', detail: 'Today’s route & QR confirmation', destination: '/delivery/today', icon: Truck },
];
const SIGNUP_PORTALS = PORTALS.filter(({ role }) => role !== 'DELIVERY');
const ACCESS_GUIDANCE = {
  CUSTOMER: {
    title: 'Customer account',
    description: 'New to Milkroute? Create a customer account below, then sign in to shop and manage deliveries.',
  },
  ADMIN: {
    title: 'Administrator registration requires a key',
    description: 'The deployment owner must configure ADMIN_REGISTRATION_KEY in the backend’s private environment and share it with approved administrators. The key is checked by the API and is never placed in the frontend.',
  },
  DELIVERY: {
    title: 'How delivery staff get access',
    description: 'Ask your dairy administrator to create your account in Admin → Employees.',
    detail: 'Once created, sign in here with the email and password provided by your administrator.',
  },
};
export default function LoginPage() {
  const { user, login, logout } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const resetParams = new URLSearchParams(window.location.hash.slice(1));
  const resetTokenFromLink = resetParams.get('reset_token') || '';
  const [resetEmail] = useState(resetParams.get('email') || '');
  const [resetToken, setResetToken] = useState(resetTokenFromLink);
  const [mode, setMode] = useState(() => resetTokenFromLink ? 'reset-confirm' : searchParams.get('mode') === 'register' ? 'register' : 'login');
  const requestedPortal = (searchParams.get('portal') || '').toUpperCase();
  const [portalRole, setPortalRole] = useState(() => searchParams.get('mode') === 'register'
    ? requestedPortal === 'ADMIN' ? 'ADMIN' : 'CUSTOMER'
    : PORTALS.some((portal) => portal.role === requestedPortal) ? requestedPortal : 'CUSTOMER');
  const [busy, setBusy] = useState(false);
  const [switchingAccount, setSwitchingAccount] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const { register, handleSubmit, resetField, formState: { errors } } = useForm({ defaultValues: { email: resetEmail } });
  useEffect(() => {
    if (resetTokenFromLink) {
      window.history.replaceState(window.history.state, '', `${window.location.pathname}${window.location.search}`);
    }
  }, [resetTokenFromLink]);
  if (user) {
    const activePortal = PORTALS.find((portal) => portal.role === user.role);
    const requestedPortalDetails = PORTALS.find((portal) => portal.role === requestedPortal);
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
        <p className="muted">{requestedPortalDetails && requestedPortalDetails.role !== user.role
          ? `This browser has an active ${activePortal.label} session. Sign out before switching to ${requestedPortalDetails.label}.`
          : `This browser is using the ${activePortal.label.toLowerCase()} workspace.`}</p>
        <div className="auth-session-actions">
          <Link className="button button-primary" to={homeFor(user.role)}>
            Open {activePortal.label} workspace <ArrowRight size={16} />
          </Link>
          <Button variant="outline" disabled={switchingAccount} onClick={async () => { setSwitchingAccount(true); await logout(); }}>
            {switchingAccount ? 'Signing out…' : 'Sign out and switch account'} <ArrowRight size={16} />
          </Button>
        </div>
      </section>
    </main>;
  }

  const submit = async (data) => {
    setBusy(true); setError(''); setMessage('');
    try {
      if (mode === 'login') {
        await login(data.email, data.password, portalRole);
        navigate(homeFor(portalRole), { replace: true });
      } else if (mode === 'register') {
        const result = await api.post('/auth/register', { ...data, role: portalRole });
        if (result.role !== portalRole) {
          throw new Error('The backend did not confirm the selected account role. The frontend and backend deployments may be out of sync; ask the administrator to align both deployments before using this account.');
        }
        if (portalRole === 'ADMIN') resetField('admin_registration_key');
        setMessage(portalRole === 'ADMIN'
          ? 'Administrator account created. Sign in to open the admin workspace.'
          : 'Customer account created. Sign in to open your customer workspace.');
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
  const SelectedPortalIcon = selectedPortal.icon;
  const accessGuidance = ACCESS_GUIDANCE[portalRole] || ACCESS_GUIDANCE.CUSTOMER;
  const loginEmailLabel = portalRole === 'ADMIN' ? 'Administrator email (login ID)'
    : portalRole === 'DELIVERY' ? 'Delivery account email' : 'Email address';
  const passwordLabel = mode === 'login' && portalRole === 'ADMIN' ? 'Administrator password'
    : mode === 'login' ? 'Password' : 'New password';
  const title = mode === 'login' ? `Sign in · ${selectedPortal.label}` : mode === 'register' ? `Create your ${portalRole === 'ADMIN' ? 'administrator' : 'customer'} account` : mode === 'reset-request' ? 'Reset your password' : 'Set a new password';
  return <main className="auth-page" data-auth-mode={mode}>
    <section className="auth-brand-panel">
      <div className="brand-lockup"><span className="brand-mark"><Milk size={24} /></span><span>Milkroute</span></div>
      <div className="auth-brand-copy"><div className="eyebrow eyebrow-light">MILK DAIRY MANAGEMENT</div><h1>{mode === 'login' ? `Your ${selectedPortal.label.toLowerCase()} workspace, ready.` : mode === 'register' && portalRole === 'ADMIN' ? 'Secure access for your dairy team.' : mode === 'register' ? 'Fresh dairy essentials, delivered.' : mode === 'reset-confirm' ? 'Set a fresh password, then get back to work.' : 'Get secure access back to your account.'}</h1><p>{mode === 'login' ? `${selectedPortal.detail}. Sign in to open the workspace for your account.` : mode === 'register' && portalRole === 'ADMIN' ? 'Create an administrator account with the private registration key provided by the deployment owner.' : mode === 'register' ? 'Create a customer account to browse products, manage subscriptions, and follow your deliveries.' : 'Milkroute uses a private, one-time email link to protect your account recovery.'}</p>
        {(mode === 'login' || mode === 'register') && portalRole === 'CUSTOMER' && <div className="auth-workflow" aria-label="Milkroute workflow overview">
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
      <div className="auth-form-kicker"><span /> MILKROUTE ACCOUNT</div><h2>{title}</h2><p className="muted">{mode === 'login' ? 'Choose the role portal for your account, then sign in.' : mode === 'register' ? portalRole === 'ADMIN' ? 'Create an administrator account using the private key from your deployment owner.' : 'Create a customer account. Delivery-executive accounts are created by an administrator.' : mode === 'reset-confirm' ? `Set a new password${resetEmail ? ` for ${resetEmail}` : ' for your account'}. The secure email link is single-use.` : 'Enter your account email. We will send a secure reset link if email recovery is configured.'}</p>
      {mode === 'login' && <>
        <fieldset className="portal-picker">
          <legend>Choose your account type</legend>
          <div className="portal-options">{PORTALS.map(({ role, label, detail, icon: Icon }) => <button key={role} type="button" className={`portal-option ${portalRole === role ? 'portal-option-active' : ''}`} aria-pressed={portalRole === role} onClick={() => { setPortalRole(role); setError(''); setMessage(''); }}>
            <Icon size={19} /><span><strong>{label}</strong><small>{detail}</small></span>
          </button>)}</div>
        </fieldset>
        <div className="portal-destination" aria-live="polite">
          <span className="portal-destination-icon"><SelectedPortalIcon size={16} /></span>
          <span><small>AFTER SIGN-IN</small><strong>{selectedPortal.destination}</strong></span>
          <ShieldCheck size={17} aria-hidden="true" />
        </div>
        <p className="auth-portal-hint">Choose the role assigned to your account. After sign-in, Milkroute opens the matching workspace shown above.</p>
        <section className={`auth-access-panel auth-access-${portalRole.toLowerCase()}`} aria-live="polite" aria-label="Account access instructions">
          <div className="auth-access-heading"><span><SelectedPortalIcon size={16} /></span><strong>{accessGuidance.title}</strong></div>
          <p>{accessGuidance.description}</p>
          {portalRole === 'DELIVERY' && <small>{accessGuidance.detail}</small>}
        </section>
      </>}
      {mode === 'register' && <>
        <fieldset className="portal-picker">
          <legend>Account to create</legend>
          <div className="portal-options">{SIGNUP_PORTALS.map(({ role, label, detail, icon: Icon }) => <button key={role} type="button" className={`portal-option ${portalRole === role ? 'portal-option-active' : ''}`} aria-pressed={portalRole === role} onClick={() => { if (portalRole === 'ADMIN' && role !== 'ADMIN') { resetField('admin_registration_key'); resetField('business_name'); } setPortalRole(role); setError(''); setMessage(''); }}>
            <Icon size={19} /><span><strong>{label}</strong><small>{detail}</small></span>
          </button>)}</div>
        </fieldset>
        <section className={`auth-access-panel auth-access-${portalRole.toLowerCase()}`} aria-live="polite" aria-label="Registration instructions">
          <div className="auth-access-heading"><span><SelectedPortalIcon size={16} /></span><strong>{accessGuidance.title}</strong></div>
          <p>{accessGuidance.description}</p>
        </section>
      </>}
      <form onSubmit={handleSubmit(submit)} className="auth-form">
        {mode === 'register' && <>
          {portalRole === 'ADMIN' && <FieldInput label="Business name" register={register('business_name', { required: 'Enter your business name', maxLength: 120 })} error={errors.business_name?.message} autoComplete="organization" />}
          <FieldInput label="Full name" register={register('name', { required: 'Enter your name', maxLength: 100 })} error={errors.name?.message} autoComplete="name" />
          <FieldInput label="Phone number" register={register('phone', { required: 'Enter a phone number', maxLength: 15 })} error={errors.phone?.message} autoComplete="tel" />
          <FieldInput label={portalRole === 'ADMIN' ? 'Dairy office address' : 'Delivery address'} register={register('address', { required: 'Enter your address', maxLength: 2000 })} error={errors.address?.message} autoComplete="street-address" />
          <FieldInput label={portalRole === 'ADMIN' ? 'Dairy service area' : 'Delivery area'} register={register('area', { required: 'Enter your area', maxLength: 60 })} error={errors.area?.message} />
        </>}
        {mode === 'register' && portalRole === 'ADMIN' && <PasswordField label="Administrator registration key" register={register('admin_registration_key', { required: 'Enter the registration key' })} error={errors.admin_registration_key?.message} autoComplete="off" />}
        {(mode === 'login' || mode === 'register' || mode === 'reset-request') && <FieldInput label={mode === 'login' ? loginEmailLabel : 'Email address'} register={register('email', { required: 'Enter your email', pattern: { value: /^\S+@\S+\.\S+$/, message: 'Enter a valid email address' } })} error={errors.email?.message} type="email" autoComplete="email" />}
        {mode === 'reset-confirm' && <FieldInput label="Account email" register={register('email')} type="email" value={resetEmail} disabled autoComplete="email" />}
        {(mode === 'login' || mode === 'register' || mode === 'reset-confirm') && <PasswordField label={passwordLabel} register={register('password', { required: 'Enter a password', minLength: { value: 8, message: 'Use at least 8 characters' }, maxLength: 72 })} error={errors.password?.message} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} />}
        {message && <div className="inline-success" role="status">{message}</div>}
        {error && <div className="inline-error" role="alert">{error}</div>}
        <Button type="submit" disabled={busy} className="auth-submit">{busy ? 'Please wait…' : mode === 'login' ? 'Sign in' : mode === 'register' ? 'Create account' : mode === 'reset-request' ? 'Reset password' : 'Set new password'} <ArrowRight size={17} /></Button>
      </form>
      <div className="auth-links">
        {mode === 'login' && portalRole === 'CUSTOMER' && <><span>New to Milkroute?</span><button onClick={() => { setPortalRole('CUSTOMER'); setMode('register'); setMessage(''); setError(''); }}>Create customer account</button></>}
        {mode === 'login' && portalRole === 'ADMIN' && <><span>Have an administrator registration key?</span><button onClick={() => { setMode('register'); setMessage(''); setError(''); }}>Create administrator account</button></>}
        {mode === 'login' && portalRole === 'DELIVERY' && <span className="auth-provision-note">Use the delivery account created for you by your dairy administrator.</span>}
        {mode === 'login' && <button className="auth-reset-link" onClick={() => { setMode('reset-request'); setMessage(''); setError(''); }}>Forgot password?</button>}
        {mode === 'register' && <><span>Already have an account?</span><button onClick={() => { setMode('login'); setMessage(''); setError(''); }}>Sign in</button></>}
        {(mode === 'reset-request' || mode === 'reset-confirm') && <button onClick={() => { setMode('login'); setMessage(''); setError(''); }}>Back to sign in</button>}
      </div>
      <p className="auth-footnote">Your access and records are protected by role-based permissions.</p>
    </div></section>
  </main>;
}

function PasswordField({ label, register, error, autoComplete }) {
  const id = useId();
  const [visible, setVisible] = useState(false);
  const VisibilityIcon = visible ? EyeOff : Eye;
  const errorId = `${id}-error`;
  return <div className="form-field">
    <label htmlFor={id}>{label}</label>
    <span className="auth-password-input">
      <input id={id} className="field" type={visible ? 'text' : 'password'} autoComplete={autoComplete}
        aria-invalid={Boolean(error)} aria-describedby={error ? errorId : undefined} {...register} />
      <button type="button" className="auth-password-toggle" aria-label={visible ? 'Hide password' : 'Show password'}
        aria-pressed={visible} onClick={() => setVisible((current) => !current)}>
        <VisibilityIcon size={17} aria-hidden="true" />
      </button>
    </span>
    {error && <small id={errorId} className="field-error">{error}</small>}
  </div>;
}

export function homeFor(role) {
  if (role === 'ADMIN') return '/admin/overview';
  if (role === 'DELIVERY') return '/delivery/today';
  if (role === 'CUSTOMER') return '/customer/home';
  return '/login?error=unverified-role';
}
