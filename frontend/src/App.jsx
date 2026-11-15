import { useEffect, useMemo, useState } from 'react';
import { api } from './api.js';

const screens = {
  CUSTOMER: [
    ['catalogue', 'Catalogue'], ['subscription', 'Create subscription'], ['deliveries', 'My deliveries'],
    ['bills', 'Monthly bills'], ['complaints', 'Complaints'],
  ],
  DELIVERY: [['schedule', "Today's schedule"], ['scan', 'Code scan']],
  ADMIN: [
    ['dashboard', 'Dashboard'], ['products', 'Products'], ['inventory', 'Inventory & alerts'],
    ['complaint-admin', 'Complaints'], ['reports', 'Reports'], ['suppliers', 'Suppliers'], ['staff', 'Create staff'],
  ],
};
const firstScreen = { CUSTOMER: 'catalogue', DELIVERY: 'schedule', ADMIN: 'dashboard' };
const productsIcon = { Milk: '◯', Dairy: '◇', Curd: '◉', Ghee: '○' };
const statusClass = (s = '') => ({ DELIVERED: 'ok', PAID: 'ok', RESOLVED: 'ok', ACTIVE: 'ok', FAILED: 'bad', UNPAID: 'bad', OPEN: 'bad', PENDING: 'warn', PARTIAL: 'warn', IN_PROGRESS: 'warn' }[s] || '');

export default function App() {
  const [token, setToken] = useState(sessionStorage.getItem('token') || '');
  const [role, setRole] = useState(sessionStorage.getItem('role') || '');
  const [screen, setScreen] = useState(firstScreen[sessionStorage.getItem('role')] || 'login');
  const [data, setData] = useState([]);
  const [message, setMessage] = useState('');
  const [dark, setDark] = useState(localStorage.getItem('theme') === 'dark');
  const [form, setForm] = useState({});
  const nav = useMemo(() => screens[role] || [], [role]);

  function go(next) {
    const allowed = nav.some(([id]) => id === next) || ['login', 'register', 'forgot'].includes(next);
    setScreen(allowed ? next : (firstScreen[role] || 'login'));
    setMessage(''); setForm({});
  }
  async function load(path) {
    try { const result = await api(path); setData(Array.isArray(result) ? result : result ? [result] : []); }
    catch (e) { setMessage(e.message); setData([]); }
  }
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
    localStorage.setItem('theme', dark ? 'dark' : 'light');
  }, [dark]);
  useEffect(() => {
    if (!token || !role) return;
    const routes = { catalogue: '/products/', deliveries: '/deliveries/mine', bills: '/bills/mine', complaints: '/complaints/mine', schedule: '/deliveries/today', products: '/products/all', inventory: '/inventory/low-stock', 'complaint-admin': '/complaints/', suppliers: '/suppliers/' };
    if (routes[screen]) load(routes[screen]);
    else if (screen === 'dashboard') api('/analytics/summary').then(v => setData([v])).catch(e => setMessage(e.message));
  }, [screen, token, role]);
  function update(key, value) { setForm(v => ({ ...v, [key]: value })); }
  async function submit(path, method = 'POST', payload = form, success = 'Saved.') {
    try { const result = await api(path, { method, body: JSON.stringify(payload) }); setMessage(success); setForm({}); if (screen === 'login' && result.access_token) { sessionStorage.setItem('token', result.access_token); sessionStorage.setItem('role', result.role); setToken(result.access_token); setRole(result.role); setScreen(firstScreen[result.role]); } else if (screen === 'register') setScreen('login'); else if (screen === 'scan') load('/deliveries/today'); else { const endpoints = { products: '/products/all', inventory: '/inventory/low-stock', 'complaint-admin': '/complaints/', suppliers: '/suppliers/', complaints: '/complaints/mine' }; if (endpoints[screen]) load(endpoints[screen]); } }
    catch (e) { setMessage(e.message); }
  }
  function field(key, label, type = 'text', required = true) { return <label className="field-label" key={key}>{label}<input required={required} type={type} value={form[key] || ''} onChange={e => update(key, e.target.value)} /></label>; }
  function select(key, label, options) { return <label className="field-label" key={key}>{label}<select value={form[key] || ''} required onChange={e => update(key, e.target.value)}><option value="">Choose…</option>{options.map(x => <option key={x} value={x}>{x}</option>)}</select></label>; }
  function formBox(title, fields, path, method = 'POST', payload = form, button = 'Save') { return <section className="panel form-panel"><h2>{title}</h2><form onSubmit={e => { e.preventDefault(); submit(path, method, payload); }}><div className="form-grid">{fields}</div><button className="button" type="submit">{button}</button></form></section>; }
  function table(title, cols, rows) { return <section className="panel"><h2>{title}</h2>{rows.length ? <div className="table-wrap"><table><thead><tr>{cols.map(c => <th key={c}>{c}</th>)}</tr></thead><tbody>{rows.map((r, i) => <tr key={i}>{r.map((v, j) => <td data-label={cols[j]} key={j}>{typeof v === 'string' && ['DELIVERED','FAILED','PENDING','PAID','UNPAID','PARTIAL','OPEN','IN_PROGRESS','RESOLVED','ACTIVE'].includes(v) ? <span className={`tag ${statusClass(v)}`}>{v}</span> : v}</td>)}</tr>)}</tbody></table></div> : <p className="muted">Nothing here yet.</p>}</section>; }

  if (!token || !role) {
    return <main className="auth-shell"><header className="topbar"><a className="brand" href="#" onClick={e => { e.preventDefault(); setScreen('login'); }}>MILK / DAILY</a><button className="icon-button" onClick={() => setDark(!dark)} aria-label="Toggle dark mode">◐</button></header><section className="auth-card"><div className="eyebrow">HOME DELIVERY, MADE SIMPLE</div><h1>{screen === 'register' ? 'Create your account.' : screen === 'forgot' ? 'Reset your password.' : 'Good milk. Good mornings.'}</h1><p className="muted">Fresh dairy, delivered on your schedule.</p>{screen === 'register' ? <form onSubmit={e => { e.preventDefault(); submit('/auth/register', 'POST', form, 'Account created. Please sign in.'); }}><div className="form-grid">{field('name','Full name')}{field('email','Email','email')}{field('password','Password','password')}{field('phone','Phone')}{field('address','Address')}{field('area','Area')}</div><button className="button" type="submit">Create account</button></form> : screen === 'forgot' ? <form onSubmit={e => { e.preventDefault(); submit('/auth/forgot-password'); }}><div className="form-grid">{field('email','Email','email')}</div><button className="button">Send reset link</button></form> : <form onSubmit={e => { e.preventDefault(); submit('/auth/login'); }}><div className="form-grid">{field('email','Email','email')}{field('password','Password','password')}</div><button className="button">Sign in</button></form>}<div className="auth-links"><button className="text-button" onClick={() => { setScreen(screen === 'register' ? 'login' : 'register'); setMessage(''); }}> {screen === 'register' ? 'Already have an account? Sign in' : 'Create an account'} </button><button className="text-button" onClick={() => setScreen('forgot')}>Forgot password?</button></div>{message && <p className="notice" role="status">{message}</p>}</section><div className="hero-illustration" aria-hidden="true"><svg viewBox="0 0 640 230"><path d="M65 205h510M120 205V95l70-48 70 48v110m-104 0v-58h68v58m90 0V80h155v125m-116-125V45h76v35m-87 42h24m35 0h24m35 0h18m-136 45h24m35 0h24m35 0h18M80 205c12-40 21-55 40-72m11 72c-2-29 1-45 18-68m244 68c5-32 19-53 39-66m23 66c10-43 25-65 50-83" fill="none" stroke="currentColor" strokeWidth="2"/></svg></div></main>;
  }

  const title = [...nav, ['scan','Code scan'], ['subscription','Create subscription']].find(([id]) => id === screen)?.[1] || screen;
  const catalogue = screen === 'catalogue' && <><section className="welcome panel"><div><div className="eyebrow">FRESH FROM THE DAIRY</div><h1>Your daily essentials,<br/>delivered fresh.</h1><p>Choose your favourites and set a delivery routine that works for you.</p><button className="button" onClick={() => go('subscription')}>Start a subscription</button></div><div className="milk-art" aria-hidden="true"><svg viewBox="0 0 140 170"><path d="M48 18h44v18l13 18v103H35V54l13-18zM48 36h44M36 58h68M51 88h38v42H51z" fill="none" stroke="currentColor" strokeWidth="2"/><path d="M57 100h26m-26 10h26" stroke="currentColor" strokeWidth="2"/></svg></div></section><div className="product-grid">{data.map(p => <article className="product-card" key={p.product_id}><div className="product-icon" aria-hidden="true">{productsIcon[p.category] || '◯'}</div><div className="eyebrow">{p.category}</div><h3>{p.name}</h3><p className="muted">₹{p.price_per_unit} / {p.unit}</p><button className="text-button" onClick={() => { update('product_id', p.product_id); go('subscription'); }}>Choose product →</button></article>)}</div></>;
  const content = {
    catalogue,
    subscription: formBox('Create subscription', [select('product_id','Product',data.filter(x => x.is_active !== false).map(p => String(p.product_id))), field('quantity','Quantity','number'), select('plan_type','Delivery plan',['DAILY','WEEKLY','MONTHLY']), field('start_date','Start date','date',false)], '/subscriptions/'),
    deliveries: table('My deliveries',['Date','Product','Status'],data.map(x => [x.date,x.product,x.status])),
    bills: table('Monthly bills',['Month','Year','Total','Paid','Status'],data.map(x => [x.month,x.year,`₹${x.total_amount}`,`₹${x.amount_paid}`,x.payment_status])),
    complaints: <>{formBox('Raise a complaint',[field('subject','Subject'),field('description','Description')],'/complaints/')} {table('My complaints',['Subject','Description','Status','Rating'],data.map(x => [x.subject,x.description,x.status,x.rating || '—']))}</>,
    schedule: table("Today's schedule · your assigned area only",['Customer','Phone','Address','Product','Qty','Status'],data.map(x => [x.customer,x.phone,x.address,x.product,x.quantity,x.status])),
    scan: <>{formBox('Confirm delivery by code',[field('delivery_id','Delivery ID','number'),field('hash','HMAC-SHA256 code')],'/deliveries/verify','POST',form,'Verify delivery')}{message && <p className="notice">{message}</p>}</>,
    dashboard: <section className="metric-grid">{Object.entries(data[0] || {}).filter(([,v]) => typeof v !== 'object').map(([k,v]) => <article className="panel metric" key={k}><span className="eyebrow">{k.replaceAll('_',' ')}</span><strong>{String(v)}</strong></article>)}</section>,
    products: <>{formBox('Add product',[field('name','Product name'),field('price_per_unit','Price per unit','number'),field('unit','Unit'),field('category','Category'),field('stock_qty','Stock','number'),field('reorder_level','Reorder level','number')],'/products/')} {table('Products',['Name','Category','Price','Unit','Stock','Active'],data.map(x => [x.name,x.category,x.price_per_unit,x.unit,x.stock_qty,String(x.is_active)]))}</>,
    inventory: table('Low-stock alerts',['Product','Current stock','Reorder at','Unit'],data.map(x => [x.name,x.stock_qty,x.reorder_level,x.unit])),
    'complaint-admin': table('Complaint management',['Customer','Subject','Description','Status','Rating'],data.map(x => [x.user || x.user_name || x.user_id,x.subject,x.description,<><span className={`tag ${statusClass(x.status)}`}>{x.status}</span> <select aria-label="Update complaint status" defaultValue={x.status} onChange={e => submit(`/complaints/${x.complaint_id}/status`,'PATCH',{status:e.target.value},'Complaint updated.')}>{['OPEN','IN_PROGRESS','RESOLVED'].map(s => <option key={s}>{s}</option>)}</select></>,x.rating || '—'])),
    reports: <section className="panel"><h2>Operational reports</h2><p className="muted">Download reports generated from current system records.</p><div className="report-links"><a className="button secondary" href={`${import.meta.env.VITE_API_URL || 'http://localhost:5000/api'}/reports/delivery-schedule`} target="_blank" rel="noreferrer">Delivery schedule PDF</a><a className="button secondary" href={`${import.meta.env.VITE_API_URL || 'http://localhost:5000/api'}/reports/inventory`} target="_blank" rel="noreferrer">Inventory Excel</a><a className="button secondary" href={`${import.meta.env.VITE_API_URL || 'http://localhost:5000/api'}/reports/complaints`} target="_blank" rel="noreferrer">Complaints Excel</a></div></section>,
    suppliers: <>{formBox('Add supplier',[field('name','Supplier name'),field('phone','Phone'),field('address','Address', 'text',false)],'/suppliers/')} {table('Suppliers',['Name','Phone','Address'],data.map(x => [x.name,x.phone,x.address || '—']))}</>,
    staff: formBox('Create delivery executive',[field('name','Full name'),field('email','Email','email'),field('password','Temporary password','password'),field('phone','Phone'),field('address','Address'),field('area','User area'),field('assigned_area','Assigned delivery area'),field('vehicle_number','Vehicle number','text',false)],'/auth/staff'),
  }[screen];

  return <div className="app-shell"><header className="topbar"><a className="brand" href="#" onClick={e => { e.preventDefault(); go(firstScreen[role]); }}>MILK / DAILY</a><div className="top-actions"><span className="role-label">{role}</span><button className="icon-button" onClick={() => setDark(!dark)} aria-label="Toggle dark mode">◐</button><button className="text-button" onClick={() => { sessionStorage.clear(); setToken(''); setRole(''); setScreen('login'); }}>Sign out</button></div></header><div className="page-wrap"><nav className="menu" aria-label="Main menu">{nav.map(([id,label]) => <button key={id} className={`menu-item ${screen === id ? 'selected' : ''}`} onClick={() => go(id)}>{label}</button>)}</nav><main><div className="page-heading"><div><div className="eyebrow">MILK DAIRY · {role}</div><h1>{title}</h1></div>{screen !== 'catalogue' && <span className="today-date">{new Date().toLocaleDateString()}</span>}</div>{message && screen !== 'scan' && <p className="notice" role="status">{message}</p>}{content || <section className="panel"><p className="muted">Screen not available for this role.</p></section>}</main><footer>Fresh every morning. Made with care.</footer></div></div>;
}
