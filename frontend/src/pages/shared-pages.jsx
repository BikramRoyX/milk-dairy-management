import { useCallback, useEffect, useRef, useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link } from 'react-router-dom';
import { ArrowDownToLine, ArrowRight, CalendarDays, Check, ChevronRight, CirclePlus, ClipboardList, CreditCard, FileText,
  HeartHandshake, IndianRupee, MapPin, Milk, RefreshCw, Search,
  ShoppingBag, ShoppingCart, Truck, Trash2, Users,
} from 'lucide-react';
import { api, newIdempotencyKey } from '../api.js';
import {
  Button, DataTable, EmptyState, ErrorState, FieldInput, FormField, Modal,
  PageTitle, SelectField, Spinner, StatCard, StatusBadge, Toast,
} from '../components/ui.jsx';
import {
  useEndpoint, useNotice, formatDate, businessToday, offsetBusinessDate, money,
  ProductImage, Surface, SectionHeader, SubmitButton, accountDisplayName,
  customerGreeting, UserGlyph,
} from './shared.jsx';
import { DeliveryToday } from './delivery.jsx';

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

async function toggleProduct(row, resource, show) {
  if (!window.confirm(`${row.is_active ? 'Deactivate' : 'Reactivate'} ${row.name}?`)) return;
  try { if (row.is_active) await api.delete(`/products/${row.product_id}`); else await api.patch(`/products/${row.product_id}`, { is_active: true }); show(`Product ${row.is_active ? 'deactivated' : 'reactivated'}.`); resource.refresh(); }
  catch (error) { show(error.message, 'error'); }
}

export { ProductsPage, toggleProduct };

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
  const [skipOpen, setSkipOpen] = useState(false);
  const [skips, setSkips] = useState([]);
  const [loadingSkips, setLoadingSkips] = useState(false);
  const [saving, setSaving] = useState(false);
  const { register, handleSubmit, reset, formState: { errors } } = useForm({ defaultValues: { from: '', to: '', reason: '' } });

  const doAction = async () => {
    try { await api.patch(`/subscriptions/${row.sub_id}/${action}`, {}); show(`Subscription ${action}d.`); refresh(); }
    catch (error) { show(error.message, 'error'); }
  };
  const loadSkips = async () => {
    setLoadingSkips(true);
    try { setSkips(await api.get(`/subscriptions/${row.sub_id}/skips`)); }
    catch (error) { show(error.message, 'error'); }
    finally { setLoadingSkips(false); }
  };
  const openSkip = () => { reset({ from: businessToday(), to: '', reason: '' }); setSkipOpen(true); loadSkips(); };
  const submitSkip = async (values) => {
    setSaving(true);
    try {
      const payload = values.to && values.to !== values.from
        ? { from_date: values.from, to_date: values.to, reason: values.reason }
        : { date: values.from, reason: values.reason };
      const result = await api.post(`/subscriptions/${row.sub_id}/skip`, payload);
      const range = result.from_date === result.to_date ? result.from_date : `${result.from_date} → ${result.to_date}`;
      show(`${result.days} day(s) skipped (${range}).`);
      setSkipOpen(false); refresh(); loadSkips();
    } catch (error) { show(error.message, 'error'); }
    finally { setSaving(false); }
  };
  const removeSkip = async (skip) => {
    try { await api.delete(`/subscriptions/${row.sub_id}/skip/${skip.skip_id}`); show(`Skip on ${skip.skip_date} removed.`); loadSkips(); refresh(); }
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
  return <>
    <div className="table-actions">
      {action && <Button variant="quiet" onClick={doAction}>{action === 'pause' ? 'Pause' : 'Resume'}</Button>}
      {row.status === 'ACTIVE' && <Button variant="quiet" onClick={openSkip}>Vacation / skip</Button>}
      {row.status !== 'CANCELLED' && <Button variant="quiet" onClick={quantity}>Change quantity</Button>}
      {row.status !== 'CANCELLED' && <Button variant="danger-quiet" onClick={async () => { if (!window.confirm('Cancel this recurring subscription?')) return; try { await api.patch(`/subscriptions/${row.sub_id}/cancel`, {}); show('Subscription cancelled.'); refresh(); } catch (error) { show(error.message, 'error'); } }}>Cancel</Button>}
    </div>
    {skipOpen && <Modal title={`Vacation / skip dates · ${row.product}`} onClose={() => setSkipOpen(false)}>
      <p className="muted">Skip a single day or a vacation range. Milk is not delivered or billed on these dates.</p>
      <form className="form-grid" onSubmit={handleSubmit(submitSkip)} style={{ marginTop: 14 }}>
        <FieldInput label="From date" type="date" register={register('from', { required: 'Choose a start date' })} error={errors.from?.message} />
        <FieldInput label="To date (optional)" type="date" register={register('to')} />
        <FormField label="Reason (optional)"><input className="field" placeholder="Vacation, festival, etc." {...register('reason', { maxLength: 240 })} /></FormField>
        <div className="form-actions"><Button type="button" variant="outline" onClick={() => setSkipOpen(false)}>Close</Button><SubmitButton busy={saving}>Skip dates</SubmitButton></div>
      </form>
      <div className="section-title-row"><h2>Skipped dates</h2></div>
      {loadingSkips ? <Spinner label="Loading skipped dates" /> : skips.length ? (
        <div className="purchase-history">{skips.map((skip) => <article key={skip.skip_id}>
          <div><strong>{formatDate(skip.skip_date)}</strong><Button variant="danger-quiet" onClick={() => removeSkip(skip)}>Remove</Button></div>
          {skip.reason && <small>{skip.reason}</small>}
        </article>)}</div>
      ) : <EmptyState title="No skipped dates">Add a vacation range above to pause deliveries.</EmptyState>}
    </Modal>}
  </>;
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

export { OrdersPage, SubscriptionsPage, BillingPage, PaymentsPage, ComplaintsPage,
  DeliveriesPage, CustomerDeliveries, AdminDeliveries,
  SubscriptionActions, AdminSubscriptionActions, ComplaintStatus, RatingAction };

