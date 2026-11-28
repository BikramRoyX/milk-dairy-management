import { Link } from 'react-router-dom';
import {
  Boxes, CalendarDays, ChartNoAxesCombined, CreditCard, FileBarChart, FileText,
  HeartHandshake, Milk, Package, Settings, ShoppingCart, Truck, Users, UserRound,
  ArrowRight, Bell, AlertTriangle,
} from 'lucide-react';
import { useAuth } from '../auth.jsx';
import {
  AdminOverview, CustomersPage, EmployeesPage, ProductsPage,
  InventoryPage, OrdersPage, SubscriptionsPage, DeliveriesPage, BillingPage, PaymentsPage,
  ComplaintsPage, SuppliersPage, AnalyticsPage, ReportsPage, SettingsPage,
  NotificationsPage, useEndpoint, money,
} from './WorkspacePage.jsx';
import { PageTitle, StatCard, Button, Spinner } from '../components/ui.jsx';

/* ── Admin quick-action cards shown on the overview ── */
function AdminQuickActions() {
  return (
    <section className="admin-quick-actions" aria-label="Quick actions">
      <h2 className="section-title">Quick Actions</h2>
      <div className="quick-action-grid">
        <Link to="/admin/customers" className="quick-action-card">
          <Users size={22} />
          <span>Manage Customers</span>
          <small>View, add or edit customer accounts</small>
          <ArrowRight size={15} />
        </Link>
        <Link to="/admin/employees" className="quick-action-card">
          <UserRound size={22} />
          <span>Manage Staff</span>
          <small>Add delivery executives and assign areas</small>
          <ArrowRight size={15} />
        </Link>
        <Link to="/admin/products" className="quick-action-card">
          <Milk size={22} />
          <span>Product Catalogue</span>
          <small>Add, price and publish dairy products</small>
          <ArrowRight size={15} />
        </Link>
        <Link to="/admin/inventory" className="quick-action-card">
          <Boxes size={22} />
          <span>Inventory</span>
          <small>Restock, adjust and monitor levels</small>
          <ArrowRight size={15} />
        </Link>
        <Link to="/admin/orders" className="quick-action-card">
          <ShoppingCart size={22} />
          <span>Orders</span>
          <small>Review and fulfil customer orders</small>
          <ArrowRight size={15} />
        </Link>
        <Link to="/admin/deliveries" className="quick-action-card">
          <Truck size={22} />
          <span>Delivery Management</span>
          <small>Generate schedules and assign routes</small>
          <ArrowRight size={15} />
        </Link>
        <Link to="/admin/billing" className="quick-action-card">
          <FileText size={22} />
          <span>Billing</span>
          <small>Generate invoices and track payments</small>
          <ArrowRight size={15} />
        </Link>
        <Link to="/admin/subscriptions" className="quick-action-card">
          <CalendarDays size={22} />
          <span>Subscriptions</span>
          <small>Review recurring delivery plans</small>
          <ArrowRight size={15} />
        </Link>
        <Link to="/admin/analytics" className="quick-action-card">
          <ChartNoAxesCombined size={22} />
          <span>Analytics</span>
          <small>Revenue, growth and delivery charts</small>
          <ArrowRight size={15} />
        </Link>
        <Link to="/admin/reports" className="quick-action-card">
          <FileBarChart size={22} />
          <span>Reports</span>
          <small>Download CSV and Excel reports</small>
          <ArrowRight size={15} />
        </Link>
        <Link to="/admin/suppliers" className="quick-action-card">
          <Package size={22} />
          <span>Suppliers</span>
          <small>Manage procurement and purchases</small>
          <ArrowRight size={15} />
        </Link>
        <Link to="/admin/complaints" className="quick-action-card">
          <HeartHandshake size={22} />
          <span>Complaints</span>
          <small>Assign and resolve customer issues</small>
          <ArrowRight size={15} />
        </Link>
      </div>
    </section>
  );
}

/* ── Admin alerts widget — low stock + pending complaints ── */
function AdminAlerts() {
  const inventory = useEndpoint('/products/all');
  const complaints = useEndpoint('/complaints/?page=1&per_page=100');

  const lowStock = (inventory.data || []).filter(
    (p) => p.is_active && Number(p.stock_qty) <= Number(p.reorder_level)
  );
  const openComplaints = (complaints.data?.items || []).filter(
    (c) => c.status === 'OPEN'
  );

  if (inventory.loading || complaints.loading) return null;
  if (!lowStock.length && !openComplaints.length) return null;

  return (
    <section className="admin-alerts surface" aria-label="Alerts">
      <h2><AlertTriangle size={18} /> Attention needed</h2>
      {lowStock.length > 0 && (
        <div className="alert-group">
          <strong>{lowStock.length} product{lowStock.length > 1 ? 's' : ''} at or below reorder level</strong>
          <ul>
            {lowStock.slice(0, 5).map((p) => (
              <li key={p.product_id}>{p.name} — {p.stock_qty} {p.unit} remaining</li>
            ))}
            {lowStock.length > 5 && <li><Link to="/admin/inventory">View all →</Link></li>}
          </ul>
        </div>
      )}
      {openComplaints.length > 0 && (
        <div className="alert-group">
          <strong>{openComplaints.length} unassigned complaint{openComplaints.length > 1 ? 's' : ''}</strong>
          <Link to="/admin/complaints" className="alert-link">Review complaints <ArrowRight size={14} /></Link>
        </div>
      )}
    </section>
  );
}

/* ── Admin revenue summary widget ── */
function AdminRevenueSummary() {
  const { data, loading } = useEndpoint('/analytics/summary');
  if (loading || !data) return null;
  return (
    <section className="admin-revenue-strip" aria-label="Revenue summary">
      <StatCard label="Total billed" value={money(data.revenue_billed)} icon={CreditCard} />
      <StatCard label="Collected" value={money(data.revenue_collected)} icon={CreditCard} tone="blue" />
      <StatCard label="Delivery rate" value={`${data.delivery_success_rate ?? 0}%`} icon={Truck} tone="gold" />
    </section>
  );
}

/* ── Main admin workspace ── */
export default function AdminWorkspace({ page }) {
  const role = 'ADMIN';
  const pages = {
    overview: (
      <>
        <AdminOverview />
        <AdminAlerts />
        <AdminQuickActions />
      </>
    ),
    customers: <CustomersPage />,
    employees: <EmployeesPage />,
    products: <ProductsPage role={role} />,
    inventory: <InventoryPage />,
    orders: <OrdersPage role={role} />,
    subscriptions: <SubscriptionsPage role={role} />,
    deliveries: <DeliveriesPage role={role} />,
    billing: <BillingPage role={role} />,
    payments: <PaymentsPage role={role} />,
    complaints: <ComplaintsPage role={role} />,
    suppliers: <SuppliersPage />,
    analytics: <AnalyticsPage />,
    reports: <ReportsPage />,
    settings: <SettingsPage />,
    notifications: <NotificationsPage />,
  };

  return (
    pages[page] || (
      <PageTitle
        title="Page unavailable"
        description="This destination is not part of the admin workspace."
      />
    )
  );
}
