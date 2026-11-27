import { useCallback, useEffect, useRef, useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link } from 'react-router-dom';
import {
  Activity, ArrowDownToLine, ArrowRight, BadgeCheck, Banknote, Boxes, CalendarDays,
  Check, ChevronRight, CirclePlus, ClipboardList, Clock3, CreditCard, FileText, HeartHandshake,
  IndianRupee, MapPin, Milk, PackageCheck, RefreshCw, Search, ShoppingBag,
  ShoppingCart, Trash2, Truck, Users,
} from 'lucide-react';
import { Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement,
  ArcElement, Filler, Tooltip, Legend } from 'chart.js';
import { Doughnut, Line } from 'react-chartjs-2';
import { api, newIdempotencyKey } from '../api.js';
import { useAuth } from '../auth.jsx';
import {
  Button, DataTable, EmptyState, ErrorState, FieldInput, FormField, Modal,
  PageTitle, SelectField, Spinner, StatCard, StatusBadge, Toast,
} from '../components/ui.jsx';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, ArcElement, Filler, Tooltip, Legend);

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: { legend: { display: false }, tooltip: { mode: 'index', intersect: false } },
  interaction: { mode: 'index', intersect: false },
  scales: {
    x: { grid: { display: false }, border: { display: false }, ticks: { color: '#78857d' } },
    y: { border: { display: false }, grid: { color: '#edf1ee' }, ticks: { color: '#78857d' } },
  },
};

function LineChart({ rows, label, color = '#277854', moneyAxis = false, fill = true }) {
  const data = {
    labels: rows.map((item) => item.label),
    datasets: [{ label, data: rows.map((item) => Number(item.value)), borderColor: color,
      backgroundColor: fill ? `${color}20` : color, fill, tension: 0.32, pointRadius: 2,
      pointHoverRadius: 5, borderWidth: 2 }],
  };
  const options = {
    ...chartOptions,
    scales: {
      ...chartOptions.scales,
      y: { ...chartOptions.scales.y, beginAtZero: true,
        ticks: { ...chartOptions.scales.y.ticks, ...(moneyAxis ? { callback: (value) => `₹${value}` } : {}) } },
    },
    plugins: { ...chartOptions.plugins, tooltip: { callbacks: { label: (context) =>
      `${label}: ${moneyAxis ? money(context.parsed.y) : context.parsed.y}` } } },
  };
  return <div className="chart-wrap"><Line data={data} options={options} aria-label={label} role="img" /></div>;
}

function DoughnutChart({ rows }) {
  const palette = ['#247752', '#6eae85', '#d9ae61', '#7390a6', '#baa5d7'];
  const data = { labels: rows.map((item) => item.label), datasets: [{
    data: rows.map((item) => Number(item.value)), backgroundColor: rows.map((_, i) => palette[i % palette.length]),
    borderColor: '#fff', borderWidth: 3,
  }] };
  return <div className="chart-wrap chart-donut"><Doughnut data={data} options={{
    responsive: true, maintainAspectRatio: false, cutout: '62%',
    plugins: { legend: { position: 'bottom', labels: { usePointStyle: true, padding: 16 } },
      tooltip: { callbacks: { label: (context) => `${context.label}: ${money(context.parsed)}` } } },
  }} aria-label="Customers by area" role="img" /></div>;
}

function useEndpoint(path, config) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const refresh = useCallback(async () => {
    setLoading(true); setError('');
    try { setData(await api.get(path, config)); } catch (requestError) { setError(requestError.message); }
    finally { setLoading(false); }
  }, [path, config]);
  useEffect(() => { refresh(); }, [refresh]);
  return { data, setData, loading, error, refresh };
}

function useNotice() {
  const [notice, setNotice] = useState({ message: '', tone: 'success' });
  const show = (message, tone = 'success') => setNotice({ message, tone });
  const toast = <Toast message={notice.message} tone={notice.tone} onClose={() => setNotice({ message: '', tone: 'success' })} />;
  return { show, toast };
}

function formatDate(value) {
  if (!value) return '—';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? String(value) : new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium' }).format(date);
}

function businessToday() {
  const parts = new Intl.DateTimeFormat('en', { timeZone: 'Asia/Kolkata', year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(new Date());
  const values = Object.fromEntries(parts.map((part) => [part.type, part.value]));
  return `${values.year}-${values.month}-${values.day}`;
}

function offsetBusinessDate(days) {
  const [year, month, day] = businessToday().split('-').map(Number);
  const result = new Date(Date.UTC(year, month - 1, day + days));
  return result.toISOString().slice(0, 10);
}

function money(value) {
  const number = Number(value);
  return Number.isFinite(number) ? new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 2 }).format(number) : '—';
}

function Surface({ children, className = '' }) { return <section className={`surface ${className}`}>{children}</section>; }
function SectionHeader({ title, detail, action }) { return <div className="section-header"><div><h2>{title}</h2>{detail && <p>{detail}</p>}</div>{action}</div>; }

function SubmitButton({ busy, children = 'Save changes', ...props }) {
  return <Button type="submit" disabled={busy} {...props}>{busy ? 'Saving…' : children}</Button>;
}

export default function WorkspacePage({ role, page }) {
  const pages = {
    ADMIN: {
      overview: <AdminOverview />, customers: <CustomersPage />, employees: <EmployeesPage />, products: <ProductsPage role={role} />,
      inventory: <InventoryPage />, orders: <OrdersPage role={role} />, subscriptions: <SubscriptionsPage role={role} />,
      deliveries: <DeliveriesPage role={role} />, billing: <BillingPage role={role} />, payments: <PaymentsPage role={role} />,
      complaints: <ComplaintsPage role={role} />, suppliers: <SuppliersPage />, analytics: <AnalyticsPage />,
      reports: <ReportsPage />, settings: <SettingsPage />, notifications: <NotificationsPage />,
    },
    CUSTOMER: {
      home: <CustomerHome />, products: <ProductsPage role={role} />, subscriptions: <SubscriptionsPage role={role} />,
      deliveries: <DeliveriesPage role={role} />, orders: <OrdersPage role={role} />, invoices: <BillingPage role={role} />,
      payments: <PaymentsPage role={role} />, complaints: <ComplaintsPage role={role} />, profile: <ProfilePage />,
      notifications: <NotificationsPage />,
    },
    DELIVERY: {
      today: <DeliveryToday />, deliveries: <DeliveryToday />, history: <DeliveryHistory />, verify: <VerifyPage />,
      notifications: <NotificationsPage />,
    },
  };
  return pages[role]?.[page] || <PageTitle title="Page unavailable" description="This destination is not part of your role workspace." />;
}

function AdminOverview() {
  const { user } = useAuth();
  const { data, loading, error, refresh } = useEndpoint('/analytics/summary');
  const businessDetails = [user?.business_name, user?.area && `Service area: ${user.area}`]
    .filter(Boolean).join(' · ');
  return <>
    <PageTitle eyebrow="DAIRY OPERATIONS" title="Overview" description={`${businessDetails ? `${businessDetails}. ` : ''}A live view of billing, deliveries and customer activity.`} action={<Button variant="outline" onClick={refresh}><RefreshCw size={16} />Refresh</Button>} />
    {loading ? <Spinner /> : error ? <ErrorState message={error} onRetry={refresh} /> : <>
      <div className="stats-grid">
        <StatCard label="Billed to date" value={money(data?.revenue_billed)} detail="Invoiced revenue" icon={Banknote} />
        <StatCard label="Collected" value={money(data?.revenue_collected)} detail="Payments recorded" icon={CreditCard} tone="blue" />
        <StatCard label="Delivery success" value={`${data?.delivery_success_rate ?? 0}%`} detail="Delivered vs failed or missed attempts" icon={Truck} tone="gold" />
        <StatCard label="Customer rating" value={data?.avg_complaint_rating == null ? '—' : `${Number(data.avg_complaint_rating).toFixed(1)} / 5`} detail="Resolved complaint ratings" icon={BadgeCheck} tone="violet" />
      </div>
      <div className="dashboard-grid">
        <Surface><SectionHeader title="Sales by product" detail="Recorded delivered subscriptions" />
          {data?.sales_by_product?.length ? <LineChart rows={data.sales_by_product} label="Sales" moneyAxis /> : <EmptyState title="No sales recorded yet">Sales will appear after deliveries are confirmed.</EmptyState>}
        </Surface>
        <Surface><SectionHeader title="Customers by area" detail="Delivered subscription sales" />
          {data?.sales_by_area?.length ? <DoughnutChart rows={data.sales_by_area} /> : <EmptyState title="No area data">Area totals appear after deliveries are confirmed.</EmptyState>}
        </Surface>
      </div>
      <Surface><SectionHeader title="Customer growth" detail="Customer account creation by month" />
        {data?.customer_growth?.length ? <LineChart rows={data.customer_growth} label="Customers" color="#477b5a" /> : <EmptyState title="No customer growth data">New customer registrations will appear here.</EmptyState>}
      </Surface>
    </>}
  </>;
}

function CustomerHome() {
  const { user } = useAuth();
  const profile = useEndpoint('/customers/me');
  const orders = useEndpoint('/orders/mine?page=1&per_page=100');
  const subscriptions = useEndpoint('/subscriptions/mine');
  const deliveries = useEndpoint('/deliveries/mine');
  const products = useEndpoint('/products/?page=1&per_page=100');
  const bills = useEndpoint('/bills/mine');
  const loading = profile.loading || orders.loading || subscriptions.loading || deliveries.loading || products.loading || bills.loading;
  const error = profile.error || orders.error || subscriptions.error || deliveries.error || products.error || bills.error;
  const deliveryRows = Array.isArray(deliveries.data) ? deliveries.data : [];
  const nextDelivery = deliveryRows.filter((item) => item.status === 'PENDING' && item.date >= businessToday())
    .sort((a, b) => String(a.date).localeCompare(String(b.date)))[0];
  const recentDeliveries = deliveryRows.filter((item) => item.status === 'DELIVERED')
    .sort((a, b) => String(b.date).localeCompare(String(a.date))).slice(0, 3);
  const billRows = Array.isArray(bills.data) ? bills.data : [];
  const outstanding = billRows.reduce((sum, bill) => sum + Math.max(0, Number(bill.outstanding_balance) || 0), 0);
  const recommended = (products.data?.items || []).filter((product) => product.available).slice(0, 4);
  const defaultAddress = profile.data?.addresses?.find((address) => address.is_default) || profile.data?.addresses?.[0];
  return <>
    <PageTitle eyebrow="YOUR MILKROUTE" title={`${customerGreeting()}, ${accountDisplayName(profile.data?.name, user?.name, user?.email)}`} description="Your next delivery, orders, and account at a glance." action={<Link className="customer-address-link" to="/customer/profile"><MapPin size={16} /><span>{defaultAddress?.label || 'Delivery address'} · {defaultAddress?.address || profile.data?.address || 'Add your address'}</span><ChevronRight size={16} /></Link>} />
    {loading ? <Spinner /> : error ? <ErrorState message={error} onRetry={() => [profile.refresh(), orders.refresh(), subscriptions.refresh(), deliveries.refresh(), products.refresh(), bills.refresh()]} /> : <>
      <section className="customer-home-delivery" aria-labelledby="customer-next-delivery-heading">
        <div className="customer-home-delivery-copy"><span className="customer-home-eyebrow"><Truck size={15} /> NEXT DELIVERY</span><h2 id="customer-next-delivery-heading">{nextDelivery ? nextDelivery.product : 'No delivery scheduled yet'}</h2>
          {nextDelivery ? <p>{nextDelivery.quantity} · {formatDate(nextDelivery.date)} · {nextDelivery.order_id ? `Order #${nextDelivery.order_id}` : 'Subscription delivery'}</p> : <p>Browse products to place an order or start a recurring delivery plan.</p>}
          <div className="customer-home-delivery-actions">{nextDelivery && <StatusBadge value={nextDelivery.status} />}<Link className="customer-home-primary" to={nextDelivery ? '/customer/deliveries' : '/customer/products'}>{nextDelivery ? 'View delivery schedule' : 'Browse products'}<ArrowRight size={16} /></Link></div>
        </div><div className="customer-home-delivery-art" aria-hidden="true"><Truck size={48} strokeWidth={1.5} /><span><Check size={14} /> Delivery updates</span></div>
      </section>

      <div className="customer-home-summary">
        <Link to="/customer/subscriptions" className="customer-summary-card"><span className="customer-summary-icon"><CalendarDays size={18} /></span><span><small>Active plans</small><strong>{subscriptions.data?.status_counts?.ACTIVE ?? 0}</strong><em>Manage subscriptions</em></span><ChevronRight size={17} /></Link>
        <Link to="/customer/orders" className="customer-summary-card"><span className="customer-summary-icon customer-summary-green"><ShoppingBag size={18} /></span><span><small>Orders placed</small><strong>{orders.data?.total ?? orders.data?.items?.length ?? 0}</strong><em>View order history</em></span><ChevronRight size={17} /></Link>
        <Link to="/customer/invoices" className="customer-summary-card"><span className="customer-summary-icon customer-summary-amber"><IndianRupee size={18} /></span><span><small>Outstanding dues</small><strong>{money(outstanding)}</strong><em>Review invoices</em></span><ChevronRight size={17} /></Link>
      </div>

      <section className="customer-home-quick" aria-label="Customer quick actions">
        <div className="customer-home-section-heading"><div><span className="customer-home-eyebrow">QUICK ACTIONS</span><h2>What would you like to do?</h2></div></div>
        <div className="customer-quick-grid">
          <Link to="/customer/products"><Milk size={20} /><span>Browse products</span><ArrowRight size={15} /></Link>
          <Link to="/customer/subscriptions"><CalendarDays size={20} /><span>Manage subscription</span><ArrowRight size={15} /></Link>
          <Link to="/customer/deliveries"><Truck size={20} /><span>Delivery schedule</span><ArrowRight size={15} /></Link>
          <Link to="/customer/invoices"><FileText size={20} /><span>View invoices</span><ArrowRight size={15} /></Link>
          <Link to="/customer/payments"><CreditCard size={20} /><span>Payment history</span><ArrowRight size={15} /></Link>
          <Link to="/customer/complaints"><HeartHandshake size={20} /><span>Get help</span><ArrowRight size={15} /></Link>
        </div>
      </section>

      <div className="customer-home-lower-grid">
        <Surface><SectionHeader title="Recent deliveries" detail="Your latest completed doorstep deliveries" action={<Link className="customer-view-link" to="/customer/deliveries">View all <ArrowRight size={14} /></Link>} />
          {recentDeliveries.length ? <div className="customer-recent-list">{recentDeliveries.map((item) => <div key={item.delivery_id}><span className="customer-recent-icon"><Milk size={17} /></span><span className="customer-recent-copy"><strong>{item.product}</strong><small>{formatDate(item.date)} · {item.quantity}</small></span><StatusBadge value={item.status} /></div>)}</div> : <EmptyState title="No completed deliveries yet">Completed delivery history will show here.</EmptyState>}
        </Surface>
        <Surface><SectionHeader title="Available products" detail="From your dairy’s live catalogue" action={<Link className="customer-view-link" to="/customer/products">Browse all <ArrowRight size={14} /></Link>} />
          {recommended.length ? <div className="customer-recommended-list">{recommended.map((product) => <Link key={product.product_id} to="/customer/products" className="customer-recommended-product"><ProductImage product={product} className="customer-recommended-image" /><span><strong>{product.name}</strong><small>{money(product.price_per_unit)} / {product.unit}</small></span><ChevronRight size={16} /></Link>)}</div> : <EmptyState title="No products available">Published products will appear here when your dairy adds them.</EmptyState>}
        </Surface>
      </div>
    </>}
  </>;
}

function accountDisplayName(...values) {
  const value = values.find((candidate) => typeof candidate === 'string' && candidate.trim() && !candidate.includes('@'));
  if (value) return value.trim();
  const email = values.find((candidate) => typeof candidate === 'string' && candidate.includes('@'));
  const localPart = email?.split('@')[0]?.replace(/[._-]+/g, ' ').trim();
  if (!localPart) return 'there';
  return localPart.split(/\s+/).map((part) => part.charAt(0).toUpperCase() + part.slice(1)).join(' ');
}

function customerGreeting() {
  const hour = Number(new Intl.DateTimeFormat('en-IN', { timeZone: 'Asia/Kolkata', hour: 'numeric', hourCycle: 'h23' }).format(new Date()));
  return hour < 12 ? 'Good morning' : hour < 17 ? 'Good afternoon' : 'Good evening';
}

function CustomersPage() {
  const [serverPage, setServerPage] = useState(1);
  const [serverQuery, setServerQuery] = useState('');
  const resource = useEndpoint(`/customers/?page=${serverPage}&per_page=25${serverQuery ? `&q=${encodeURIComponent(serverQuery)}` : ''}`);
  const searchCustomers = useCallback((query) => { setServerQuery(query); setServerPage(1); }, []);
  const { show, toast } = useNotice();
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [busy, setBusy] = useState(false);
  const form = useForm();
  const saveCustomer = async (values) => {
    setBusy(true);
    try {
      if (editing) await api.patch(`/customers/${editing.user_id}`, values);
      else await api.post('/customers/', values);
      show(editing ? 'Customer updated.' : 'Customer created.'); setOpen(false); setEditing(null); form.reset(); resource.refresh();
    } catch (error) { show(error.message, 'error'); } finally { setBusy(false); }
  };
  const edit = (row) => { setEditing(row); form.reset(row); setOpen(true); };
  const rows = resource.data?.items || [];
  const columns = [
    { key: 'name', label: 'Customer', render: (row) => <div className="table-person"><span className="mini-avatar">{row.name?.slice(0, 1)}</span><span><strong>{row.name}</strong><small>{row.email}</small></span></div> },
    { key: 'phone', label: 'Phone' }, { key: 'area', label: 'Delivery area' },
    { key: 'is_active', label: 'Account', render: (row) => <StatusBadge value={row.is_active ? 'ACTIVE' : 'INACTIVE'} /> },
    { key: 'actions', label: 'Action', searchable: false, render: (row) => <div className="table-actions"><Button variant="quiet" onClick={() => edit(row)}>Edit</Button><Button variant="quiet" onClick={() => toggleCustomer(row, resource, show)}>{row.is_active ? 'Deactivate' : 'Reactivate'}</Button></div> },
  ];
  return <>
    <PageTitle eyebrow="CUSTOMER RELATIONSHIPS" title="Customers" description="Customer accounts, contact details and delivery areas." action={<Button onClick={() => { setEditing(null); form.reset(); setOpen(true); }}><CirclePlus size={16} />Add customer</Button>} />
    <DataTable columns={columns} rows={rows} loading={resource.loading} error={resource.error} onRetry={resource.refresh} searchHint="Search name, email or phone" emptyTitle="No customers yet" pageInfo={resource.data} onServerPageChange={setServerPage} onServerSearch={searchCustomers} />
    {open && <Modal title={editing ? 'Edit customer' : 'Add customer'} onClose={() => { setOpen(false); setEditing(null); }}><form className="form-grid" onSubmit={form.handleSubmit(saveCustomer)}>
      <FieldInput label="Full name" register={form.register('name', { required: 'Required', maxLength: 100 })} error={form.formState.errors.name?.message} />
      {!editing && <FieldInput label="Email" type="email" register={form.register('email', { required: 'Required', pattern: { value: /^\S+@\S+\.\S+$/, message: 'Enter a valid email' } })} error={form.formState.errors.email?.message} />}
      {!editing && <FieldInput label="Initial password" type="password" register={form.register('password', { required: 'Required', minLength: { value: 8, message: 'Use at least 8 characters' }, maxLength: 72 })} error={form.formState.errors.password?.message} />}
      <FieldInput label="Phone" register={form.register('phone', { required: 'Required', maxLength: 15 })} error={form.formState.errors.phone?.message} />
      <FieldInput label="Address" register={form.register('address', { required: 'Required', maxLength: 2000 })} error={form.formState.errors.address?.message} />
      <FieldInput label="Area" register={form.register('area', { required: 'Required', maxLength: 60 })} error={form.formState.errors.area?.message} />
      {editing && <label className="checkbox-field"><input type="checkbox" {...form.register('is_active')} />Account active</label>}
      <div className="form-actions"><Button type="button" variant="outline" onClick={() => setOpen(false)}>Cancel</Button><SubmitButton busy={busy}>{editing ? 'Save customer' : 'Create customer'}</SubmitButton></div>
    </form></Modal>}{toast}
  </>;
}

async function toggleCustomer(row, resource, show) {
  if (!window.confirm(`${row.is_active ? 'Deactivate' : 'Reactivate'} ${row.name}'s account?`)) return;
  try { await api.patch(`/customers/${row.user_id}`, { is_active: !row.is_active }); show(`Customer account ${row.is_active ? 'deactivated' : 'reactivated'}.`); resource.refresh(); }
  catch (error) { show(error.message, 'error'); }
}

function EmployeesPage() {
  const resource = useEndpoint('/auth/staff');
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const { show, toast } = useNotice();
  const { register, handleSubmit, reset, formState: { errors } } = useForm();
  const submit = async (values) => {
    setBusy(true);
    try { await api.post('/auth/staff', values); setOpen(false); reset(); show('Delivery executive created.'); resource.refresh(); }
    catch (error) { show(error.message, 'error'); } finally { setBusy(false); }
  };
  const rows = resource.data || [];
  const columns = [
    { key: 'name', label: 'Executive', render: (row) => <div className="table-person"><span className="mini-avatar">{row.name?.slice(0, 1)}</span><span><strong>{row.name}</strong><small>{row.email}</small></span></div> },
    { key: 'phone', label: 'Phone' }, { key: 'area', label: 'Assigned area' },
    { key: 'vehicle_number', label: 'Vehicle' }, { key: 'is_active', label: 'Status', render: (row) => <StatusBadge value={row.is_active ? 'ACTIVE' : 'INACTIVE'} /> },
    { key: 'actions', label: '', searchable: false, render: (row) => <div className="table-actions"><Button variant="quiet" onClick={() => editStaffArea(row, resource, show)}>Change area</Button><Button variant="quiet" onClick={() => updateStaff(row, resource, show)}>{row.is_active ? 'Deactivate' : 'Reactivate'}</Button></div> },
  ];
  return <>
    <PageTitle eyebrow="PEOPLE & ACCESS" title="Employees" description="Manage delivery executives, assigned areas and account access." action={<Button onClick={() => setOpen(true)}><CirclePlus size={16} />Add executive</Button>} />
    <DataTable columns={columns} rows={rows} loading={resource.loading} error={resource.error} onRetry={resource.refresh} />
    {open && <Modal title="Add delivery executive" onClose={() => setOpen(false)}><form className="form-grid" onSubmit={handleSubmit(submit)}>
      <FieldInput label="Full name" register={register('name', { required: 'Required', maxLength: 100 })} error={errors.name?.message} />
      <FieldInput label="Email" type="email" register={register('email', { required: 'Required', pattern: { value: /^\S+@\S+\.\S+$/, message: 'Enter a valid email' } })} error={errors.email?.message} />
      <FieldInput label="Temporary password" type="password" register={register('password', { required: 'Required', minLength: { value: 8, message: 'Use at least 8 characters' }, maxLength: 72 })} error={errors.password?.message} />
      <FieldInput label="Phone" register={register('phone', { required: 'Required', maxLength: 15 })} error={errors.phone?.message} />
      <FieldInput label="Home address" register={register('address', { required: 'Required' })} error={errors.address?.message} />
      <FieldInput label="Home area" register={register('area', { required: 'Required' })} error={errors.area?.message} />
      <FieldInput label="Assigned delivery area" register={register('assigned_area', { required: 'Required' })} error={errors.assigned_area?.message} />
      <FieldInput label="Vehicle number" register={register('vehicle_number', { maxLength: { value: 20, message: 'Use 20 characters or fewer' } })} error={errors.vehicle_number?.message} maxLength={20} />
      <div className="form-actions"><Button type="button" variant="outline" onClick={() => setOpen(false)}>Cancel</Button><SubmitButton busy={busy}>Create executive</SubmitButton></div>
    </form></Modal>}{toast}
  </>;
}

async function updateStaff(row, resource, show) {
  if (!window.confirm(`${row.is_active ? 'Disable' : 'Enable'} access for ${row.name}?`)) return;
  try { await api.patch(`/auth/staff/${row.user_id}`, { is_active: !row.is_active }); show('Executive account updated.'); resource.refresh(); }
  catch (error) { show(error.message, 'error'); }
}

async function editStaffArea(row, resource, show) {
  const assigned_area = window.prompt(`Assigned delivery area for ${row.name}:`, row.area);
  if (assigned_area === null || !assigned_area.trim()) return;
  try { await api.patch(`/auth/staff/${row.user_id}`, { assigned_area: assigned_area.trim() }); show('Delivery area updated.'); resource.refresh(); }
  catch (error) { show(error.message, 'error'); }
}

function ProductsPage({ role }) {
  const isAdmin = role === 'ADMIN';
  const [productPage, setProductPage] = useState(1);
  const [productQuery, setProductQuery] = useState('');
  const productQueryString = `page=${productPage}&per_page=25${productQuery ? `&q=${encodeURIComponent(productQuery)}` : ''}`;
  const [catalogPage, setCatalogPage] = useState(1);
  const [catalogQuery, setCatalogQuery] = useState('');
  const [catalogSearch, setCatalogSearch] = useState('');
  const [catalogCategory, setCatalogCategory] = useState('All');
  const catalogQueryString = `page=${catalogPage}&per_page=12${catalogQuery ? `&q=${encodeURIComponent(catalogQuery)}` : ''}${catalogCategory !== 'All' ? `&category=${encodeURIComponent(catalogCategory)}` : ''}`;
  const resource = useEndpoint(isAdmin ? `/products/manage?${productQueryString}` : `/products/?${catalogQueryString}`);
  const categoryResource = useEndpoint('/products/categories');
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [busy, setBusy] = useState(false);
  const [quantity, setQuantity] = useState({});
  const [planChoices, setPlanChoices] = useState({});
  const [planDates, setPlanDates] = useState({});
  const [pendingItems, setPendingItems] = useState({});
  const [cart, setCart] = useState(() => {
    try { return JSON.parse(sessionStorage.getItem('milkroute-cart') || '[]'); } catch { return []; }
  });
  const [checkoutOpen, setCheckoutOpen] = useState(false);
  const [savedAddresses, setSavedAddresses] = useState([]);
  const [selectedAddress, setSelectedAddress] = useState('');
  const [deliveryDate, setDeliveryDate] = useState(() => offsetBusinessDate(1));
  const pendingRef = useRef(new Set());
  const cartOrderKey = useRef(sessionStorage.getItem('milkroute-cart-order-key'));
  const { show, toast } = useNotice();
  const { register, handleSubmit, reset, watch, formState: { errors } } = useForm({ defaultValues: { unit: 'litre', category: 'Milk', stock_qty: 0, reorder_level: 0 } });
  const imagePreview = watch('image_url');
  useEffect(() => { sessionStorage.setItem('milkroute-cart', JSON.stringify(cart)); }, [cart]);
  useEffect(() => {
    const timer = window.setTimeout(() => { setCatalogQuery(catalogSearch.trim()); setCatalogPage(1); }, 250);
    return () => window.clearTimeout(timer);
  }, [catalogSearch]);
  const products = isAdmin ? resource.data?.items || [] : resource.data?.items || [];
  const searchManagedProducts = useCallback((query) => { setProductQuery(query); setProductPage(1); }, []);
  const categories = ['All', ...(categoryResource.data || [])];
  const visibleProducts = products;
  const addProduct = async (values) => {
    setBusy(true);
    try {
      const payload = { ...values, price_per_unit: Number(values.price_per_unit), reorder_level: Number(values.reorder_level) };
      if (editing) { delete payload.stock_qty; await api.put(`/products/${editing.product_id}`, payload); }
      else { payload.stock_qty = Number(values.stock_qty); await api.post('/products/', payload); }
      setOpen(false); setEditing(null); reset(); show(editing ? 'Product updated.' : 'Product added to the catalogue.'); resource.refresh();
    }
    catch (error) { show(error.message, 'error'); } finally { setBusy(false); }
  };
  const addToCart = (product) => {
    const amount = Number(quantity[product.product_id] || 1);
    if (!Number.isFinite(amount) || amount <= 0) { show('Enter a valid quantity.', 'error'); return; }
    if (Number.isFinite(Number(product.stock_qty)) && amount > Number(product.stock_qty)) {
      show(`Only ${product.stock_qty} ${product.unit} currently available.`, 'error'); return;
    }
    const current = cart.find((item) => item.product.product_id === product.product_id);
    if (Number.isFinite(Number(product.stock_qty)) && Number(current?.quantity || 0) + amount > Number(product.stock_qty)) {
      show(`Only ${product.stock_qty} ${product.unit} currently available.`, 'error'); return;
    }
    cartOrderKey.current = null;
    sessionStorage.removeItem('milkroute-cart-order-key');
    setCart((items) => {
      const existing = items.find((item) => item.product.product_id === product.product_id);
      return existing
        ? items.map((item) => item.product.product_id === product.product_id
          ? { ...item, quantity: Number(item.quantity) + amount } : item)
        : [...items, { product, quantity: amount }];
    });
    show(`${product.name} added to your cart.`);
  };
  const openCheckout = async () => {
    try {
      const rows = await api.get('/customers/me/addresses');
      setSavedAddresses(rows);
      setSelectedAddress(String(rows.find((row) => row.is_default)?.address_id || rows[0]?.address_id || ''));
      setCheckoutOpen(true);
    } catch (error) { show(error.message, 'error'); }
  };
  const checkout = async (event) => {
    event.preventDefault();
    if (!cart.length || pendingRef.current.has('checkout')) return;
    pendingRef.current.add('checkout');
    setPendingItems((all) => ({ ...all, checkout: true }));
    const key = cartOrderKey.current || (cartOrderKey.current = newIdempotencyKey());
    sessionStorage.setItem('milkroute-cart-order-key', key);
    try {
      const order = await api.post('/orders/', {
        delivery_date: deliveryDate,
        ...(selectedAddress ? { address_id: Number(selectedAddress) } : {}),
        items: cart.map(({ product, quantity: amount }) => ({ product_id: product.product_id, quantity: Number(amount) })),
      }, { headers: { 'Idempotency-Key': key } });
      show(order.assignment_status === 'AWAITING_ASSIGNMENT'
        ? `Order #${order.order_id} placed. The dairy team will confirm a delivery executive.`
        : `Order #${order.order_id} placed for ${formatDate(order.delivery_date)}.`);
      setCart([]); cartOrderKey.current = null; sessionStorage.removeItem('milkroute-cart-order-key'); sessionStorage.removeItem('milkroute-cart'); setCheckoutOpen(false); resource.refresh();
    } catch (error) { show(error.message, 'error'); }
    finally { pendingRef.current.delete('checkout'); setPendingItems((all) => ({ ...all, checkout: false })); }
  };
  const subscribe = async (product) => {
    if (pendingRef.current.has(product.product_id)) return;
    const amount = Number(quantity[product.product_id] || 1);
    if (!Number.isFinite(amount) || amount <= 0) { show('Enter a valid quantity.', 'error'); return; }
    pendingRef.current.add(product.product_id); setPendingItems((all) => ({ ...all, [product.product_id]: true }));
    try {
      const dates = planDates[product.product_id] || {};
      if (dates.start_date && dates.start_date < businessToday()) {
        show('Choose a subscription start date from today onward.', 'error'); return;
      }
      if (dates.end_date && dates.start_date && dates.end_date < dates.start_date) {
        show('The subscription end date must be on or after its start date.', 'error'); return;
      }
      await api.post('/subscriptions/', { product_id: product.product_id, quantity: amount,
        plan_type: planChoices[product.product_id] || 'DAILY', ...(dates.start_date ? { start_date: dates.start_date } : {}),
        ...(dates.end_date ? { end_date: dates.end_date } : {}) });
      show(`${(planChoices[product.product_id] || 'DAILY').toLowerCase()} subscription started.`);
      resource.refresh();
    }
    catch (error) { show(error.message, 'error'); }
    finally { pendingRef.current.delete(product.product_id); setPendingItems((all) => ({ ...all, [product.product_id]: false })); }
  };
  const columns = [
    { key: 'name', label: 'Product', render: (row) => <div className="table-person"><ProductImage product={row} className="product-mark" /><span><strong>{row.name}</strong><small>{row.category}</small></span></div> },
    { key: 'unit', label: 'Unit' }, { key: 'price_per_unit', label: 'Price', render: (row) => money(row.price_per_unit) },
    { key: 'stock_qty', label: 'In stock', render: (row) => `${row.stock_qty} ${row.unit}` },
    { key: 'is_active', label: 'Status', render: (row) => <StatusBadge value={row.is_active ? (row.available === false || Number(row.stock_qty) <= 0 ? 'OUT_OF_STOCK' : 'ACTIVE') : 'INACTIVE'} /> },
    ...(isAdmin ? [{ key: 'actions', label: '', searchable: false, render: (row) => <div className="table-actions"><Button variant="quiet" onClick={() => { setEditing(row); reset(row); setOpen(true); }}>Edit</Button><Button variant="quiet" onClick={() => toggleProduct(row, resource, show)}>{row.is_active ? 'Deactivate' : 'Reactivate'}</Button></div> }] : [
      { key: 'quantity', label: 'Qty', searchable: false, render: (row) => <input className="table-quantity" type="number" min="0.01" step="0.01" aria-label={`Quantity of ${row.name}`} value={quantity[row.product_id] ?? 1} onChange={(event) => setQuantity((all) => ({ ...all, [row.product_id]: event.target.value }))} /> },
      { key: 'frequency', label: 'Plan', searchable: false, render: (row) => <div className="plan-fields"><select className="table-select" aria-label={`Delivery frequency for ${row.name}`} value={planChoices[row.product_id] || 'DAILY'} onChange={(event) => setPlanChoices((all) => ({ ...all, [row.product_id]: event.target.value }))}><option value="DAILY">Daily</option><option value="WEEKLY">Weekly</option><option value="MONTHLY">Monthly</option></select><input className="table-select" type="date" aria-label={`Start date for ${row.name}`} value={planDates[row.product_id]?.start_date || ''} onChange={(event) => setPlanDates((all) => ({ ...all, [row.product_id]: { ...all[row.product_id], start_date: event.target.value } }))} /><input className="table-select" type="date" aria-label={`End date for ${row.name}`} value={planDates[row.product_id]?.end_date || ''} onChange={(event) => setPlanDates((all) => ({ ...all, [row.product_id]: { ...all[row.product_id], end_date: event.target.value } }))} /></div> },
      { key: 'actions', label: 'Order / Subscribe', searchable: false, render: (row) => <div className="table-actions"><Button variant="quiet" disabled={!row.available || pendingItems[row.product_id]} onClick={() => addToCart(row)}>Add to cart</Button><Button variant="quiet" disabled={!row.available || pendingItems[row.product_id]} onClick={() => subscribe(row)}>Subscribe</Button></div> },
    ]),
  ];
  return <>
    <PageTitle eyebrow={isAdmin ? 'CATALOGUE & PRICING' : 'FRESH FROM THE DAIRY'} title={isAdmin ? 'Products' : 'Browse products'} description={isAdmin ? 'Manage product names, categories, units and prices.' : 'Choose a one-time order or start a daily recurring delivery.'} action={isAdmin ? <Button onClick={() => { setEditing(null); reset({ unit: 'litre', category: 'Milk', stock_qty: 0, reorder_level: 0 }); setOpen(true); }}><CirclePlus size={16} />Add product</Button> : <Button variant="outline" onClick={resource.refresh}><RefreshCw size={16} />Refresh</Button>} />
    {!isAdmin && <>
      <section className="catalog-intro" aria-label="Browse the product catalogue">
        <div className="catalog-intro-copy"><span className="eyebrow">FRESH, EVERY DAY</span><h2>Goodness from your local dairy.</h2><p>Choose what you need today or set up a regular delivery to your door.</p></div>
        <div className="catalog-intro-mark" aria-hidden="true"><Milk size={42} strokeWidth={1.4} /></div>
      </section>
      <div className="catalog-toolbar">
        <label className="catalog-search"><Search size={17} aria-hidden="true" /><span className="sr-only">Search products</span><input value={catalogSearch} onChange={(event) => setCatalogSearch(event.target.value)} placeholder="Search milk, curd, paneer…" /></label>
        <div className="catalog-categories" aria-label="Filter by category">{categories.map((category) => <button key={category} type="button" aria-pressed={catalogCategory === category} className={catalogCategory === category ? 'catalog-category-active' : ''} onClick={() => { setCatalogCategory(category); setCatalogPage(1); }}>{category}</button>)}</div>
        {!isAdmin && <label className="catalog-delivery-date"><CalendarDays size={16} aria-hidden="true" /><span>One-time order delivery date</span><input type="date" min={offsetBusinessDate(1)} max={offsetBusinessDate(60)} value={deliveryDate} onChange={(event) => setDeliveryDate(event.target.value)} /></label>}
      </div>
      {resource.loading ? <Spinner /> : resource.error ? <ErrorState message={resource.error === 'Internal server error' ? 'The catalogue service could not read its database. Try again, or contact your dairy administrator to verify the database migration.' : resource.error} onRetry={resource.refresh} /> : visibleProducts.length ? <div className="catalog-grid">
      {visibleProducts.map((product, index) => {
          const available = product.available !== false && product.is_active !== false;
          const selectedQuantity = Number(quantity[product.product_id] ?? 1);
          const planType = planChoices[product.product_id] || 'DAILY';
          const planStart = planDates[product.product_id]?.start_date || businessToday();
          const planEnd = planDates[product.product_id]?.end_date || '';
          const perDelivery = Number(product.price_per_unit) * selectedQuantity;
          return <article className="catalog-card" key={product.product_id} style={{ '--card-index': index }}>
            <div className={`catalog-art catalog-art-${index % 4}`}><ProductImage product={product} className="catalog-product-icon" /><span className={`catalog-availability ${available ? '' : 'catalog-sold-out'}`}><i />{available ? 'Fresh & available' : 'Currently unavailable'}</span></div>
            <div className="catalog-card-body"><div className="catalog-card-heading"><div><span className="catalog-category-label">{product.category || 'Dairy'}</span><h2>{product.name}</h2></div><span className="catalog-unit">per {product.unit}</span></div>
              <p className="catalog-description">{product.description || 'Product details are available from the dairy team.'}</p>
              <div className="catalog-price-row"><strong>{money(product.price_per_unit)}</strong><span>per {product.unit}</span><span className="catalog-stock">{available ? (product.stock_qty != null ? `${product.stock_qty} ${product.unit} in stock` : 'Available now') : 'Restocking soon'}</span></div>
              <label className="catalog-quantity">Quantity <span><input type="number" min="0.01" step="0.01" aria-label={`Quantity of ${product.name}`} value={quantity[product.product_id] ?? 1} onChange={(event) => setQuantity((all) => ({ ...all, [product.product_id]: event.target.value }))} /> {product.unit}</span></label>
              <label className="catalog-plan">Recurring delivery <select aria-label={`Subscription frequency for ${product.name}`} value={planChoices[product.product_id] || 'DAILY'} onChange={(event) => setPlanChoices((all) => ({ ...all, [product.product_id]: event.target.value }))}><option value="DAILY">Every day</option><option value="WEEKLY">Weekly</option><option value="MONTHLY">Monthly</option></select></label>
              <div className="catalog-plan-dates">
                <label>Starts<input type="date" min={businessToday()} value={planDates[product.product_id]?.start_date || ''} onChange={(event) => setPlanDates((all) => ({ ...all, [product.product_id]: { ...all[product.product_id], start_date: event.target.value } }))} aria-label={`Subscription start date for ${product.name}`} /></label>
                <label>Ends (optional)<input type="date" min={planStart} value={planEnd} onChange={(event) => setPlanDates((all) => ({ ...all, [product.product_id]: { ...all[product.product_id], end_date: event.target.value } }))} aria-label={`Subscription end date for ${product.name}`} /></label>
              </div>
              <div className="subscription-preview" aria-live="polite"><span>{planType === 'DAILY' ? 'Daily' : planType === 'WEEKLY' ? 'Weekly' : 'Monthly'} delivery</span><strong>{Number.isFinite(perDelivery) && perDelivery > 0 ? `${money(perDelivery)} per delivery` : 'Enter a valid quantity'}</strong><small>{Number.isFinite(selectedQuantity) && selectedQuantity > 0 ? `${selectedQuantity} ${product.unit} · starts ${formatDate(planStart)}${planEnd ? ` · ends ${formatDate(planEnd)}` : ''}` : 'Quantity must be greater than zero'}</small></div>
              <div className="catalog-actions"><Button variant="outline" disabled={!available || pendingItems[product.product_id]} onClick={() => addToCart(product)}><ShoppingCart size={16} />Add to cart</Button><Button disabled={!available || pendingItems[product.product_id]} onClick={() => subscribe(product)}><CalendarDays size={16} />{pendingItems[product.product_id] ? 'Please wait…' : 'Subscribe'}</Button></div>
            </div>
          </article>;
        })}
      </div> : <EmptyState title={catalogQuery || catalogCategory !== 'All' ? 'No matching products' : 'No products available yet'}>{catalogQuery || catalogCategory !== 'All' ? 'Try another search or category.' : 'The dairy team has not published products yet. Once an administrator adds available products, they will appear here.'}</EmptyState>}
      {resource.data?.pages > 1 && <nav className="catalog-pagination" aria-label="Product catalogue pages"><Button variant="outline" disabled={catalogPage <= 1} onClick={() => setCatalogPage((page) => page - 1)}>Previous</Button><span>Page {catalogPage} of {resource.data.pages} · {resource.data.total} products</span><Button variant="outline" disabled={catalogPage >= resource.data.pages} onClick={() => setCatalogPage((page) => page + 1)}>Next</Button></nav>}
      {cart.length > 0 && <section className="cart-summary" aria-label="Shopping cart">
        <div><span className="eyebrow">YOUR BASKET</span><h2>{cart.length} {cart.length === 1 ? 'product' : 'products'} · {money(cart.reduce((sum, item) => sum + Number(item.product.price_per_unit) * Number(item.quantity), 0))}</h2>
          <ul>{cart.map((item) => <li key={item.product.product_id}><span>{item.product.name} · {item.quantity} {item.product.unit}</span><span>{money(Number(item.product.price_per_unit) * Number(item.quantity))}</span>
            <input className="cart-quantity" type="number" min="0.01" step="0.01" aria-label={`Cart quantity for ${item.product.name}`} value={item.quantity} onChange={(event) => { cartOrderKey.current = null; sessionStorage.removeItem('milkroute-cart-order-key'); setCart((rows) => rows.map((row) => row.product.product_id === item.product.product_id ? { ...row, quantity: event.target.value } : row)); }} />
            <button type="button" className="icon-button" aria-label={`Remove ${item.product.name}`} onClick={() => { cartOrderKey.current = null; sessionStorage.removeItem('milkroute-cart-order-key'); setCart((rows) => rows.filter((row) => row.product.product_id !== item.product.product_id)); }}><Trash2 size={16} /></button>
          </li>)}</ul>
        </div><Button onClick={openCheckout}><ShoppingCart size={16} />Review and checkout</Button>
      </section>}
      <p className="catalog-trust-note"><Check size={14} />Live prices and availability · Orders confirmed securely by your dairy</p>
    </>}
    {isAdmin && <DataTable columns={columns} rows={products} loading={resource.loading} error={resource.error} onRetry={resource.refresh} searchHint="Search product or category" emptyTitle="No products available" pageInfo={resource.data} onServerPageChange={setProductPage} onServerSearch={searchManagedProducts} />}
    {checkoutOpen && <Modal title="Review your order" onClose={() => { if (!pendingItems.checkout) setCheckoutOpen(false); }}><form className="form-grid" onSubmit={checkout}>
      <div className="checkout-lines">{cart.map(({ product, quantity: amount }) => <div key={product.product_id}><span>{product.name} × {amount} {product.unit}</span><strong>{money(Number(product.price_per_unit) * Number(amount))}</strong></div>)}</div>
      <p className="checkout-total">Estimated total <strong>{money(cart.reduce((sum, item) => sum + Number(item.product.price_per_unit) * Number(item.quantity || 0), 0))}</strong><small>Final price and availability are confirmed by the server.</small></p>
      <FormField label="Delivery address"><select className="field" value={selectedAddress} onChange={(event) => setSelectedAddress(event.target.value)}><option value="">Use my default account address</option>{savedAddresses.map((address) => <option key={address.address_id} value={address.address_id}>{address.label} · {address.address}, {address.area}</option>)}</select></FormField>
      <FormField label="Delivery date"><input className="field" type="date" min={offsetBusinessDate(1)} max={offsetBusinessDate(60)} value={deliveryDate} onChange={(event) => setDeliveryDate(event.target.value)} required /></FormField>
      <div className="form-actions"><Button type="button" variant="outline" disabled={pendingItems.checkout} onClick={() => setCheckoutOpen(false)}>Continue shopping</Button><Button type="submit" disabled={pendingItems.checkout || !cart.length}>{pendingItems.checkout ? 'Placing order…' : 'Place order'}</Button></div>
    </form></Modal>}
    {open && <Modal title={editing ? 'Edit product' : 'Add a product'} onClose={() => { setOpen(false); setEditing(null); }}><form className="form-grid" onSubmit={handleSubmit(addProduct)}>
      <FieldInput label="Product name" register={register('name', { required: 'Required', maxLength: 100 })} error={errors.name?.message} />
      <FieldInput label="Product description" register={register('description', { maxLength: { value: 500, message: 'Use 500 characters or fewer' } })} error={errors.description?.message} maxLength={500} placeholder="A short description customers will see" />
      <FieldInput label="Product image URL or `/products/` asset" register={register('image_url', { maxLength: { value: 500, message: 'Use 500 characters or fewer' }, validate: (value) => !value || value.startsWith('https://') || /^\/products\/[A-Za-z0-9][A-Za-z0-9_.-]{0,100}\.(webp|png|jpe?g)$/i.test(value) || 'Use a public HTTPS image URL or /products/ image asset' })} error={errors.image_url?.message} maxLength={500} placeholder="/products/cow-milk.webp" />
      {imagePreview?.startsWith('https://') && <div className="product-image-preview"><ProductImage product={{ name: watch('name') || 'Product image preview', image_url: imagePreview }} className="product-preview-image" /><span>Customer catalogue preview</span></div>}
      <FieldInput label="Category" register={register('category', { required: 'Required', maxLength: 50 })} error={errors.category?.message} />
      <FieldInput label="Unit (litre, kg, pack…)" register={register('unit', { required: 'Required', maxLength: 20 })} error={errors.unit?.message} />
      <FieldInput label="Price per unit (₹)" type="number" step="0.01" min="0.01" register={register('price_per_unit', { required: 'Required', min: { value: 0.01, message: 'Price must be positive' } })} error={errors.price_per_unit?.message} />
      {!editing && <FieldInput label="Opening stock" type="number" min="0" step="0.01" register={register('stock_qty', { valueAsNumber: true, min: 0 })} error={errors.stock_qty?.message} />}
      <FieldInput label="Low-stock threshold" type="number" min="0" step="0.01" register={register('reorder_level', { valueAsNumber: true, min: 0 })} error={errors.reorder_level?.message} />
      <div className="form-actions"><Button type="button" variant="outline" onClick={() => setOpen(false)}>Cancel</Button><SubmitButton busy={busy}>{editing ? 'Save product' : 'Create product'}</SubmitButton></div>
    </form></Modal>}{toast}
  </>;
}

function ProductImage({ product, className = '' }) {
  return <span className={`product-image-wrap ${className}`} aria-hidden="true">
    <Milk className="product-image-fallback" size={20} strokeWidth={1.7} />
    {product.image_url && <img src={product.image_url} alt="" loading="lazy" decoding="async" referrerPolicy="no-referrer" onLoad={(event) => { const fallback = event.currentTarget.parentElement.querySelector('.product-image-fallback'); if (fallback) fallback.hidden = true; }} onError={(event) => { event.currentTarget.hidden = true; const fallback = event.currentTarget.parentElement.querySelector('.product-image-fallback'); if (fallback) fallback.hidden = false; }} />}
  </span>;
}

async function toggleProduct(row, resource, show) {
  if (!window.confirm(`${row.is_active ? 'Deactivate' : 'Reactivate'} ${row.name}?`)) return;
  try { if (row.is_active) await api.delete(`/products/${row.product_id}`); else await api.patch(`/products/${row.product_id}`, { is_active: true }); show(`Product ${row.is_active ? 'deactivated' : 'reactivated'}.`); resource.refresh(); }
  catch (error) { show(error.message, 'error'); }
}

function InventoryPage() {
  const products = useEndpoint('/products/all');
  const movements = useEndpoint('/inventory/movements?page=1&per_page=100');
  const [busy, setBusy] = useState(false);
  const { show, toast } = useNotice();
  const { register, handleSubmit, reset, formState: { errors } } = useForm();
  const restockKey = useRef('');
  const adjustmentKeys = useRef({});
  const receive = async (values) => {
    setBusy(true);
    try {
      if (!restockKey.current) restockKey.current = newIdempotencyKey();
      await api.post(`/inventory/${values.product_id}/restock`, { quantity: Number(values.quantity) }, { headers: { 'Idempotency-Key': restockKey.current } });
      show('Stock received and ledger updated.'); restockKey.current = ''; reset(); products.refresh(); movements.refresh();
    } catch (error) { show(error.message, 'error'); } finally { setBusy(false); }
  };
  const adjust = async (row) => {
    const raw = window.prompt(`Enter a signed quantity adjustment for ${row.name} (for example 2 or -1):`);
    if (raw === null) return;
    const reason = window.prompt('Reason for this adjustment:');
    if (reason === null || !reason.trim()) { show('A reason is required.', 'error'); return; }
    const delta = Number(raw);
    if (!Number.isFinite(delta) || delta === 0) { show('Enter a non-zero number.', 'error'); return; }
    const fingerprint = JSON.stringify({ delta, reason });
    if (adjustmentKeys.current[row.product_id]?.fingerprint !== fingerprint) adjustmentKeys.current[row.product_id] = { fingerprint, key: newIdempotencyKey() };
    try { await api.post(`/inventory/${row.product_id}/adjust`, { quantity_delta: delta, reason }, { headers: { 'Idempotency-Key': adjustmentKeys.current[row.product_id].key } }); show('Inventory adjustment recorded.'); delete adjustmentKeys.current[row.product_id]; products.refresh(); movements.refresh(); }
    catch (error) { show(error.message, 'error'); }
  };
  const lowRows = (products.data || []).filter((p) => p.is_active && Number(p.stock_qty) <= Number(p.reorder_level));
  const columns = [
    { key: 'name', label: 'Product' }, { key: 'category', label: 'Category' }, { key: 'stock_qty', label: 'On hand', render: (row) => `${row.stock_qty} ${row.unit}` },
    { key: 'reorder_level', label: 'Reorder at' }, { key: 'status', label: 'Stock status', render: (row) => <StatusBadge value={Number(row.stock_qty) <= Number(row.reorder_level) ? 'LOW' : 'HEALTHY'} /> },
    { key: 'actions', label: '', searchable: false, render: (row) => <Button variant="quiet" onClick={() => adjust(row)}>Adjust</Button> },
  ];
  const moveColumns = [
    { key: 'movement_type', label: 'Movement' }, { key: 'product_id', label: 'Product ID' }, { key: 'quantity_delta', label: 'Change' },
    { key: 'stock_after', label: 'Stock after' }, { key: 'note', label: 'Note' }, { key: 'created_at', label: 'Recorded', render: (row) => formatDate(row.created_at) },
  ];
  return <>
    <PageTitle eyebrow="STOCK CONTROL" title="Inventory" description="Live stock levels, receipts and an auditable movement ledger." />
    <Surface className="compact-surface"><SectionHeader title="Receive stock" detail="Manual restock entries are recorded in the stock ledger." />
      <form className="inline-form" onSubmit={handleSubmit(receive)}>
        <SelectField label="Product" register={register('product_id', { required: 'Choose a product' })} error={errors.product_id?.message} options={(products.data || []).map((p) => ({ value: p.product_id, label: `${p.name} · ${p.stock_qty} ${p.unit}` }))} />
        <FieldInput label="Quantity received" type="number" min="0.01" step="0.01" register={register('quantity', { required: 'Enter an amount', min: { value: 0.01, message: 'Must be positive' } })} error={errors.quantity?.message} />
        <div className="form-action-bottom"><SubmitButton busy={busy}>Record restock</SubmitButton></div>
      </form>
    </Surface>
    <div className="section-title-row"><h2>Stock levels</h2><span className="text-pill">{lowRows.length} at or below reorder level</span></div>
    <DataTable columns={columns} rows={products.data || []} loading={products.loading} error={products.error} onRetry={products.refresh} searchHint="Search product or category" />
    <div className="section-title-row"><h2>Movement ledger</h2><Button variant="outline" onClick={movements.refresh}><RefreshCw size={16} />Refresh</Button></div>
    <DataTable columns={moveColumns} rows={movements.data?.items || []} loading={movements.loading} error={movements.error} onRetry={movements.refresh} searchHint="Search movements" />{toast}
  </>;
}

function OrdersPage({ role }) {
  const isAdmin = role === 'ADMIN';
  const [serverPage, setServerPage] = useState(1);
  const [serverQuery, setServerQuery] = useState('');
  const [serverStatus, setServerStatus] = useState('');
  const queryString = `page=${serverPage}&per_page=25${serverQuery ? `&q=${encodeURIComponent(serverQuery)}` : ''}${serverStatus ? `&status=${serverStatus}` : ''}`;
  const resource = useEndpoint(isAdmin ? `/orders/?${queryString}` : `/orders/mine?${queryString}`);
  const searchOrders = useCallback((query) => { setServerQuery(query); setServerPage(1); }, []);
  const filterOrders = useCallback((filters) => { setServerStatus(filters.status || ''); setServerPage(1); }, []);
  const rows = isAdmin ? resource.data?.items || [] : resource.data?.items || [];
  const { show, toast } = useNotice();
  const columns = [
    { key: 'order_id', label: 'Order' }, ...(isAdmin ? [{ key: 'customer_name', label: 'Customer' }] : []),
    { key: 'created_at', label: 'Placed', render: (row) => formatDate(row.created_at) },
    { key: 'delivery_date', label: 'Delivery', render: (row) => row.delivery_date ? formatDate(row.delivery_date) : 'Not scheduled' },
    { key: 'items', label: 'Items', render: (row) => row.items?.map((item) => `${item.product_name} × ${item.quantity}`).join(', ') || '—' },
    { key: 'total_amount', label: 'Total', render: (row) => money(row.total_amount) },
    { key: 'status', label: 'Status', render: (row) => <StatusBadge value={row.status} /> },
    { key: 'assignment_status', label: 'Delivery assignment', render: (row) => <StatusBadge value={row.assignment_status || 'ASSIGNED'} /> },
    ...(isAdmin ? [{ key: 'actions', label: 'Action', searchable: false, render: (row) => row.status === 'CONFIRMED' ? <div className="table-actions"><Button variant="danger-quiet" onClick={() => changeOrder(row, 'CANCELLED', resource, show)}>Cancel order</Button></div> : '—' }] : [{ key: 'actions', label: 'Action', searchable: false, render: (row) => row.status === 'CONFIRMED' && row.delivery_date > businessToday() ? <Button variant="danger-quiet" onClick={() => changeOrder(row, 'CANCELLED', resource, show)}>Cancel order</Button> : '—' }]),
  ];
  return <><PageTitle eyebrow={isAdmin ? 'SALES OPERATIONS' : 'YOUR PURCHASES'} title={isAdmin ? 'Orders' : 'Order history'} description={isAdmin ? 'Review orders and delivery assignments. Orders are fulfilled after every delivery is QR-confirmed.' : 'Every order, planned delivery date, and current status.'} action={<Button variant="outline" onClick={resource.refresh}><RefreshCw size={16} />Refresh</Button>} />
    <DataTable columns={columns} rows={rows} loading={resource.loading} error={resource.error} onRetry={resource.refresh} searchHint="Search order and status" emptyTitle="No orders yet" filters={[{ key: 'status', label: 'status', options: ['CONFIRMED', 'FULFILLED', 'CANCELLED'].map((value) => ({ value, label: value })) }]} pageInfo={resource.data} onServerPageChange={setServerPage} onServerSearch={searchOrders} onServerFilters={filterOrders} />{toast}</>;
}

async function changeOrder(row, status, resource, show) {
  const action = status === 'CANCELLED' ? 'Cancel this order and return its reserved stock?' : 'Mark this order as fulfilled?';
  if (!window.confirm(action)) return;
  try { await api.patch(`/orders/${row.order_id}/status`, { status }); show(`Order marked ${status.toLowerCase()}.`); resource.refresh(); }
  catch (error) { show(error.message, 'error'); }
}

function SubscriptionsPage({ role }) {
  const isAdmin = role === 'ADMIN';
  const [serverPage, setServerPage] = useState(1);
  const [serverQuery, setServerQuery] = useState('');
  const [serverStatus, setServerStatus] = useState('');
  const queryString = `page=${serverPage}&per_page=25${serverQuery ? `&q=${encodeURIComponent(serverQuery)}` : ''}${serverStatus ? `&status=${serverStatus}` : ''}`;
  const resource = useEndpoint(isAdmin ? `/subscriptions/all?${queryString}` : `/subscriptions/mine?${queryString}`);
  const searchSubscriptions = useCallback((query) => { setServerQuery(query); setServerPage(1); }, []);
  const filterSubscriptions = useCallback((filters) => { setServerStatus(filters.status || ''); setServerPage(1); }, []);
  const { show, toast } = useNotice();
  const columns = [
    { key: 'sub_id', label: 'Plan' }, ...(isAdmin ? [{ key: 'customer_name', label: 'Customer' }] : []),
    { key: 'product', label: 'Product' }, { key: 'quantity', label: 'Qty / delivery' },
    { key: 'unit_price', label: 'Rate / unit', render: (row) => money(row.unit_price) },
    { key: 'delivery_amount', label: 'Per delivery', searchable: false, render: (row) => money(Number(row.quantity) * Number(row.unit_price)) },
    { key: 'plan_type', label: 'Frequency' }, { key: 'start_date', label: 'Starts', render: (row) => formatDate(row.start_date) },
    { key: 'end_date', label: 'Ends', render: (row) => formatDate(row.end_date) },
    { key: 'status', label: 'Status', render: (row) => <StatusBadge value={row.status} /> },
    { key: 'actions', label: 'Manage', searchable: false, render: (row) => isAdmin ? <AdminSubscriptionActions row={row} refresh={resource.refresh} show={show} /> : <SubscriptionActions row={row} refresh={resource.refresh} show={show} /> },
  ];
  return <><PageTitle eyebrow="RECURRING DELIVERY" title={isAdmin ? 'Subscriptions' : 'My subscriptions'} description={isAdmin ? 'Review active, paused and ended delivery plans.' : 'Review your schedule, per-delivery cost, and plan controls.'} action={<Button variant="outline" onClick={resource.refresh}><RefreshCw size={16} />Refresh</Button>} />
    {isAdmin ? <DataTable columns={columns} rows={resource.data?.items || []} loading={resource.loading} error={resource.error} onRetry={resource.refresh} searchHint="Search by product or status" emptyTitle="No subscriptions yet" filters={[{ key: 'status', label: 'status', options: ['ACTIVE', 'PAUSED', 'CANCELLED'].map((value) => ({ value, label: value })) }]} pageInfo={resource.data} onServerPageChange={setServerPage} onServerSearch={searchSubscriptions} onServerFilters={filterSubscriptions} /> : <>
      <div className="customer-filter-chips" role="group" aria-label="Filter subscriptions">{[['', 'All'], ['ACTIVE', 'Active'], ['PAUSED', 'Paused'], ['CANCELLED', 'Ended']].map(([value, label]) => <button type="button" key={value || 'all'} aria-pressed={serverStatus === value} onClick={() => filterSubscriptions({ status: value })}>{label}</button>)}</div>
      {resource.loading ? <Spinner /> : resource.error ? <ErrorState message={resource.error} onRetry={resource.refresh} /> : resource.data?.items?.length ? <div className="customer-subscription-grid">{resource.data.items.map((row) => <article className="customer-subscription-card" key={row.sub_id}>
        <div className="customer-subscription-header"><span className="customer-recent-icon"><Milk size={20} /></span><div><small>PLAN #{row.sub_id}</small><h2>{row.product}</h2></div><StatusBadge value={row.status} /></div>
        <div className="customer-subscription-details"><div><span>Quantity</span><strong>{row.quantity} per delivery</strong></div><div><span>Frequency</span><strong>{row.plan_type?.toLowerCase()}</strong></div><div><span>Rate</span><strong>{money(row.unit_price)} / unit</strong></div><div><span>Per delivery</span><strong>{money(Number(row.quantity) * Number(row.unit_price))}</strong></div><div><span>Starts</span><strong>{formatDate(row.start_date)}</strong></div><div><span>Ends</span><strong>{formatDate(row.end_date)}</strong></div></div>
        <div className="customer-subscription-actions"><SubscriptionActions row={row} refresh={resource.refresh} show={show} /></div>
      </article>)}</div> : <EmptyState title={serverStatus ? `No ${serverStatus.toLowerCase()} subscriptions` : 'No subscriptions yet'}>Choose a product and delivery frequency to set up a recurring plan.</EmptyState>}
      {resource.data?.pages > 1 && <div className="customer-page-controls"><Button variant="outline" disabled={serverPage <= 1} onClick={() => setServerPage((page) => page - 1)}>Previous</Button><span>Page {serverPage} of {resource.data.pages}</span><Button variant="outline" disabled={serverPage >= resource.data.pages} onClick={() => setServerPage((page) => page + 1)}>Next</Button></div>}
    </>}{toast}</>;
}

function SubscriptionActions({ row, refresh, show }) {
  const action = row.status === 'ACTIVE' ? 'pause' : row.status === 'PAUSED' ? 'resume' : null;
  const doAction = async () => {
    try { await api.patch(`/subscriptions/${row.sub_id}/${action}`, {}); show(`Subscription ${action}d.`); refresh(); }
    catch (error) { show(error.message, 'error'); }
  };
  const skip = async () => {
    const day = window.prompt('Enter the delivery date to skip (YYYY-MM-DD):');
    if (!day) return;
    try { await api.post(`/subscriptions/${row.sub_id}/skip`, { date: day }); show(`Delivery on ${day} skipped.`); refresh(); }
    catch (error) { show(error.message, 'error'); }
  };
  const quantity = async () => {
    const value = window.prompt(`New quantity for ${row.product} (${row.quantity} now):`, row.quantity);
    if (value === null) return;
    const parsed = Number(value);
    if (!Number.isFinite(parsed) || parsed <= 0) { show('Enter a positive quantity.', 'error'); return; }
    try { await api.patch(`/subscriptions/${row.sub_id}`, { quantity: parsed }); show('Subscription quantity updated.'); refresh(); }
    catch (error) { show(error.message, 'error'); }
  };
  return <div className="table-actions">{action && <Button variant="quiet" onClick={doAction}>{action === 'pause' ? 'Pause' : 'Resume'}</Button>}{row.status === 'ACTIVE' && <Button variant="quiet" onClick={skip}>Skip a date</Button>}{row.status !== 'CANCELLED' && <Button variant="quiet" onClick={quantity}>Change quantity</Button>}{row.status !== 'CANCELLED' && <Button variant="danger-quiet" onClick={async () => { if (!window.confirm('Cancel this recurring subscription?')) return; try { await api.patch(`/subscriptions/${row.sub_id}/cancel`, {}); show('Subscription cancelled.'); refresh(); } catch (error) { show(error.message, 'error'); } }}>Cancel</Button>}</div>;
}

function AdminSubscriptionActions({ row, refresh, show }) {
  const updateRate = async () => {
    const raw = window.prompt(`New price per ${row.product} unit:`, row.unit_price);
    if (raw === null) return;
    const unit_price = Number(raw);
    if (!Number.isFinite(unit_price) || unit_price <= 0) { show('Enter a valid positive price.', 'error'); return; }
    try { await api.patch(`/subscriptions/${row.sub_id}`, { unit_price }); show('Subscription price updated.'); refresh(); }
    catch (error) { show(error.message, 'error'); }
  };
  const end = async () => {
    if (!window.confirm(`Cancel subscription #${row.sub_id}?`)) return;
    try { await api.patch(`/subscriptions/${row.sub_id}/cancel`, {}); show('Subscription cancelled.'); refresh(); }
    catch (error) { show(error.message, 'error'); }
  };
  return <div className="table-actions">{row.status !== 'CANCELLED' && <><Button variant="quiet" onClick={updateRate}>Price</Button><Button variant="danger-quiet" onClick={end}>Cancel</Button></>}</div>;
}

function DeliveriesPage({ role }) {
  if (role === 'DELIVERY') return <DeliveryToday />;
  if (role === 'CUSTOMER') return <CustomerDeliveries />;
  return <AdminDeliveries />;
}

function CustomerDeliveries() {
  const resource = useEndpoint('/deliveries/mine');
  const [calendarMonth, setCalendarMonth] = useState(() => { const now = new Date(); return new Date(now.getFullYear(), now.getMonth(), 1); });
  const [selectedDate, setSelectedDate] = useState(businessToday());
  const [view, setView] = useState('calendar');
  const { show, toast } = useNotice();
  const rows = resource.data || [];
  const columns = [
    { key: 'date', label: 'Date', render: (row) => formatDate(row.date) },
    { key: 'source', label: 'Type', render: (row) => row.order_id ? `Order #${row.order_id}` : 'Subscription' },
    { key: 'product', label: 'Product' },
    { key: 'quantity', label: 'Quantity' }, { key: 'status', label: 'Status', render: (row) => <StatusBadge value={row.status} /> },
    { key: 'qr', label: 'Delivery QR', searchable: false, render: (row) => row.status === 'PENDING' ? <Button variant="quiet" onClick={() => api.download(`/deliveries/${row.delivery_id}/qr.png`, `delivery-${row.delivery_id}.png`).catch((error) => show(error.message, 'error'))}>Download QR</Button> : '—' },
  ];
  const monthPrefix = `${calendarMonth.getFullYear()}-${String(calendarMonth.getMonth() + 1).padStart(2, '0')}`;
  const monthRows = rows.filter((row) => row.date?.startsWith(monthPrefix));
  const monthDays = Array.from({ length: new Date(calendarMonth.getFullYear(), calendarMonth.getMonth() + 1, 0).getDate() }, (_, index) => index + 1);
  const firstWeekday = new Date(calendarMonth.getFullYear(), calendarMonth.getMonth(), 1).getDay();
  const selectedRows = rows.filter((row) => row.date === selectedDate);
  const scheduledDays = new Set(monthRows.map((row) => row.date));
  const dayStatus = (day) => monthRows.find((row) => row.date === `${monthPrefix}-${String(day).padStart(2, '0')}`)?.status || '';
  const changeMonth = (delta) => setCalendarMonth((current) => new Date(current.getFullYear(), current.getMonth() + delta, 1));
  const monthName = new Intl.DateTimeFormat('en-IN', { month: 'long', year: 'numeric' }).format(calendarMonth);
  return <><PageTitle eyebrow="DOORSTEP SCHEDULE" title="Delivery schedule" description="Check scheduled orders and recurring deliveries by date." action={<Button variant="outline" onClick={resource.refresh}><RefreshCw size={16} />Refresh</Button>} />
    {resource.loading ? <Spinner /> : resource.error ? <ErrorState message={resource.error} onRetry={resource.refresh} /> : <>
      <div className="delivery-view-toggle" role="group" aria-label="Delivery schedule view"><button type="button" aria-pressed={view === 'calendar'} onClick={() => setView('calendar')}><CalendarDays size={15} />Calendar</button><button type="button" aria-pressed={view === 'list'} onClick={() => setView('list')}><ClipboardList size={15} />List</button></div>
      {view === 'calendar' ? <section className="customer-calendar-layout" aria-label="Monthly delivery calendar">
        <div className="customer-calendar surface"><div className="customer-calendar-header"><button type="button" className="icon-button" aria-label="Previous month" onClick={() => changeMonth(-1)}>‹</button><h2>{monthName}</h2><button type="button" className="icon-button" aria-label="Next month" onClick={() => changeMonth(1)}>›</button></div>
          <div className="customer-calendar-weekdays" aria-hidden="true">{['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].map((day) => <span key={day}>{day}</span>)}</div>
          <div className="customer-calendar-days">{Array.from({ length: firstWeekday }, (_, index) => <span className="calendar-blank" key={`blank-${index}`} />)}{monthDays.map((day) => { const date = `${monthPrefix}-${String(day).padStart(2, '0')}`; const status = dayStatus(day); return <button key={date} type="button" className={`customer-calendar-day ${selectedDate === date ? 'calendar-day-selected' : ''} ${status ? `calendar-day-${status.toLowerCase()}` : ''}`} aria-pressed={selectedDate === date} onClick={() => setSelectedDate(date)}>{day}{scheduledDays.has(date) && <i aria-hidden="true" />}</button>; })}</div>
          <div className="customer-calendar-legend"><span><i className="legend-delivered" />Delivered</span><span><i className="legend-upcoming" />Upcoming</span><span><i className="legend-skipped" />Skipped</span></div>
        </div>
        <div className="customer-selected-deliveries surface"><span className="eyebrow">SELECTED DAY</span><h2>{formatDate(selectedDate)}</h2>{selectedRows.length ? selectedRows.map((row) => <article key={row.delivery_id} className="customer-selected-delivery"><div className="customer-recent-icon"><Milk size={18} /></div><div><strong>{row.product}</strong><small>{row.quantity} · {row.source === 'ORDER' ? `Order #${row.order_id}` : 'Subscription'}</small></div><StatusBadge value={row.status} /><Link to={row.source === 'SUBSCRIPTION' ? '/customer/subscriptions' : '/customer/orders'} className="customer-view-link" aria-label="Manage related delivery"><ChevronRight size={17} /></Link></article>) : <EmptyState title="No delivery on this date">Scheduled deliveries will appear on their dates.</EmptyState>}
          <p className="customer-calendar-note">Delivery slots and live route tracking are not available in this account yet.</p>
        </div>
      </section> : <DataTable columns={columns} rows={rows} loading={false} error={resource.error} onRetry={resource.refresh} emptyTitle="No delivery schedule yet" filters={[{ key: 'status', label: 'status', options: ['PENDING', 'DELIVERED', 'FAILED', 'SKIPPED', 'EXPIRED'].map((value) => ({ value, label: value }))}]} />}
    </>}{toast}</>;
}

function AdminDeliveries() {
  const [day, setDay] = useState(businessToday);
  const [generating, setGenerating] = useState(false);
  const resource = useEndpoint(`/deliveries/schedule?date=${day}`);
  const executives = useEndpoint('/auth/staff');
  const { show, toast } = useNotice();
  const columns = [
    { key: 'customer', label: 'Customer', render: (row) => <div className="table-person"><span className="mini-avatar"><UserGlyph /></span><span><strong>{row.customer}</strong><small>{row.phone} · {row.area}</small></span></div> },
    { key: 'address', label: 'Delivery address' },
    { key: 'source', label: 'Source', render: (row) => row.order_id ? `Order #${row.order_id}` : 'Subscription' },
    { key: 'product', label: 'Product' }, { key: 'quantity', label: 'Qty' },
    { key: 'status', label: 'Status', render: (row) => <StatusBadge value={row.status} /> },
    { key: 'exec_id', label: 'Assigned to', render: (row) => <select className="table-select" aria-label={`Assign ${row.customer}`} value={row.exec_id || ''} onChange={(event) => assignDelivery(row, event.target.value, resource, show)}><option value="">Unassigned</option>{(executives.data || []).filter((exec) => exec.is_active).map((exec) => <option key={exec.exec_id} value={exec.exec_id}>{exec.name} · {exec.area}</option>)}</select> },
    { key: 'recovery', label: 'Recovery', searchable: false, render: (row) => ['FAILED', 'EXPIRED'].includes(row.status) ? <Button variant="quiet" onClick={() => retryDelivery(row, resource, show)}>Retry tomorrow</Button> : '—' },
  ];
  const generate = async () => {
    setGenerating(true);
    try {
      const result = await api.post('/deliveries/generate', { date: day });
      show(`Schedule ready: ${result.created} deliveries created.`);
      resource.refresh();
    } catch (error) { show(error.message, 'error'); }
    finally { setGenerating(false); }
  };
  return <><PageTitle eyebrow="ROUTE OPERATIONS" title="Delivery management" description="Review the daily route and assign work to executives by area." action={<Button variant="outline" onClick={() => { resource.refresh(); executives.refresh(); }}><RefreshCw size={16} />Refresh</Button>} />
    <div className="filter-strip"><label className="date-filter">Delivery date<input className="field" type="date" value={day} onChange={(event) => setDay(event.target.value)} /></label><span className="text-pill">{resource.data?.length || 0} scheduled</span><Button disabled={generating} onClick={generate}>{generating ? 'Generating…' : 'Generate subscriptions'}</Button><Button variant="outline" onClick={() => api.download(`/reports/delivery-schedule?date=${day}`, `delivery-schedule-${day}.pdf`).catch((error) => show(error.message, 'error'))}><ArrowDownToLine size={16} />Download PDF</Button></div>
    <DataTable columns={columns} rows={resource.data || []} loading={resource.loading} error={resource.error} onRetry={resource.refresh} searchHint="Search customer, product or area" emptyTitle="No deliveries for this date" />{toast}</>;
}

function UserGlyph() { return <Users size={16} />; }

async function assignDelivery(row, execId, resource, show) {
  if (!execId) { show('Select an active delivery executive.', 'error'); resource.refresh(); return; }
  try { await api.patch(`/deliveries/${row.delivery_id}/assignment`, { exec_id: Number(execId) }); show(`Delivery assigned to ${execId}.`); resource.refresh(); }
  catch (error) { show(error.message, 'error'); resource.refresh(); }
}

async function retryDelivery(row, resource, show) {
  try {
    const result = await api.post(`/deliveries/${row.delivery_id}/retry`, {});
    show(`Delivery re-assigned for ${formatDate(result.scheduled_date)}.`);
    resource.refresh();
  } catch (error) { show(error.message, 'error'); }
}

function DeliveryToday() {
  const resource = useEndpoint('/deliveries/today');
  const { show, toast } = useNotice();
  const [failingId, setFailingId] = useState(null);
  const [reason, setReason] = useState('');
  const pending = resource.data?.filter((item) => item.status === 'PENDING').length || 0;
  const done = resource.data?.filter((item) => item.status === 'DELIVERED').length || 0;
  const fail = async (delivery) => {
    if (!reason.trim()) { show('Enter a reason for the failed delivery.', 'error'); return; }
    try { await api.post(`/deliveries/${delivery.delivery_id}/fail`, { reason }); show('Delivery exception recorded.'); setFailingId(null); setReason(''); resource.refresh(); }
    catch (error) { show(error.message, 'error'); }
  };
  return <><PageTitle eyebrow="TODAY'S ROUTE" title="Daily overview" description="Your assigned deliveries and customer instructions." action={<Button variant="outline" onClick={resource.refresh}><RefreshCw size={16} />Refresh route</Button>} />
    {resource.loading ? <Spinner /> : resource.error ? <ErrorState message={resource.error} onRetry={resource.refresh} /> : <>
      <div className="stats-grid"><StatCard label="Assigned stops" value={resource.data?.length || 0} detail="Today's route" icon={Truck} /><StatCard label="Delivered" value={done} detail="Confirmed today" icon={Check} tone="blue" /><StatCard label="Still pending" value={pending} detail="Awaiting completion" icon={Clock3} tone="gold" /></div>
      {resource.data?.length ? <div className="delivery-list">{resource.data.map((delivery, index) => <Surface key={delivery.delivery_id} className="delivery-card">
        <div className="route-index">{String(index + 1).padStart(2, '0')}</div><div className="delivery-main"><div className="delivery-card-title"><div><span className="eyebrow">{delivery.area}</span><h2>{delivery.customer}</h2></div><StatusBadge value={delivery.status} /></div>
          <div className="delivery-details"><div><span>ADDRESS</span><strong>{delivery.address}</strong></div><div><span>PRODUCT</span><strong>{delivery.product} · {delivery.quantity}</strong></div><div><span>CONTACT</span><strong>{delivery.phone}</strong></div>{delivery.order_id && <div><span>ORDER</span><strong>#{delivery.order_id}</strong></div>}</div>
          {delivery.status === 'PENDING' && <div className="delivery-controls">{failingId === delivery.delivery_id ? <div className="exception-form"><input className="field" value={reason} onChange={(event) => setReason(event.target.value)} placeholder="Reason for exception" aria-label="Reason for failed delivery" /><Button variant="danger" onClick={() => fail(delivery)}>Submit exception</Button><Button variant="outline" onClick={() => { setFailingId(null); setReason(''); }}>Cancel</Button></div> : <Button variant="danger-quiet" onClick={() => setFailingId(delivery.delivery_id)}>Report failed delivery</Button>}</div>}
        </div>
      </Surface>)}</div> : <EmptyState title="No stops assigned today">Your route is clear. Refresh later for new assignments.</EmptyState>}
    </>}{toast}</>;
}

function DeliveryHistory() {
  const resource = useEndpoint('/deliveries/history');
  const columns = [
    { key: 'scheduled_date', label: 'Date', render: (row) => formatDate(row.scheduled_date) },
    { key: 'source', label: 'Source', render: (row) => row.order_id ? `Order #${row.order_id}` : 'Subscription' },
    { key: 'customer', label: 'Customer' }, { key: 'address', label: 'Address' },
    { key: 'product', label: 'Product' }, { key: 'quantity', label: 'Qty' },
    { key: 'status', label: 'Result', render: (row) => <StatusBadge value={row.status} /> },
    { key: 'exception_reason', label: 'Exception' },
  ];
  return <><PageTitle eyebrow="ROUTE HISTORY" title="Delivery history" description="Completed and exception stops assigned to your account." action={<Button variant="outline" onClick={resource.refresh}><RefreshCw size={16} />Refresh</Button>} /><DataTable columns={columns} rows={resource.data || []} loading={resource.loading} error={resource.error} onRetry={resource.refresh} /></>;
}

function BillingPage({ role }) {
  const isAdmin = role === 'ADMIN';
  const resource = useEndpoint(isAdmin ? '/bills/?page=1&per_page=100' : '/bills/mine');
  const [busy, setBusy] = useState(false);
  const [month, setMonth] = useState(String(new Date().getMonth() + 1));
  const [year, setYear] = useState(String(new Date().getFullYear()));
  const { show, toast } = useNotice();
  const rows = isAdmin ? resource.data?.items || [] : resource.data || [];
  const generate = async () => {
    setBusy(true);
    try { const result = await api.post('/bills/generate', { month: Number(month), year: Number(year) }); show(`${result.count} invoice${result.count === 1 ? '' : 's'} generated.`); resource.refresh(); }
    catch (error) { show(error.message, 'error'); } finally { setBusy(false); }
  };
  const columns = [
    { key: 'bill_id', label: 'Invoice' }, ...(isAdmin ? [{ key: 'user_id', label: 'Customer ID' }] : []),
    { key: 'month', label: 'Billing period', render: (row) => `${String(row.month).padStart(2, '0')} / ${row.year}` },
    { key: 'total_amount', label: 'Total', render: (row) => money(row.total_amount) },
    { key: 'amount_paid', label: 'Paid', render: (row) => money(row.amount_paid) },
    { key: 'outstanding_balance', label: 'Outstanding', render: (row) => money(row.outstanding_balance) },
    { key: 'payment_status', label: 'Status', render: (row) => <StatusBadge value={row.payment_status} /> },
    { key: 'pdf', label: 'Invoice PDF', searchable: false, render: (row) => <Button variant="quiet" onClick={() => api.download(`/bills/${row.bill_id}/pdf`, `invoice-${row.bill_id}.pdf`).catch((error) => show(error.message, 'error'))}><ArrowDownToLine size={15} />PDF</Button> },
  ];
  return <><PageTitle eyebrow="MONTH-END BILLING" title={isAdmin ? 'Billing' : 'Invoices'} description={isAdmin ? 'Generate monthly invoices from fulfilled orders and delivered subscriptions.' : 'Review your itemized invoices and download PDF copies.'} action={isAdmin ? <Button onClick={generate} disabled={busy}><FileText size={16} />{busy ? 'Generating…' : 'Generate monthly invoices'}</Button> : <Button variant="outline" onClick={resource.refresh}><RefreshCw size={16} />Refresh</Button>} />
    {isAdmin && <div className="filter-strip"><label className="date-filter">Billing month<select className="field" value={month} onChange={(event) => setMonth(event.target.value)}>{Array.from({ length: 12 }, (_, i) => i + 1).map((item) => <option key={item} value={item}>{new Intl.DateTimeFormat('en', { month: 'long' }).format(new Date(2026, item - 1, 1))}</option>)}</select></label><label className="date-filter">Year<input className="field" type="number" min="2000" max="9999" value={year} onChange={(event) => setYear(event.target.value)} /></label><span className="muted">Only customers with billable activity receive an invoice.</span></div>}
    <DataTable columns={columns} rows={rows} loading={resource.loading} error={resource.error} onRetry={resource.refresh} emptyTitle="No invoices yet" filters={[{ key: 'payment_status', label: 'payment status', options: ['UNPAID', 'PARTIAL', 'PAID'].map((value) => ({ value, label: value })) }]} />{toast}</>;
}

function PaymentsPage({ role }) {
  const isAdmin = role === 'ADMIN';
  const resource = useEndpoint(isAdmin ? '/bills/?page=1&per_page=100' : '/bills/payments/mine');
  const [selectedBill, setSelectedBill] = useState(null);
  const [busy, setBusy] = useState(false);
  const [key, setKey] = useState('');
  const { show, toast } = useNotice();
  const { register, handleSubmit, reset, formState: { errors } } = useForm({ defaultValues: { method: 'CASH' } });
  const rows = isAdmin ? resource.data?.items || [] : resource.data || [];
  const record = async (data) => {
    setBusy(true);
    try { await api.post(`/bills/${selectedBill.bill_id}/payment`, { ...data, amount: Number(data.amount) }, { headers: { 'Idempotency-Key': key } }); show('Payment transaction recorded.'); setSelectedBill(null); reset(); setKey(''); resource.refresh(); }
    catch (error) { show(error.message, 'error'); } finally { setBusy(false); }
  };
  const columns = isAdmin ? [
    { key: 'bill_id', label: 'Invoice' }, { key: 'user_id', label: 'Customer ID' },
    { key: 'month', label: 'Period', render: (row) => `${String(row.month).padStart(2, '0')} / ${row.year}` },
    { key: 'total_amount', label: 'Total', render: (row) => money(row.total_amount) },
    { key: 'outstanding_balance', label: 'Outstanding', render: (row) => money(row.outstanding_balance) },
    { key: 'payment_status', label: 'Status', render: (row) => <StatusBadge value={row.payment_status} /> },
    { key: 'action', label: '', searchable: false, render: (row) => Number(row.outstanding_balance) > 0 ? <Button variant="quiet" onClick={() => { setSelectedBill(row); setKey(newIdempotencyKey()); }}>Record payment</Button> : 'Paid' },
  ] : [
    { key: 'payment_id', label: 'Transaction' }, { key: 'bill_id', label: 'Invoice' },
    { key: 'amount', label: 'Amount', render: (row) => money(row.amount) },
    { key: 'method', label: 'Method' }, { key: 'reference', label: 'Reference' },
    { key: 'created_at', label: 'Paid on', render: (row) => formatDate(row.created_at) },
  ];
  return <><PageTitle eyebrow="PAYMENT ACTIVITY" title="Payments" description={isAdmin ? 'Record customer payments and review outstanding invoice balances.' : 'Your recorded payment transactions.'} action={<Button variant="outline" onClick={resource.refresh}><RefreshCw size={16} />Refresh</Button>} />
    <DataTable columns={columns} rows={rows} loading={resource.loading} error={resource.error} onRetry={resource.refresh} emptyTitle="No payments to show" filters={isAdmin ? [{ key: 'payment_status', label: 'payment status', options: ['UNPAID', 'PARTIAL', 'PAID'].map((value) => ({ value, label: value })) }] : []} />
    {selectedBill && <Modal title={`Record payment · Invoice ${selectedBill.bill_id}`} onClose={() => setSelectedBill(null)}><p className="muted">Record a payment already received by dairy staff. This form does not collect funds. Outstanding balance: <strong>{money(selectedBill.outstanding_balance)}</strong></p><form className="form-grid" onSubmit={handleSubmit(record)}>
      <FieldInput label="Amount received (₹)" type="number" min="0.01" step="0.01" register={register('amount', { required: 'Enter an amount', min: { value: 0.01, message: 'Amount must be positive' }, max: { value: Number(selectedBill.outstanding_balance), message: 'Cannot exceed outstanding balance' } })} error={errors.amount?.message} />
      <SelectField label="Payment method" register={register('method', { required: true })} options={['CASH', 'UPI', 'BANK_TRANSFER', 'CARD', 'OTHER'].map((item) => ({ value: item, label: item.replaceAll('_', ' ') }))} />
      <FieldInput label="Reference (optional)" register={register('reference', { maxLength: 120 })} error={errors.reference?.message} />
      <div className="form-actions"><Button type="button" variant="outline" onClick={() => setSelectedBill(null)}>Cancel</Button><SubmitButton busy={busy}>Save payment</SubmitButton></div>
    </form></Modal>}{toast}</>;
}

function ComplaintsPage({ role }) {
  const isAdmin = role === 'ADMIN';
  const resource = useEndpoint(isAdmin ? '/complaints/?page=1&per_page=100' : '/complaints/mine');
  const staff = useEndpoint(isAdmin ? '/auth/staff' : '/health');
  const [busy, setBusy] = useState(false);
  const { show, toast } = useNotice();
  const { register, handleSubmit, reset, formState: { errors } } = useForm();
  const submit = async (data) => {
    setBusy(true);
    try { await api.post('/complaints/', data); show('Your complaint was submitted.'); reset(); resource.refresh(); }
    catch (error) { show(error.message, 'error'); } finally { setBusy(false); }
  };
  const rows = isAdmin ? resource.data?.items || [] : resource.data || [];
  const columns = [
    { key: 'complaint_id', label: 'Case' }, ...(isAdmin ? [{ key: 'user_id', label: 'Customer' }] : []),
    { key: 'subject', label: 'Subject' }, { key: 'description', label: 'Details' },
    { key: 'status', label: 'Status', render: (row) => <StatusBadge value={row.status} /> },
    ...(isAdmin ? [
      { key: 'assigned_to_user_id', label: 'Assigned to', searchable: false, render: (row) => <select className="table-select" aria-label={`Assign complaint ${row.complaint_id}`} value={row.assigned_to_user_id || ''} onChange={(event) => changeAssignee(row, event.target.value, resource, show)}><option value="">Unassigned</option>{(staff.data || []).filter((person) => person.is_active).map((person) => <option key={person.user_id} value={person.user_id}>{person.name}</option>)}</select> },
      { key: 'actions', label: 'Update', searchable: false, render: (row) => <ComplaintStatus row={row} refresh={resource.refresh} show={show} /> },
    ] : [{ key: 'rating', label: 'Rating', render: (row) => row.rating ? `${row.rating} / 5` : row.status === 'RESOLVED' ? <RatingAction row={row} refresh={resource.refresh} show={show} /> : '—' }]),
  ];
  return <><PageTitle eyebrow="CUSTOMER CARE" title="Complaints" description={isAdmin ? 'Assign incoming complaints and record resolution notes.' : 'Tell us how we can help with an order or delivery.'} />
    {!isAdmin && <Surface className="compact-surface"><SectionHeader title="Submit a complaint" detail="Please include clear details so the dairy team can help." /><form className="form-grid" onSubmit={handleSubmit(submit)}>
      <FieldInput label="Subject" register={register('subject', { required: 'Enter a short subject', maxLength: 150 })} error={errors.subject?.message} />
      <FormField label="Description" error={errors.description?.message}><textarea className="field textarea" rows="4" {...register('description', { required: 'Describe the issue', maxLength: 10000 })} /></FormField>
      <div className="form-actions"><SubmitButton busy={busy}>Submit complaint</SubmitButton></div>
    </form></Surface>}
    <DataTable columns={columns} rows={rows} loading={resource.loading || staff.loading} error={resource.error || staff.error} onRetry={() => { resource.refresh(); staff.refresh(); }} searchHint="Search subject, case or status" emptyTitle="No complaints" filters={[{ key: 'status', label: 'status', options: ['OPEN', 'IN_PROGRESS', 'RESOLVED'].map((value) => ({ value, label: value.replace('_', ' ') })) }]} />{toast}</>;
}

function ComplaintStatus({ row, refresh, show }) {
  const update = async () => {
    const status = row.status === 'OPEN' ? 'IN_PROGRESS' : row.status === 'IN_PROGRESS' ? 'RESOLVED' : null;
    if (!status) return;
    let resolution_notes;
    if (status === 'RESOLVED') { resolution_notes = window.prompt('Resolution notes for this case:'); if (!resolution_notes?.trim()) return; }
    try { await api.patch(`/complaints/${row.complaint_id}/status`, { status, resolution_notes }); show(`Case moved to ${status.toLowerCase().replace('_', ' ')}.`); refresh(); }
    catch (error) { show(error.message, 'error'); }
  };
  return row.status === 'RESOLVED' ? 'Resolved' : <Button variant="quiet" onClick={update}>{row.status === 'OPEN' ? 'Start review' : 'Resolve'}</Button>;
}

function RatingAction({ row, refresh, show }) {
  const rate = async () => {
    const value = window.prompt('Rate the resolution from 1 to 5:');
    if (!value) return;
    try { await api.post(`/complaints/${row.complaint_id}/rating`, { rating: Number(value) }); show('Thank you for sharing your rating.'); refresh(); }
    catch (error) { show(error.message, 'error'); }
  };
  return <Button variant="quiet" onClick={rate}>Rate resolution</Button>;
}

async function changeAssignee(row, assigned_to_user_id, resource, show) {
  try { await api.patch(`/complaints/${row.complaint_id}/assignment`, { assigned_to_user_id: assigned_to_user_id ? Number(assigned_to_user_id) : null }); show('Complaint assignment updated.'); resource.refresh(); }
  catch (error) { show(error.message, 'error'); }
}

function SuppliersPage() {
  const resource = useEndpoint('/suppliers/');
  const products = useEndpoint('/products/all');
  const [supplier, setSupplier] = useState(null);
  const [viewing, setViewing] = useState(null);
  const { show, toast } = useNotice();
  const [busy, setBusy] = useState(false);
  const purchaseKey = useRef({ fingerprint: '', key: '' });
  const createForm = useForm();
  const purchaseForm = useForm();
  const create = async (values) => {
    setBusy(true);
    try { await api.post('/suppliers/', values); show('Supplier added.'); createForm.reset(); resource.refresh(); }
    catch (error) { show(error.message, 'error'); } finally { setBusy(false); }
  };
  const purchase = async (values) => {
    setBusy(true);
    try {
      const item = { product_id: Number(values.product_id), quantity: Number(values.quantity), unit_cost: Number(values.unit_cost) };
      const fingerprint = JSON.stringify({ supplier_id: supplier.supplier_id, item });
      if (purchaseKey.current.fingerprint !== fingerprint) purchaseKey.current = { fingerprint, key: newIdempotencyKey() };
      await api.post(`/suppliers/${supplier.supplier_id}/purchases`, { items: [item] }, { headers: { 'Idempotency-Key': purchaseKey.current.key } });
      show('Purchase received and stock ledger updated.'); purchaseKey.current = { fingerprint: '', key: '' }; setSupplier(null); purchaseForm.reset(); resource.refresh();
    } catch (error) { show(error.message, 'error'); } finally { setBusy(false); }
  };
  const columns = [
    { key: 'name', label: 'Supplier' }, { key: 'phone', label: 'Phone' }, { key: 'address', label: 'Address' },
    { key: 'actions', label: '', searchable: false, render: (row) => <div className="table-actions"><Button variant="quiet" onClick={() => editSupplier(row, resource, show)}>Edit</Button><Button variant="quiet" onClick={() => deactivateSupplier(row, resource, show)}>Deactivate</Button><Button variant="quiet" onClick={() => { setSupplier(row); purchaseForm.reset(); }}>Receive purchase</Button><Button variant="quiet" onClick={async () => { try { setViewing({ supplier: row, purchases: await api.get(`/suppliers/${row.supplier_id}/purchases`) }); } catch (error) { show(error.message, 'error'); } }}>History</Button></div> },
  ];
  return <><PageTitle eyebrow="PROCUREMENT" title="Suppliers" description="Maintain suppliers and receive purchases directly into inventory." />
    <Surface className="compact-surface"><SectionHeader title="Add supplier" detail="Supplier contact details are used for purchase records." /><form className="inline-form" onSubmit={createForm.handleSubmit(create)}>
      <FieldInput label="Supplier name" register={createForm.register('name', { required: 'Required', maxLength: 100 })} error={createForm.formState.errors.name?.message} />
      <FieldInput label="Phone" register={createForm.register('phone', { required: 'Required', maxLength: 15 })} error={createForm.formState.errors.phone?.message} />
      <FieldInput label="Address" register={createForm.register('address')} />
      <div className="form-action-bottom"><SubmitButton busy={busy}>Add supplier</SubmitButton></div>
    </form></Surface>
    <DataTable columns={columns} rows={resource.data || []} loading={resource.loading} error={resource.error} onRetry={resource.refresh} searchHint="Search supplier name or phone" emptyTitle="No suppliers added" />
    {supplier && <Modal title={`Receive purchase · ${supplier.name}`} onClose={() => setSupplier(null)}><form className="form-grid" onSubmit={purchaseForm.handleSubmit(purchase)}>
      <SelectField label="Product" register={purchaseForm.register('product_id', { required: 'Choose a product' })} error={purchaseForm.formState.errors.product_id?.message} options={(products.data || []).map((p) => ({ value: p.product_id, label: p.name }))} />
      <FieldInput label="Quantity" type="number" min="0.01" step="0.01" register={purchaseForm.register('quantity', { required: 'Required', min: { value: 0.01, message: 'Must be positive' } })} error={purchaseForm.formState.errors.quantity?.message} />
      <FieldInput label="Unit cost (₹)" type="number" min="0" step="0.01" register={purchaseForm.register('unit_cost', { required: 'Required', min: 0 })} error={purchaseForm.formState.errors.unit_cost?.message} />
      <div className="form-actions"><Button type="button" variant="outline" onClick={() => setSupplier(null)}>Cancel</Button><SubmitButton busy={busy}>Receive stock</SubmitButton></div>
    </form></Modal>}
    {viewing && <Modal title={`Purchase history · ${viewing.supplier.name}`} onClose={() => setViewing(null)}>
      {viewing.purchases.length ? <div className="purchase-history">{viewing.purchases.map((item) => <article key={item.purchase_id}><div><strong>Purchase #{item.purchase_id}</strong><span>{formatDate(item.received_at)} · {money(item.total_cost)}</span></div><small>{item.items.map((line) => `${line.product} × ${line.quantity}`).join(' · ')}</small></article>)}</div> : <EmptyState title="No purchases recorded" />}
    </Modal>}{toast}</>;
}

async function editSupplier(row, resource, show) {
  const name = window.prompt('Supplier name:', row.name);
  if (name === null) return;
  const phone = window.prompt('Supplier phone:', row.phone);
  if (phone === null) return;
  const address = window.prompt('Supplier address:', row.address || '');
  if (address === null) return;
  try { await api.put(`/suppliers/${row.supplier_id}`, { name, phone, address }); show('Supplier updated.'); resource.refresh(); }
  catch (error) { show(error.message, 'error'); }
}

async function deactivateSupplier(row, resource, show) {
  if (!window.confirm(`Deactivate ${row.name}? Existing purchase history will remain.`)) return;
  try { await api.delete(`/suppliers/${row.supplier_id}`); show('Supplier deactivated.'); resource.refresh(); }
  catch (error) { show(error.message, 'error'); }
}

function AnalyticsPage() {
  const resource = useEndpoint('/analytics/summary');
  return <><PageTitle eyebrow="BUSINESS PERFORMANCE" title="Analytics" description="Charts use current delivered, billed and customer records." action={<Button variant="outline" onClick={resource.refresh}><RefreshCw size={16} />Refresh</Button>} />
    {resource.loading ? <Spinner /> : resource.error ? <ErrorState message={resource.error} onRetry={resource.refresh} /> : <>
      <div className="stats-grid"><StatCard label="Revenue billed" value={money(resource.data?.revenue_billed)} icon={Banknote} /><StatCard label="Revenue collected" value={money(resource.data?.revenue_collected)} icon={CreditCard} tone="blue" /><StatCard label="Delivery success" value={`${resource.data?.delivery_success_rate ?? 0}%`} detail="Delivered vs failed or missed attempts" icon={Truck} tone="gold" /><StatCard label="Complaint rating" value={resource.data?.avg_complaint_rating == null ? '—' : `${Number(resource.data.avg_complaint_rating).toFixed(1)} / 5`} icon={Activity} tone="violet" /></div>
      <div className="dashboard-grid"><Surface><SectionHeader title="Sales by product" detail="Delivered subscription value" />{resource.data?.sales_by_product?.length ? <LineChart rows={resource.data.sales_by_product} label="Sales" moneyAxis /> : <EmptyState title="No sales data yet" />}</Surface>
        <Surface><SectionHeader title="Sales by area" detail="Delivered subscription value" />{resource.data?.sales_by_area?.length ? <LineChart rows={resource.data.sales_by_area} label="Sales" moneyAxis color="#b18438" /> : <EmptyState title="No area data yet" />}</Surface></div>
      <Surface><SectionHeader title="Customer growth" detail="Registered customers by month" />{resource.data?.customer_growth?.length ? <LineChart rows={resource.data.customer_growth} label="Customers" color="#3f8060" /> : <EmptyState title="No customer growth data yet" />}</Surface>
    </>}
  </>;
}

function ReportsPage() {
  const [busy, setBusy] = useState('');
  const [reportDate, setReportDate] = useState(businessToday);
  const { show, toast } = useNotice();
  const reports = [
    ['Sales', 'Sales totals across fulfilled orders and delivered subscriptions', '/reports/sales', 'sales_report'],
    ['Customers', 'Customer account and contact summary', '/reports/customers', 'customer_report'],
    ['Billing', 'Invoice totals, payments and outstanding balances', '/reports/billing', 'billing_report'],
    ['Inventory', 'Current stock with low-stock indicators', '/reports/inventory', 'inventory_status'],
    ['Inventory movements', 'Stock additions, deductions and adjustments with reasons', '/reports/inventory-movements', 'inventory_movements'],
    ['Monthly revenue', 'Billed, collected and outstanding by month', '/reports/monthly-revenue', 'monthly_revenue'],
    ['Pending payments', 'Invoices with an outstanding balance', '/reports/pending-payments', 'pending_payments'],
    ['Delivery performance', 'Daily completion, failure and pending counts', '/reports/delivery-performance', 'delivery_performance'],
    ['Customer growth', 'New customer accounts by business month', '/reports/customer-growth', 'customer_growth'],
    ['Complaints', 'Case status and resolution time summary', '/reports/complaints', 'complaint_summary'],
  ];
  const download = async (path, name, format, params = {}) => {
    setBusy(`${name}-${format}`);
    try { const query = new URLSearchParams({ format, ...params }); await api.download(`${path}?${query}`, `${name}.${format}`); show(`${name} ${format.toUpperCase()} downloaded.`); }
    catch (error) { show(error.message, 'error'); } finally { setBusy(''); }
  };
  return <><PageTitle eyebrow="BUSINESS REPORTING" title="Reports" description="Download current application records as spreadsheets or PDF route sheets." />
    <Surface className="report-card"><div className="filter-strip"><label className="date-filter">Sales date<input className="field" type="date" value={reportDate} onChange={(event) => setReportDate(event.target.value)} /></label><Button variant="outline" disabled={Boolean(busy)} onClick={() => download('/reports/sales', 'daily_sales', 'csv', { date: reportDate })}><ArrowDownToLine size={15} />Daily sales CSV</Button><Button variant="outline" disabled={Boolean(busy)} onClick={() => download('/reports/sales', 'daily_sales', 'xlsx', { date: reportDate })}><ArrowDownToLine size={15} />Daily sales Excel</Button></div></Surface>
    <div className="report-grid">{reports.map(([title, description, path, name]) => <Surface key={title} className="report-card"><div className="report-icon"><FileText size={19} /></div><h2>{title}</h2><p>{description}</p><div className="report-actions"><Button variant="outline" disabled={Boolean(busy)} onClick={() => download(path, name, 'csv')}>{busy === `${name}-csv` ? 'Preparing…' : 'CSV'}</Button><Button variant="outline" disabled={Boolean(busy)} onClick={() => download(path, name, 'xlsx')}>{busy === `${name}-xlsx` ? 'Preparing…' : 'Excel'}</Button></div></Surface>)}</div>
    <Surface className="report-card"><div className="report-icon"><Truck size={19} /></div><h2>Daily delivery schedule</h2><p>Download customer addresses, route assignment, products and status for a selected date.</p><Button variant="outline" onClick={async () => { const day = window.prompt('Delivery date (YYYY-MM-DD):', businessToday()); if (!day) return; try { await api.download(`/reports/delivery-schedule?date=${day}`, `delivery-schedule-${day}.pdf`); show('Delivery schedule PDF downloaded.'); } catch (error) { show(error.message, 'error'); } }}><ArrowDownToLine size={15} />Download PDF</Button></Surface>{toast}</>;
}

function SettingsPage() {
  const resource = useEndpoint('/health');
  const { user } = useAuth();
  const apiOrigin = import.meta.env.VITE_API_URL || 'http://localhost:5000/api';
  return <><PageTitle eyebrow="WORKSPACE CONFIGURATION" title="Settings" description="Review service connectivity and deployment-managed application settings." action={<Button variant="outline" onClick={resource.refresh}><RefreshCw size={16} />Check API</Button>} />
    <div className="settings-grid"><Surface><div className="settings-icon"><Activity size={19} /></div><h2>API service</h2>{resource.loading ? <Spinner label="Checking service" /> : resource.error ? <div className="setting-status setting-fail"><span />Unavailable · {resource.error}</div> : <div className="setting-status setting-ok"><span />Healthy · {resource.data?.status}</div>}<p>Health check reports application process status. Database readiness is monitored by deployment health checks.</p></Surface>
      <Surface><div className="settings-icon"><UserRoundIcon /></div><h2>Your account</h2><dl className="settings-list"><div><dt>Name</dt><dd>{user.name}</dd></div><div><dt>Role</dt><dd>{roleLabel(user.role)}</dd></div><div><dt>Service URL</dt><dd className="setting-url">{apiOrigin}</dd></div></dl><p>Secrets and allowed frontend origins are set in the deployment environment.</p></Surface></div>
  </>;
}

function UserRoundIcon() { return <Users size={19} />; }

function ProfilePage() {
  const resource = useEndpoint('/customers/me');
  const { show, toast } = useNotice();
  const [busy, setBusy] = useState(false);
  const [addressOpen, setAddressOpen] = useState(false);
  const [editingAddress, setEditingAddress] = useState(null);
  const { register, handleSubmit, reset, formState: { errors } } = useForm();
  const addressForm = useForm();
  useEffect(() => { if (resource.data) reset(resource.data); }, [resource.data, reset]);
  const save = async (values) => {
    setBusy(true);
    try { const updated = await api.put('/customers/me', values); show('Profile updated.'); resource.setData((current) => ({ ...current, ...updated })); }
    catch (error) { show(error.message, 'error'); } finally { setBusy(false); }
  };
  const saveAddress = async (values) => {
    setBusy(true);
    try {
      if (editingAddress) await api.patch(`/customers/me/addresses/${editingAddress.address_id}`, values);
      else await api.post('/customers/me/addresses', values);
      show(editingAddress ? 'Address updated.' : 'Address added.'); setAddressOpen(false); setEditingAddress(null); addressForm.reset(); resource.refresh();
    } catch (error) { show(error.message, 'error'); } finally { setBusy(false); }
  };
  const editAddress = (address) => { setEditingAddress(address); addressForm.reset(address); setAddressOpen(true); };
  const removeAddress = async (address) => {
    if (!window.confirm(`Remove the ${address.label} address?`)) return;
    try { await api.delete(`/customers/me/addresses/${address.address_id}`); show('Address removed.'); resource.refresh(); }
    catch (error) { show(error.message, 'error'); }
  };
  return <><PageTitle eyebrow="ACCOUNT DETAILS" title="Profile" description="Keep your contact and default delivery details up to date." />
    {resource.loading ? <Spinner /> : resource.error ? <ErrorState message={resource.error} onRetry={resource.refresh} /> : <div className="profile-layout">
      <Surface><SectionHeader title="Personal information" detail="These details help the dairy team complete your delivery." /><form className="form-grid" onSubmit={handleSubmit(save)}>
        <FieldInput label="Full name" register={register('name', { required: 'Required', maxLength: 100 })} error={errors.name?.message} />
        <FieldInput label="Email address" type="email" disabled register={register('email')} />
        <FieldInput label="Phone number" register={register('phone', { required: 'Required', maxLength: 15 })} error={errors.phone?.message} />
        <FieldInput label="Delivery area" register={register('area', { required: 'Required', maxLength: 60 })} error={errors.area?.message} />
        <FieldInput label="Default address" register={register('address', { required: 'Required', maxLength: 2000 })} error={errors.address?.message} />
        <div className="form-actions"><SubmitButton busy={busy}>Save profile</SubmitButton></div>
      </form></Surface>
      <Surface><SectionHeader title="Saved addresses" detail="Manage multiple delivery locations from your address book." action={<Button variant="outline" onClick={() => { setEditingAddress(null); addressForm.reset({ label: 'Home', is_default: false }); setAddressOpen(true); }}><CirclePlus size={15} />Add address</Button>} />{resource.data?.addresses?.length ? <div className="address-list">{resource.data.addresses.map((address) => <article key={address.address_id}><div><strong>{address.label}</strong>{address.is_default && <span className="text-pill">Default</span>}</div><p>{address.address}<br />{address.area} · {address.phone}</p><div className="address-actions">{!address.is_default && <Button variant="quiet" onClick={async () => { try { await api.patch(`/customers/me/addresses/${address.address_id}`, { is_default: true }); show('Default address changed.'); resource.refresh(); } catch (error) { show(error.message, 'error'); } }}>Set default</Button>}<Button variant="quiet" onClick={() => editAddress(address)}>Edit</Button><Button variant="danger-quiet" onClick={() => removeAddress(address)}>Remove</Button></div></article>)}</div> : <EmptyState title="No saved addresses" />}</Surface>
    </div>}
    {addressOpen && <Modal title={editingAddress ? 'Edit address' : 'Add delivery address'} onClose={() => { setAddressOpen(false); setEditingAddress(null); }}><form className="form-grid" onSubmit={addressForm.handleSubmit(saveAddress)}>
      <FieldInput label="Label" register={addressForm.register('label', { required: 'Required', maxLength: 40 })} error={addressForm.formState.errors.label?.message} />
      <FieldInput label="Phone" register={addressForm.register('phone', { required: 'Required', maxLength: 15 })} error={addressForm.formState.errors.phone?.message} />
      <FieldInput label="Area" register={addressForm.register('area', { required: 'Required', maxLength: 60 })} error={addressForm.formState.errors.area?.message} />
      <FieldInput label="Address" register={addressForm.register('address', { required: 'Required', maxLength: 2000 })} error={addressForm.formState.errors.address?.message} />
      <label className="checkbox-field"><input type="checkbox" {...addressForm.register('is_default')} />Make this my default address</label>
      <div className="form-actions"><Button type="button" variant="outline" onClick={() => setAddressOpen(false)}>Cancel</Button><SubmitButton busy={busy}>Save address</SubmitButton></div>
    </form></Modal>}{toast}</>;
}

function NotificationsPage() {
  const resource = useEndpoint('/notifications/mine?page=1&per_page=100');
  const { show, toast } = useNotice();
  const notifications = resource.data?.items || [];
  const markRead = async (row) => {
    try { await api.patch(`/notifications/${row.notification_id}/read`, {}); show('Notification marked as read.'); resource.refresh(); }
    catch (error) { show(error.message, 'error'); }
  };
  const markAll = async () => {
    try { await api.post('/notifications/read-all', {}); show('All notifications marked as read.'); resource.refresh(); }
    catch (error) { show(error.message, 'error'); }
  };
  const columns = [
    { key: 'subject', label: 'Notification', render: (row) => <div className="notification-copy"><strong>{row.subject || 'Milkroute update'}</strong><span>{row.message}</span></div> },
    { key: 'channel', label: 'Channel' }, { key: 'sent_at', label: 'Received', render: (row) => formatDate(row.sent_at) },
    { key: 'is_read', label: 'Status', render: (row) => <StatusBadge value={row.is_read ? 'READ' : 'UNREAD'} /> },
    { key: 'action', label: '', searchable: false, render: (row) => !row.is_read ? <Button variant="quiet" onClick={() => markRead(row)}>Mark read</Button> : '—' },
  ];
  return <><PageTitle eyebrow="UPDATES & REMINDERS" title="Notifications" description="Delivery and service updates from your Milkroute account." action={<Button variant="outline" disabled={!notifications.some((n) => !n.is_read)} onClick={markAll}><Check size={16} />Mark all read</Button>} /><DataTable columns={columns} rows={notifications} loading={resource.loading} error={resource.error} onRetry={resource.refresh} emptyTitle="You're all caught up" />{toast}</>;
}

function VerifyPage() {
  const [busy, setBusy] = useState(false);
  const [scannerError, setScannerError] = useState('');
  const { show, toast } = useNotice();
  const { register, handleSubmit, setValue, formState: { errors } } = useForm();
  useEffect(() => {
    let scanner;
    let cancelled = false;
    import('html5-qrcode').then(({ Html5QrcodeScanner }) => {
      if (cancelled) return;
      scanner = new Html5QrcodeScanner('dairyflow-qr-reader', { fps: 8, qrbox: { width: 230, height: 230 }, aspectRatio: 1 }, false);
      scanner.render((value) => {
        try {
          const payload = JSON.parse(value);
          if (payload.delivery_id && payload.hash) { setValue('delivery_id', String(payload.delivery_id)); setValue('hash', payload.hash); setScannerError('QR scanned. Confirm below to complete delivery.'); }
          else setScannerError('This QR code is not a Milkroute delivery code.');
        } catch { setScannerError('This QR code is not a Milkroute delivery code.'); }
      }, () => {});
    }).catch((error) => {
      if (!cancelled) setScannerError(`Camera scanner unavailable: ${error.message}`);
    });
    return () => { cancelled = true; if (scanner) scanner.clear().catch(() => {}); };
  }, [setValue]);
  const verify = async (data) => {
    setBusy(true);
    try { await api.post('/deliveries/verify', { delivery_id: Number(data.delivery_id), hash: data.hash }); show(`Delivery #${data.delivery_id} confirmed.`); setValue('delivery_id', ''); setValue('hash', ''); }
    catch (error) { show(error.message, 'error'); } finally { setBusy(false); }
  };
  return <><PageTitle eyebrow="SECURE HANDOFF" title="QR verification" description="Scan the customer's expiring Milkroute delivery code or enter it manually." />
    <div className="verify-grid"><Surface><SectionHeader title="Scan code" detail="Allow camera access to scan a QR from the customer." /><div id="dairyflow-qr-reader" className="qr-scanner" />{scannerError && <p className="muted" role="status">{scannerError}</p>}</Surface>
      <Surface><SectionHeader title="Confirm delivery" detail="Verification records the handoff and updates inventory." /><form className="form-grid" onSubmit={handleSubmit(verify)}>
        <FieldInput label="Delivery ID" register={register('delivery_id', { required: 'Scan a QR or enter the delivery ID' })} error={errors.delivery_id?.message} />
        <FormField label="Secure QR hash" error={errors.hash?.message}><textarea className="field textarea hash-input" rows="3" {...register('hash', { required: 'Scan a QR or enter its hash' })} /></FormField>
        <div className="verify-note"><BadgeCheck size={18} /><span>Codes expire at the end of their scheduled delivery day and can only be used once by the assigned executive.</span></div>
        <div className="form-actions"><SubmitButton busy={busy}>Verify and confirm</SubmitButton></div>
      </form></Surface></div>{toast}</>;
}
