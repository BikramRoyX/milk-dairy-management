import { useCallback, useEffect, useRef, useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link } from 'react-router-dom';
import { ArrowRight, Bell, CalendarDays, Check, ChevronRight, CirclePlus, CreditCard, FileText,
  HeartHandshake, MapPin, Milk, RefreshCw, ShoppingBag, Truck, UserRound,
} from 'lucide-react';
import { api } from '../api.js';
import { useAuth } from '../auth.jsx';
import {
  Button, DataTable, EmptyState, ErrorState, FieldInput, FormField, Modal,
  PageTitle, Spinner, StatCard, StatusBadge, Toast,
} from '../components/ui.jsx';
import {
  useEndpoint, useNotice, formatDate, businessToday, money, ProductImage,
  accountDisplayName, customerGreeting, Surface, SectionHeader, SubmitButton,
} from './shared.jsx';
import {
  ProductsPage, OrdersPage, SubscriptionsPage, BillingPage, PaymentsPage,
  ComplaintsPage, DeliveriesPage,
} from './shared-pages.jsx';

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
        <Link to="/customer/invoices" className="customer-summary-card"><span className="customer-summary-icon customer-summary-amber"><CreditCard size={18} /></span><span><small>Outstanding dues</small><strong>{money(outstanding)}</strong><em>Review invoices</em></span><ChevronRight size={17} /></Link>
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
        <Surface><SectionHeader title="Available products" detail="From your dairy's live catalogue" action={<Link className="customer-view-link" to="/customer/products">Browse all <ArrowRight size={14} /></Link>} />
          {recommended.length ? <div className="customer-recommended-list">{recommended.map((product) => <Link key={product.product_id} to="/customer/products" className="customer-recommended-product"><ProductImage product={product} className="customer-recommended-image" /><span><strong>{product.name}</strong><small>{money(product.price_per_unit)} / {product.unit}</small></span><ChevronRight size={16} /></Link>)}</div> : <EmptyState title="No products available">Published products will appear here when your dairy adds them.</EmptyState>}
        </Surface>
      </div>
    </>}
  </>;
}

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

export { CustomerHome, ProfilePage, NotificationsPage };
