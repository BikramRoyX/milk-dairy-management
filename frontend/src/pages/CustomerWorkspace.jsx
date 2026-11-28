import { Link } from 'react-router-dom';
import {
  ArrowRight, Bell, CalendarDays, ChevronRight, CreditCard, FileText,
  HeartHandshake, Milk, ShoppingBag, Truck, UserRound, MapPin, Star,
} from 'lucide-react';
import { useAuth } from '../auth.jsx';
import {
  CustomerHome, ProductsPage, SubscriptionsPage, DeliveriesPage,
  OrdersPage, BillingPage, PaymentsPage, ComplaintsPage, ProfilePage,
  NotificationsPage, useEndpoint, money, formatDate, businessToday,
} from './WorkspacePage.jsx';
import { PageTitle, StatCard, Button, Spinner, StatusBadge } from '../components/ui.jsx';

/* ── Customer welcome banner with delivery status ── */
function CustomerWelcomeBanner() {
  const { user } = useAuth();
  const deliveries = useEndpoint('/deliveries/mine');
  const rows = Array.isArray(deliveries.data) ? deliveries.data : [];
  const todayDeliveries = rows.filter(
    (d) => d.date === businessToday() && d.status === 'PENDING'
  );

  return (
    <section className="customer-welcome-banner" aria-label="Welcome">
      <div className="customer-welcome-copy">
        <span className="eyebrow">YOUR MILKROUTE</span>
        <h2>Welcome back, {user?.name?.split(' ')[0] || 'there'}!</h2>
        {todayDeliveries.length > 0 ? (
          <p>You have <strong>{todayDeliveries.length} delivery{todayDeliveries.length > 1 ? 'ies' : ''}</strong> scheduled for today.</p>
        ) : (
          <p>No deliveries scheduled for today. Browse products to place an order!</p>
        )}
      </div>
      <div className="customer-welcome-actions">
        <Link to="/customer/products" className="customer-home-primary">
          <Milk size={16} /> Browse products <ArrowRight size={14} />
        </Link>
        <Link to="/customer/deliveries" className="customer-home-primary customer-home-secondary">
          <Truck size={16} /> My deliveries <ArrowRight size={14} />
        </Link>
      </div>
    </section>
  );
}

/* ── Customer account summary cards ── */
function CustomerAccountSummary() {
  const subscriptions = useEndpoint('/subscriptions/mine');
  const orders = useEndpoint('/orders/mine?page=1&per_page=100');
  const bills = useEndpoint('/bills/mine');

  if (subscriptions.loading || orders.loading || bills.loading) return <Spinner />;

  const activeSubs = subscriptions.data?.status_counts?.ACTIVE ?? 0;
  const totalOrders = orders.data?.total ?? orders.data?.items?.length ?? 0;
  const billRows = Array.isArray(bills.data) ? bills.data : [];
  const outstanding = billRows.reduce(
    (sum, bill) => sum + Math.max(0, Number(bill.outstanding_balance) || 0), 0
  );

  return (
    <div className="customer-account-summary">
      <Link to="/customer/subscriptions" className="customer-stat-card">
        <CalendarDays size={20} />
        <div>
          <small>Active subscriptions</small>
          <strong>{activeSubs}</strong>
        </div>
        <ChevronRight size={16} />
      </Link>
      <Link to="/customer/orders" className="customer-stat-card">
        <ShoppingBag size={20} />
        <div>
          <small>Total orders</small>
          <strong>{totalOrders}</strong>
        </div>
        <ChevronRight size={16} />
      </Link>
      <Link to="/customer/invoices" className="customer-stat-card">
        <CreditCard size={20} />
        <div>
          <small>Outstanding dues</small>
          <strong>{money(outstanding)}</strong>
        </div>
        <ChevronRight size={16} />
      </Link>
    </div>
  );
}

/* ── Customer quick links ── */
function CustomerQuickLinks() {
  return (
    <section className="customer-quick-links" aria-label="Quick links">
      <h2>What would you like to do?</h2>
      <div className="customer-quick-grid">
        <Link to="/customer/products"><Milk size={20} /><span>Browse products</span><ArrowRight size={15} /></Link>
        <Link to="/customer/subscriptions"><CalendarDays size={20} /><span>Manage subscriptions</span><ArrowRight size={15} /></Link>
        <Link to="/customer/deliveries"><Truck size={20} /><span>Delivery schedule</span><ArrowRight size={15} /></Link>
        <Link to="/customer/invoices"><FileText size={20} /><span>View invoices</span><ArrowRight size={15} /></Link>
        <Link to="/customer/payments"><CreditCard size={20} /><span>Payment history</span><ArrowRight size={15} /></Link>
        <Link to="/customer/complaints"><HeartHandshake size={20} /><span>Get help</span><ArrowRight size={15} /></Link>
        <Link to="/customer/profile"><UserRound size={20} /><span>Edit profile</span><ArrowRight size={15} /></Link>
        <Link to="/customer/notifications"><Bell size={20} /><span>Notifications</span><ArrowRight size={15} /></Link>
      </div>
    </section>
  );
}

/* ── Upcoming deliveries widget ── */
function CustomerUpcomingDeliveries() {
  const deliveries = useEndpoint('/deliveries/mine');
  const rows = Array.isArray(deliveries.data) ? deliveries.data : [];
  const upcoming = rows
    .filter((d) => d.status === 'PENDING' && d.date >= businessToday())
    .sort((a, b) => String(a.date).localeCompare(String(b.date)))
    .slice(0, 5);

  if (deliveries.loading) return null;
  if (!upcoming.length) return null;

  return (
    <section className="customer-upcoming surface" aria-label="Upcoming deliveries">
      <div className="section-header">
        <div>
          <h2>Upcoming deliveries</h2>
          <p>Your next scheduled doorstep deliveries</p>
        </div>
        <Link className="customer-view-link" to="/customer/deliveries">
          View all <ArrowRight size={14} />
        </Link>
      </div>
      <div className="customer-recent-list">
        {upcoming.map((d) => (
          <div key={d.delivery_id}>
            <span className="customer-recent-icon"><Milk size={17} /></span>
            <span className="customer-recent-copy">
              <strong>{d.product}</strong>
              <small>{formatDate(d.date)} · {d.quantity}</small>
            </span>
            <StatusBadge value={d.status} />
          </div>
        ))}
      </div>
    </section>
  );
}

/* ── Main customer workspace ── */
export default function CustomerWorkspace({ page }) {
  const role = 'CUSTOMER';
  const pages = {
    home: (
      <>
        <CustomerHome />
        <CustomerWelcomeBanner />
        <CustomerAccountSummary />
        <CustomerUpcomingDeliveries />
        <CustomerQuickLinks />
      </>
    ),
    products: <ProductsPage role={role} />,
    subscriptions: <SubscriptionsPage role={role} />,
    deliveries: <DeliveriesPage role={role} />,
    orders: <OrdersPage role={role} />,
    invoices: <BillingPage role={role} />,
    payments: <PaymentsPage role={role} />,
    complaints: <ComplaintsPage role={role} />,
    profile: <ProfilePage />,
    notifications: <NotificationsPage />,
  };

  return (
    pages[page] || (
      <PageTitle
        title="Page unavailable"
        description="This destination is not part of your customer workspace."
      />
    )
  );
}
