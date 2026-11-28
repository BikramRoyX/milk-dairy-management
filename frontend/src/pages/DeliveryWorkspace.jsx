import { Link } from 'react-router-dom';
import {
  ArrowRight, Bell, Check, Clock3, MapPin, QrCode, Truck, Archive,
  AlertTriangle,
} from 'lucide-react';
import { useAuth } from '../auth.jsx';
import {
  DeliveryToday, DeliveryHistory, VerifyPage, NotificationsPage,
  useEndpoint,
} from './WorkspacePage.jsx';
import { ErrorState, PageTitle, StatCard, Spinner, StatusBadge } from '../components/ui.jsx';

/* ── Delivery route stats bar ── */
function DeliveryRouteStats({ deliveries }) {
  const all = deliveries;
  const pending = all.filter((d) => d.status === 'PENDING').length;
  const delivered = all.filter((d) => d.status === 'DELIVERED').length;
  const failed = all.filter((d) => d.status === 'FAILED').length;

  return (
    <div className="delivery-route-stats">
      <StatCard label="Total stops" value={all.length} detail="Assigned today" icon={Truck} />
      <StatCard label="Delivered" value={delivered} detail="Confirmed" icon={Check} tone="blue" />
      <StatCard label="Pending" value={pending} detail="Awaiting completion" icon={Clock3} tone="gold" />
      {failed > 0 && (
        <StatCard label="Failed" value={failed} detail="Exceptions reported" icon={AlertTriangle} tone="red" />
      )}
    </div>
  );
}

/* ── Delivery quick actions ── */
function DeliveryQuickActions() {
  return (
    <section className="delivery-quick-actions" aria-label="Quick actions">
      <h2>Quick Actions</h2>
      <div className="quick-action-grid">
        <Link to="/delivery/today" className="quick-action-card">
          <Truck size={22} />
          <span>Today's Route</span>
          <small>View assigned deliveries for today</small>
          <ArrowRight size={15} />
        </Link>
        <Link to="/delivery/verify" className="quick-action-card">
          <QrCode size={22} />
          <span>QR Verification</span>
          <small>Scan customer QR to confirm delivery</small>
          <ArrowRight size={15} />
        </Link>
        <Link to="/delivery/history" className="quick-action-card">
          <Archive size={22} />
          <span>Delivery History</span>
          <small>View past deliveries and exceptions</small>
          <ArrowRight size={15} />
        </Link>
        <Link to="/delivery/notifications" className="quick-action-card">
          <Bell size={22} />
          <span>Notifications</span>
          <small>Route updates and service reminders</small>
          <ArrowRight size={15} />
        </Link>
      </div>
    </section>
  );
}

/* ── Pending deliveries preview (next 5 stops) ── */
function DeliveryNextStops({ deliveries }) {
  const pending = deliveries
    .filter((d) => d.status === 'PENDING')
    .slice(0, 5);

  if (!pending.length) return null;

  return (
    <section className="delivery-next-stops surface" aria-label="Next stops">
      <div className="section-header">
        <div>
          <h2>Next stops</h2>
          <p>Your upcoming pending deliveries</p>
        </div>
        <Link className="customer-view-link" to="/delivery/today">
          View all <ArrowRight size={14} />
        </Link>
      </div>
      <div className="delivery-stop-list">
        {pending.map((d, i) => (
          <article key={d.delivery_id} className="delivery-stop-card">
            <span className="route-index">{String(i + 1).padStart(2, '0')}</span>
            <div className="delivery-stop-info">
              <strong>{d.customer}</strong>
              <small><MapPin size={12} /> {d.address}</small>
              <small>{d.product} · {d.quantity}</small>
            </div>
            <StatusBadge value={d.status} />
          </article>
        ))}
      </div>
    </section>
  );
}

/* ── Delivery executive welcome banner ── */
function DeliveryWelcomeBanner({ deliveries }) {
  const { user } = useAuth();
  const total = deliveries.length;
  const pending = deliveries.filter((d) => d.status === 'PENDING').length;

  return (
    <section className="delivery-welcome-banner" aria-label="Welcome">
      <div className="delivery-welcome-copy">
        <span className="eyebrow">DELIVERY ROUTE</span>
        <h2>Hello, {user?.name?.split(' ')[0] || 'Executive'}!</h2>
        {total > 0 ? (
          <p>You have <strong>{pending} pending</strong> out of <strong>{total} total</strong> deliveries today.</p>
        ) : (
          <p>No deliveries assigned yet. Check back later for new assignments.</p>
        )}
      </div>
      <div className="delivery-welcome-actions">
        <Link to="/delivery/verify" className="customer-home-primary">
          <QrCode size={16} /> Scan QR Code <ArrowRight size={14} />
        </Link>
      </div>
    </section>
  );
}

function DeliveryDashboard() {
  const resource = useEndpoint('/deliveries/today');
  if (resource.loading) return <Spinner label="Loading today's route" />;
  if (resource.error) return <ErrorState message={resource.error} onRetry={resource.refresh} />;
  const deliveries = Array.isArray(resource.data) ? resource.data : [];

  return (
    <>
      <DeliveryWelcomeBanner deliveries={deliveries} />
      <DeliveryRouteStats deliveries={deliveries} />
      <DeliveryNextStops deliveries={deliveries} />
      <DeliveryQuickActions />
    </>
  );
}

/* ── Main delivery workspace ── */
export default function DeliveryWorkspace({ page }) {
  const pages = {
    today: <DeliveryDashboard />,
    deliveries: <DeliveryToday />,
    history: <DeliveryHistory />,
    verify: <VerifyPage />,
    notifications: <NotificationsPage />,
  };

  return (
    pages[page] || (
      <PageTitle
        title="Page unavailable"
        description="This destination is not part of the delivery workspace."
      />
    )
  );
}
