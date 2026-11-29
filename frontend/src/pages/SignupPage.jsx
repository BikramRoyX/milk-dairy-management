import { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { AlertCircle, CheckCircle, Eye, EyeOff, Lock, RefreshCw, ShieldCheck, Truck, Users } from 'lucide-react';
import { useAuth } from '../auth.jsx';
import { Button } from '../components/ui.jsx';
import AuthLayout from '../components/AuthLayout.jsx';

const ROLES = [
  { value: 'CUSTOMER', label: 'Customer', icon: Users, desc: 'Products, subscriptions & bills', destination: '/customer/home' },
  { value: 'ADMIN', label: 'Dairy Administrator', icon: ShieldCheck, desc: 'Staff, stock, billing & reports', destination: '/admin/overview' },
];

export default function SignupPage() {
  const { user, signup } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [portalRole, setPortalRole] = useState(searchParams.get('portal') || 'CUSTOMER');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const { register, handleSubmit, formState: { errors } } = useForm({
    defaultValues: { name: '', email: '', phone: '', password: '', confirmPassword: '', adminKey: '', businessName: '', area: '', address: '' },
  });

  const isDeliveryPortal = portalRole === 'DELIVERY';
  const role = ROLES.find((r) => r.value === portalRole) || ROLES[0];
  const isAdmin = role.value === 'ADMIN';

  useEffect(() => {
    if (user) navigate(role.destination, { replace: true });
  }, [user, navigate, role.destination]);

  const submit = async (data) => {
    if (data.password !== data.confirmPassword) {
      setError('Passwords do not match.');
      return;
    }
    setBusy(true);
    setError('');
    setSuccess('');
    try {
      const payload = {
        name: data.name,
        email: data.email,
        phone: data.phone,
        password: data.password,
        role: role.value.toLowerCase(),
        area: data.area,
        address: data.address,
        ...(isAdmin && { admin_key: data.adminKey, business_name: data.businessName }),
      };
      await signup(payload);
      setSuccess('Account created successfully. Redirecting to your workspace…');
      setTimeout(() => navigate(role.destination, { replace: true }), 1200);
    } catch (requestError) {
      setError(requestError.message || 'Unable to create account. Please try again.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthLayout
      headline="Create your dairy workspace"
      description="Join Milkroute and manage customers, subscriptions, stock, billing and reports — all in one place."
      roles={[...ROLES, { value: 'DELIVERY', label: 'Delivery Executive', icon: Truck, desc: 'Accounts created by your admin' }]}
    >
      {isDeliveryPortal ? (
        <div className="auth-session-card" style={{ border: 0, padding: 0, boxShadow: 'none', width: '100%' }}>
          <div className="auth-form-kicker"><span /> Delivery access</div>
          <h2>Created by your administrator</h2>
          <p className="muted">
            Delivery executive accounts are created by the dairy administrator, not by public signup.
            Ask your administrator to add you from <strong>Admin → Employees</strong>, then sign in
            with the details they share.
          </p>
          <div className="auth-role-note" style={{ marginTop: 16 }}>
            <ShieldCheck size={16} />
            <span>
              <strong>Already have your login details?</strong>
              <small>Head to the delivery portal to sign in.</small>
            </span>
          </div>
          <div className="auth-session-actions">
            <Link to="/login?portal=DELIVERY" className="button button-primary">Go to delivery sign in</Link>
            <Link to="/signup">Create a customer or admin account</Link>
          </div>
        </div>
      ) : (
        <>
          <div className="auth-form-kicker"><span /> Create account</div>
          <h2>Join as a {role.label.toLowerCase()}</h2>
          <p className="muted">Register your {role.label.toLowerCase()} account to get started.</p>

          {error && <div className="inline-error" role="alert" style={{ margin: '0 0 14px' }}><AlertCircle size={15} style={{ verticalAlign: 'middle', marginRight: 6 }} />{error}</div>}
          {success && <div className="inline-success" role="status" style={{ margin: '0 0 14px' }}><CheckCircle size={15} style={{ verticalAlign: 'middle', marginRight: 6 }} />{success}</div>}

          <form className="auth-form" onSubmit={handleSubmit(submit)}>
            <fieldset className="portal-picker">
              <legend>Account type</legend>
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

            <div className="form-grid">
              <label className="form-field">
                <span>Full name</span>
                <input className="field" type="text" autoComplete="name" placeholder="Ramesh Dairy"
                  {...register('name', { required: 'Full name is required', maxLength: { value: 100, message: 'Too long' } })} />
                {errors.name && <small className="field-error">{errors.name.message}</small>}
              </label>

              <label className="form-field">
                <span>Email address</span>
                <input className="field" type="email" autoComplete="email" placeholder="customer@dairy.com"
                  {...register('email', { required: 'Email is required', pattern: { value: /^\S+@\S+\.\S+$/, message: 'Enter a valid email' } })} />
                {errors.email && <small className="field-error">{errors.email.message}</small>}
              </label>

              <label className="form-field">
                <span>Mobile number</span>
                <input className="field" type="tel" autoComplete="tel" placeholder="9876543210"
                  {...register('phone', { required: 'Mobile number is required', maxLength: { value: 15, message: 'Too long' } })} />
                {errors.phone && <small className="field-error">{errors.phone.message}</small>}
              </label>

              <label className="form-field">
                <span>Service area</span>
                <input className="field" type="text" placeholder="North Delhi"
                  {...register('area', { required: 'Service area is required', maxLength: { value: 60, message: 'Too long' } })} />
                {errors.area && <small className="field-error">{errors.area.message}</small>}
              </label>

              <label className="form-field">
                <span>Password</span>
                <span className="auth-password-input">
                  <input className="field" type={showPassword ? 'text' : 'password'} autoComplete="new-password" placeholder="••••••••"
                    {...register('password', { required: 'Password is required', minLength: { value: 8, message: 'At least 8 characters' }, maxLength: { value: 72, message: 'Use 72 characters or fewer' } })} />
                  <button type="button" className="auth-password-toggle" aria-label={showPassword ? 'Hide password' : 'Show password'} onClick={() => setShowPassword((v) => !v)}>
                    {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
                  </button>
                </span>
                {errors.password && <small className="field-error">{errors.password.message}</small>}
              </label>

              <label className="form-field">
                <span>Confirm password</span>
                <span className="auth-password-input">
                  <input className="field" type={showConfirmPassword ? 'text' : 'password'} autoComplete="new-password" placeholder="••••••••"
                    {...register('confirmPassword', { required: 'Confirm your password' })} />
                  <button type="button" className="auth-password-toggle" aria-label={showConfirmPassword ? 'Hide password' : 'Show password'} onClick={() => setShowConfirmPassword((v) => !v)}>
                    {showConfirmPassword ? <EyeOff size={17} /> : <Eye size={17} />}
                  </button>
                </span>
                {errors.confirmPassword && <small className="field-error">{errors.confirmPassword.message}</small>}
              </label>

              <label className="form-field" style={{ gridColumn: '1 / -1' }}>
                <span>Address</span>
                <input className="field" type="text" placeholder="123, Dairy Road, Colony"
                  {...register('address', { required: 'Address is required' })} />
                {errors.address && <small className="field-error">{errors.address.message}</small>}
              </label>

              {isAdmin && (
                <>
                  <label className="form-field">
                    <span>Business name</span>
                    <input className="field" type="text" placeholder="Ramesh Dairy"
                      {...register('businessName', { required: 'Business name is required', maxLength: { value: 120, message: 'Too long' } })} />
                    {errors.businessName && <small className="field-error">{errors.businessName.message}</small>}
                  </label>
                  <label className="form-field">
                    <span><Lock size={12} style={{ verticalAlign: 'middle', marginRight: 4 }} />Administrator key</span>
                    <input className="field" type="text" autoComplete="off" placeholder="Deployment administrator key"
                      {...register('adminKey', { required: 'Administrator key is required' })} />
                    {errors.adminKey && <small className="field-error">{errors.adminKey.message}</small>}
                  </label>
                </>
              )}
            </div>

            <Button type="submit" disabled={busy} className="auth-submit">
              {busy ? <span className="button-row"><RefreshCw className="spin" size={16} /> Creating account…</span> : <>Create account <span aria-hidden="true">→</span></>}
            </Button>
          </form>

          <div className="auth-links">
            <span>Already have an account? <Link to="/login">Sign in</Link></span>
          </div>
        </>
      )}
    </AuthLayout>
  );
}