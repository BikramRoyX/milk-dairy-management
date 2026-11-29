import { useCallback, useRef, useState } from 'react';
import { useForm } from 'react-hook-form';
import { Activity, ArrowDownToLine, ArrowRight, BadgeCheck, Bell, Boxes, CalendarDays, ChartNoAxesCombined,
  CirclePlus, CreditCard, FileBarChart, FileText, HeartHandshake, Milk, Package,
  RefreshCw, Settings, ShoppingCart, Truck, Users, UserRound, Banknote,
} from 'lucide-react';
import { api, baseURL, newIdempotencyKey } from '../api.js';
import { useAuth } from '../auth.jsx';
import {
  Button, DataTable, EmptyState, ErrorState, FieldInput, FormField, Modal,
  PageTitle, SelectField, Spinner, StatCard, StatusBadge, Toast,
} from '../components/ui.jsx';
import {
  useEndpoint, useNotice, formatDate, businessToday, money, LineChart,
  DoughnutChart, ProductImage, Surface, SectionHeader, SubmitButton,
} from './shared.jsx';
import {
  ProductsPage, OrdersPage, SubscriptionsPage, BillingPage, PaymentsPage,
  ComplaintsPage, DeliveriesPage,
} from './shared-pages.jsx';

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
  const [areaRow, setAreaRow] = useState(null);
  const [toggleRow, setToggleRow] = useState(null);
  const { show, toast } = useNotice();
  const { register, handleSubmit, reset, formState: { errors } } = useForm();
  const areaForm = useForm();
  const submit = async (values) => {
    setBusy(true);
    try { await api.post('/auth/staff', values); setOpen(false); reset(); show('Delivery executive created.'); resource.refresh(); }
    catch (error) { show(error.message, 'error'); } finally { setBusy(false); }
  };
  const saveArea = async (values) => {
    if (!areaRow) return;
    setBusy(true);
    try { await api.patch(`/auth/staff/${areaRow.user_id}`, { assigned_area: values.assigned_area.trim() }); show('Delivery area updated.'); setAreaRow(null); resource.refresh(); }
    catch (error) { show(error.message, 'error'); } finally { setBusy(false); }
  };
  const toggleAccess = async () => {
    if (!toggleRow) return;
    setBusy(true);
    try { await api.patch(`/auth/staff/${toggleRow.user_id}`, { is_active: !toggleRow.is_active }); show('Executive account updated.'); setToggleRow(null); resource.refresh(); }
    catch (error) { show(error.message, 'error'); } finally { setBusy(false); }
  };
  const openArea = (row) => { areaForm.reset({ assigned_area: row.area }); setAreaRow(row); };
  const rows = resource.data || [];
  const columns = [
    { key: 'name', label: 'Executive', render: (row) => <div className="table-person"><span className="mini-avatar">{row.name?.slice(0, 1)}</span><span><strong>{row.name}</strong><small>{row.email}</small></span></div> },
    { key: 'phone', label: 'Phone' }, { key: 'area', label: 'Assigned area' },
    { key: 'vehicle_number', label: 'Vehicle' }, { key: 'is_active', label: 'Status', render: (row) => <StatusBadge value={row.is_active ? 'ACTIVE' : 'INACTIVE'} /> },
    { key: 'actions', label: '', searchable: false, render: (row) => <div className="table-actions"><Button variant="quiet" onClick={() => openArea(row)}>Change area</Button><Button variant="quiet" onClick={() => setToggleRow(row)}>{row.is_active ? 'Deactivate' : 'Reactivate'}</Button></div> },
  ];
  return <>
    <PageTitle eyebrow="PEOPLE & ACCESS" title="Employees" description="Manage delivery executives, assigned areas and account access. Executives sign in only through the Delivery portal." action={<Button onClick={() => setOpen(true)}><CirclePlus size={16} />Add executive</Button>} />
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
    </form></Modal>}
    {areaRow && <Modal title={`Change area · ${areaRow.name}`} onClose={() => setAreaRow(null)}><form className="form-grid" onSubmit={areaForm.handleSubmit(saveArea)}>
      <FieldInput label="Assigned delivery area" register={areaForm.register('assigned_area', { required: 'Required' })} error={areaForm.formState.errors.assigned_area?.message} />
      <div className="form-actions"><Button type="button" variant="outline" onClick={() => setAreaRow(null)}>Cancel</Button><SubmitButton busy={busy}>Save area</SubmitButton></div>
    </form></Modal>}
    {toggleRow && <Modal title={`${toggleRow.is_active ? 'Deactivate' : 'Reactivate'} access`} onClose={() => setToggleRow(null)}><p className="muted">{toggleRow.is_active ? `Disable sign-in for ${toggleRow.name}? They will not be able to access the delivery workspace until reactivated.` : `Restore sign-in for ${toggleRow.name}?`}</p><div className="form-actions" style={{ marginTop: 16 }}><Button type="button" variant="outline" onClick={() => setToggleRow(null)}>Cancel</Button><Button type="button" variant={toggleRow.is_active ? 'danger' : 'primary'} disabled={busy} onClick={toggleAccess}>{toggleRow.is_active ? 'Deactivate' : 'Reactivate'}</Button></div></Modal>}
    {toast}
  </>;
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
  return <>
    <PageTitle eyebrow="PROCUREMENT" title="Suppliers" description="Maintain suppliers and receive purchases directly into inventory." />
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
    </Modal>}{toast}
  </>;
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
  const apiOrigin = baseURL;
  return <><PageTitle eyebrow="WORKSPACE CONFIGURATION" title="Settings" description="Review service connectivity and deployment-managed application settings." action={<Button variant="outline" onClick={resource.refresh}><RefreshCw size={16} />Check API</Button>} />
    <div className="settings-grid"><Surface><div className="settings-icon"><Activity size={19} /></div><h2>API service</h2>{resource.loading ? <Spinner label="Checking service" /> : resource.error ? <div className="setting-status setting-fail"><span />Unavailable · {resource.error}</div> : <div className="setting-status setting-ok"><span />Healthy · {resource.data?.status}</div>}<p>Health check reports application process status. Database readiness is monitored by deployment health checks.</p></Surface>
      <Surface><div className="settings-icon"><UserRound size={19} /></div><h2>Your account</h2><dl className="settings-list"><div><dt>Name</dt><dd>{user.name}</dd></div><div><dt>Role</dt><dd>{user.role}</dd></div><div><dt>Service URL</dt><dd className="setting-url">{apiOrigin}</dd></div></dl><p>Secrets and allowed frontend origins are set in the deployment environment.</p></Surface></div>
  </>;
}

export { AdminOverview, CustomersPage, EmployeesPage, InventoryPage, SuppliersPage,
  AnalyticsPage, ReportsPage, SettingsPage };
