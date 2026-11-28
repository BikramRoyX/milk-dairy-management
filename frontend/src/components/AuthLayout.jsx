import { Link } from 'react-router-dom';
import { ArrowLeft, Check, Milk, ShieldCheck, Truck, Users } from 'lucide-react';

const DEFAULT_ROLES = [
  { value: 'CUSTOMER', label: 'Customer', desc: 'Products, subscriptions & bills', icon: Users },
  { value: 'ADMIN', label: 'Dairy Administrator', desc: 'Staff, stock, billing & reports', icon: ShieldCheck },
  { value: 'DELIVERY', label: 'Delivery Executive', desc: "Today's route & QR confirmation", icon: Truck },
];

export function BrandMark({ size = 21 }) {
  return <span className="brand-mark"><Milk size={size} /></span>;
}

export default function AuthLayout({ headline, description, roles = DEFAULT_ROLES, children }) {
  return (
    <div className="auth-page">
      <section className="auth-brand-panel">
        <Link to="/" className="brand-lockup" style={{ color: 'inherit' }}>
          <BrandMark />
          <span>Milkroute</span>
        </Link>

        <div className="auth-brand-copy">
          <h1>{headline}</h1>
          <p>{description}</p>
          <div className="auth-workflow">
            <div className="auth-workflow-heading">
              <span>One workspace, three roles</span>
              <span className="auth-workflow-dot" />
            </div>
            {roles.map((role) => {
              const RoleIcon = role.icon;
              return (
                <div key={role.value} className="auth-workflow-item">
                  <span className="auth-workflow-icon"><RoleIcon size={16} /></span>
                  <span>
                    <strong>{role.label}</strong>
                    <small>{role.desc}</small>
                  </span>
                  <Check className="auth-workflow-check" size={15} />
                </div>
              );
            })}
          </div>
          <div className="auth-trust">
            <ShieldCheck size={15} /> Role-secured access for your dairy
          </div>
        </div>

        <div className="auth-brand-foot">Milk Dairy Management &amp; Home Delivery System</div>
      </section>

      <section className="auth-form-panel">
        <div className="auth-form-wrap">
          <Link to="/" className="mobile-brand brand-lockup">
            <BrandMark size={18} />
            <span>Milkroute</span>
          </Link>
          {children}
        </div>
      </section>
    </div>
  );
}

export function BackToHome() {
  return (
    <Link to="/" className="auth-back-link">
      <ArrowLeft size={14} /> Back to home
    </Link>
  );
}