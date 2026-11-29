import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight, BarChart3, CalendarDays, Check, ClipboardCheck, Menu, Milk,
  PackageCheck, QrCode, ReceiptText, RefreshCw, ShieldCheck, Smartphone,
  Truck, Users, X,
} from 'lucide-react';
import { api } from '../api.js';

const navLinks = [
  { href: '#features', label: 'Features' },
  { href: '#catalog', label: 'Live Catalog' },
  { href: '#how-it-works', label: 'How It Works' },
  { href: '#roles', label: 'Roles' },
];

const features = [
  { icon: CalendarDays, title: 'Recurring milk plans', copy: 'Daily, alternate, and weekly schedules with clear quantities and service dates.' },
  { icon: Truck, title: 'Delivery operations', copy: 'Route assignment and real-time progress so every stop stays on the morning run.' },
  { icon: Users, title: 'Customer records', copy: 'Addresses, preferences, and order history in one customer file.' },
  { icon: PackageCheck, title: 'Stock visibility', copy: 'Morning and evening batches with inventory that matches what left the dairy.' },
  { icon: ReceiptText, title: 'Bills and payments', copy: 'Automated monthly statements and a clear view of dues still open.' },
  { icon: BarChart3, title: 'Operational reports', copy: 'Collection, distribution, and revenue insights from the records you already keep.' },
];

const roles = [
  {
    icon: Users,
    title: 'Customer Portal',
    kicker: 'Households',
    copy: 'Daily and weekly milk subscriptions, pause or resume delivery, a live catalog, and monthly invoices.',
    points: ['Pause and resume a plan', 'Live catalog and invoices'],
    primary: { to: '/signup', label: 'Create customer account' },
    secondary: { to: '/login?portal=CUSTOMER', label: 'Customer login' },
  },
  {
    icon: ShieldCheck,
    title: 'Dairy Administrator',
    kicker: 'Dairy office',
    copy: 'Staff and route management, inventory and stock control, automated billing, and operational reports.',
    points: ['Routes, stock, and staff', 'Billing and reports'],
    primary: { to: '/login?portal=ADMIN', label: 'Admin login' },
    secondary: { to: '/signup?portal=ADMIN', label: 'Admin signup' },
  },
  {
    icon: Truck,
    title: 'Delivery Executive',
    kicker: 'On the route',
    copy: 'A mobile-first route checklist, assigned stops, and QR or instant delivery confirmation.',
    points: ['Assigned stops checklist', 'QR delivery confirmation'],
    primary: { to: '/login?portal=DELIVERY', label: 'Delivery login' },
    note: 'Accounts are created by your dairy administrator in Admin → Employees.',
  },
];

const steps = [
  { n: '01', title: 'Open the right workspace', copy: 'Customers and admins can register. Delivery accounts are created by the dairy administrator, then sign in to their own portal.' },
  { n: '02', title: 'Set the day’s work', copy: 'Plans, stock batches, and route assignments sit in one place before the morning run starts.' },
  { n: '03', title: 'Deliver and close the month', copy: 'Confirm each stop, then review automated monthly bills without a separate spreadsheet.' },
];

const glance = [
  { label: 'Active subscriptions', value: '128', pill: 'Daily + weekly', tone: 'emerald' },
  { label: 'Assigned delivery stops', value: '42', pill: 'On route', tone: 'sky' },
  { label: 'Pending monthly bills', value: '17', pill: 'Due this cycle', tone: 'amber' },
];

function formatPrice(value) {
  const amount = Number(value);
  if (!Number.isFinite(amount)) return '—';
  return amount.toLocaleString('en-IN', { maximumFractionDigits: 2 });
}

export default function LandingPage() {
  const [products, setProducts] = useState([]);
  const [catalogState, setCatalogState] = useState('loading');
  const [menuOpen, setMenuOpen] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let active = true;
    setCatalogState('loading');
    api.get('/products/?page=1&per_page=8')
      .then((result) => {
        if (!active) return;
        setProducts(Array.isArray(result.items) ? result.items : []);
        setCatalogState('loaded');
      })
      .catch(() => { if (active) setCatalogState('unavailable'); });
    return () => { active = false; };
  }, [reloadKey]);

  useEffect(() => {
    if (!menuOpen) return undefined;
    const onKeyDown = (event) => { if (event.key === 'Escape') setMenuOpen(false); };
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, [menuOpen]);

  const closeMenu = () => setMenuOpen(false);

  return (
    <div className="min-h-screen bg-[#FAFAF8] text-[#0F172A] font-['Plus_Jakarta_Sans',Inter,ui-sans-serif,system-ui,sans-serif]">
      <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/75 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-7xl items-center gap-4 px-4 sm:h-[4.5rem] sm:px-6 lg:px-8">
          <Link to="/" className="flex min-w-0 items-center gap-2.5" aria-label="Milkroute home" onClick={closeMenu}>
            <span className="grid h-10 w-10 shrink-0 place-items-center rounded-2xl bg-[#0F5132] text-white shadow-sm" aria-hidden="true">
              <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 3.2c2.2 3.1 4.6 5.8 4.6 8.6a4.6 4.6 0 1 1-9.2 0c0-2.8 2.4-5.5 4.6-8.6z" />
                <path d="M5 20.2c2.2-1.3 4.1-1.3 7 0s4.8 1.3 7 0" />
              </svg>
            </span>
            <span className="min-w-0">
              <span className="block text-lg font-extrabold tracking-tight">Milkroute</span>
              <span className="hidden text-[10px] font-semibold uppercase tracking-[0.14em] text-[#15803D] sm:block">For Indian Dairies</span>
            </span>
          </Link>

          <nav className="mx-auto hidden items-center gap-7 lg:flex" aria-label="Page sections">
            {navLinks.map((link) => (
              <a key={link.href} href={link.href} className="text-sm font-semibold text-slate-600 transition-colors hover:text-[#0F5132]">
                {link.label}
              </a>
            ))}
          </nav>

          <div className="ml-auto hidden items-center gap-2 sm:flex">
            <Link to="/login" className="inline-flex min-h-11 items-center rounded-2xl border border-slate-200 bg-white px-4 text-sm font-semibold text-[#0F172A] transition hover:border-[#0F5132] hover:text-[#0F5132]">
              Team Login
            </Link>
            <Link to="/signup" className="inline-flex min-h-11 items-center gap-1.5 rounded-2xl bg-[#0F5132] px-4 text-sm font-semibold text-white shadow-sm transition hover:bg-[#15803D]">
              Create Customer Account
            </Link>
          </div>

          <button
            type="button"
            className="ml-auto grid h-11 w-11 place-items-center rounded-2xl border border-slate-200 bg-white text-[#0F172A] lg:hidden"
            aria-label={menuOpen ? 'Close menu' : 'Open menu'}
            aria-expanded={menuOpen}
            aria-controls="mobile-nav"
            onClick={() => setMenuOpen((open) => !open)}
          >
            {menuOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>

        {menuOpen && (
          <div id="mobile-nav" className="border-t border-slate-200 bg-white/95 px-4 py-4 backdrop-blur-xl lg:hidden">
            <nav className="flex flex-col" aria-label="Mobile">
              {navLinks.map((link) => (
                <a key={link.href} href={link.href} onClick={closeMenu} className="border-b border-slate-100 py-3 text-sm font-semibold text-[#0F172A]">
                  {link.label}
                </a>
              ))}
            </nav>
            <div className="mt-4 grid gap-2 sm:hidden">
              <Link to="/login" onClick={closeMenu} className="inline-flex min-h-11 items-center justify-center rounded-2xl border border-slate-200 text-sm font-semibold">
                Team Login
              </Link>
              <Link to="/signup" onClick={closeMenu} className="inline-flex min-h-11 items-center justify-center rounded-2xl bg-[#0F5132] text-sm font-semibold text-white">
                Create Customer Account
              </Link>
            </div>
          </div>
        )}
      </header>

      <main>
        <section className="relative overflow-hidden">
          <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top_right,rgba(2,132,199,0.08),transparent_42%),radial-gradient(ellipse_at_bottom_left,rgba(21,128,61,0.08),transparent_40%)]" />
          <div className="relative mx-auto grid max-w-7xl items-center gap-10 px-4 py-12 sm:px-6 sm:py-16 lg:grid-cols-2 lg:gap-14 lg:px-8 lg:py-20">
            <div>
              <p className="inline-flex items-center gap-2 rounded-full border border-emerald-200 bg-white px-3 py-1 text-[11px] font-bold tracking-[0.16em] text-[#15803D]">
                <span className="h-1.5 w-1.5 rounded-full bg-[#15803D]" />
                DAIRY WORKSPACE · DAILY OPERATIONS
              </p>
              <h1 className="mt-5 max-w-xl text-4xl font-extrabold leading-[1.05] tracking-tight text-[#0F172A] sm:text-5xl lg:text-[3.4rem]">
                Run your milk business from one simple platform.
              </h1>
              <p className="mt-5 max-w-lg text-base leading-relaxed text-slate-600 sm:text-lg">
                Manage products, customer orders, recurring daily deliveries, stock, and monthly bills in one practical workspace.
              </p>
              <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:items-center">
                <Link to="/signup" className="inline-flex min-h-12 items-center justify-center gap-2 rounded-2xl bg-[#0F5132] px-5 text-sm font-semibold text-white shadow-sm transition hover:-translate-y-0.5 hover:bg-[#15803D]">
                  Create a customer account <ArrowRight size={16} />
                </Link>
                <a href="#features" className="inline-flex min-h-12 items-center justify-center rounded-2xl border border-slate-200 bg-white px-5 text-sm font-semibold text-[#0F172A] transition hover:border-[#0284C7] hover:text-[#0284C7]">
                  Explore features
                </a>
              </div>
              <ul className="mt-7 flex flex-col gap-2 text-sm text-slate-600 sm:flex-row sm:flex-wrap sm:gap-x-5">
                {['Mobile-ready for delivery staff', 'Role-based access', 'Automated monthly billing'].map((item) => (
                  <li key={item} className="inline-flex items-center gap-2">
                    <Check size={15} className="text-[#15803D]" /> {item}
                  </li>
                ))}
              </ul>
            </div>

            <div className="rounded-[1.75rem] border border-white/80 bg-white/80 p-3 shadow-[0_24px_60px_-28px_rgba(15,23,42,0.35)] backdrop-blur-md sm:p-4" aria-label="Today at a glance">
              <div className="rounded-2xl border border-slate-100 bg-white p-5 sm:p-6">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <p className="text-[11px] font-bold tracking-[0.16em] text-[#0284C7]">TODAY AT A GLANCE</p>
                    <h2 className="mt-1 text-xl font-bold tracking-tight">Morning dairy run</h2>
                  </div>
                  <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-bold text-[#15803D]">Live view</span>
                </div>

                <div className="mt-5 rounded-2xl bg-[#FAFAF8] p-4">
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-semibold">Morning delivery progress</span>
                    <span className="font-bold text-[#0F5132]">94%</span>
                  </div>
                  <div className="mt-3 h-2.5 overflow-hidden rounded-full bg-emerald-100" role="img" aria-label="Morning delivery progress 94 percent">
                    <div className="h-full w-[94%] rounded-full bg-gradient-to-r from-[#0F5132] to-[#15803D]" />
                  </div>
                  <p className="mt-2 text-xs text-slate-500">4 stops left on the north route</p>
                </div>

                <div className="mt-4 grid gap-3 sm:grid-cols-3">
                  {glance.map((item) => (
                    <article key={item.label} className="rounded-2xl border border-slate-100 p-3">
                      <p className="text-xs text-slate-500">{item.label}</p>
                      <p className="mt-1 text-2xl font-extrabold tracking-tight">{item.value}</p>
                      <span className={`mt-2 inline-flex rounded-full px-2 py-0.5 text-[11px] font-bold ${item.tone === 'sky' ? 'bg-sky-50 text-[#0284C7]' : item.tone === 'amber' ? 'bg-amber-50 text-amber-800' : 'bg-emerald-50 text-[#15803D]'}`}>
                        {item.pill}
                      </span>
                    </article>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </section>

        <section id="roles" className="mx-auto max-w-7xl scroll-mt-24 px-4 py-16 sm:px-6 lg:px-8">
          <div className="max-w-2xl">
            <p className="text-xs font-bold tracking-[0.16em] text-[#15803D]">ROLE-BASED PORTALS</p>
            <h2 className="mt-2 text-3xl font-extrabold tracking-tight sm:text-4xl">A workspace for each person on the route.</h2>
            <p className="mt-3 text-slate-600">Customers, the dairy office, and delivery staff each get the tools for their day.</p>
          </div>
          <div className="mt-8 grid gap-4 lg:grid-cols-3">
            {roles.map(({ icon: Icon, title, kicker, copy, points, primary, secondary, note }) => (
              <article key={title} className="flex flex-col rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:-translate-y-1 hover:shadow-lg">
                <div className="flex items-center justify-between">
                  <span className="grid h-12 w-12 place-items-center rounded-2xl bg-emerald-50 text-[#0F5132]"><Icon size={22} /></span>
                  <span className="text-[11px] font-bold uppercase tracking-[0.14em] text-slate-400">{kicker}</span>
                </div>
                <h3 className="mt-5 text-xl font-bold">{title}</h3>
                <p className="mt-2 flex-1 text-sm leading-relaxed text-slate-600">{copy}</p>
                <ul className="mt-4 space-y-2 text-sm text-slate-700">
                  {points.map((point) => (
                    <li key={point} className="flex items-center gap-2"><Check size={15} className="text-[#15803D]" /> {point}</li>
                  ))}
                </ul>
                <div className="mt-6 flex flex-col gap-2">
                  <Link to={primary.to} className="inline-flex min-h-11 items-center justify-center rounded-2xl bg-[#0F5132] px-4 text-sm font-semibold text-white transition hover:bg-[#15803D]">
                    {primary.label}
                  </Link>
                  {secondary ? (
                    <Link to={secondary.to} className="inline-flex min-h-11 items-center justify-center rounded-2xl border border-slate-200 px-4 text-sm font-semibold text-[#0F172A] transition hover:border-[#0284C7] hover:text-[#0284C7]">
                      {secondary.label}
                    </Link>
                  ) : (
                    <p className="rounded-2xl border border-dashed border-slate-200 bg-slate-50 px-4 py-3 text-center text-xs font-medium leading-relaxed text-slate-500">
                      {note}
                    </p>
                  )}
                </div>
              </article>
            ))}
          </div>
        </section>

        <section id="how-it-works" className="scroll-mt-24 border-y border-slate-200/80 bg-white">
          <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
            <div className="max-w-2xl">
              <p className="text-xs font-bold tracking-[0.16em] text-[#0284C7]">HOW IT WORKS</p>
              <h2 className="mt-2 text-3xl font-extrabold tracking-tight sm:text-4xl">From the dairy counter to the doorstep.</h2>
            </div>
            <ol className="mt-8 grid gap-4 md:grid-cols-3">
              {steps.map((step) => (
                <li key={step.n} className="rounded-2xl border border-slate-100 bg-[#FAFAF8] p-6">
                  <span className="text-sm font-extrabold tracking-widest text-[#15803D]">{step.n}</span>
                  <h3 className="mt-3 text-lg font-bold">{step.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-600">{step.copy}</p>
                </li>
              ))}
            </ol>
          </div>
        </section>

        <section id="features" className="mx-auto max-w-7xl scroll-mt-24 px-4 py-16 sm:px-6 lg:px-8">
          <div className="max-w-2xl">
            <p className="text-xs font-bold tracking-[0.16em] text-[#15803D]">THE PLATFORM</p>
            <h2 className="mt-2 text-3xl font-extrabold tracking-tight sm:text-4xl">Everything your daily dairy work needs</h2>
            <p className="mt-3 text-slate-600">The jobs that move milk from the counter to a customer’s door, kept in one view.</p>
          </div>
          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {features.map(({ icon: Icon, title, copy }, index) => (
              <article key={title} className="relative overflow-hidden rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:-translate-y-1 hover:shadow-md">
                <span className="absolute right-5 top-5 text-xs font-extrabold tracking-widest text-slate-300">0{index + 1}</span>
                <span className="grid h-11 w-11 place-items-center rounded-2xl bg-sky-50 text-[#0284C7]"><Icon size={20} /></span>
                <h3 className="mt-4 pr-8 text-lg font-bold">{title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-600">{copy}</p>
              </article>
            ))}
          </div>
        </section>

        <section id="catalog" className="scroll-mt-24 bg-white">
          <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
            <div className="max-w-2xl">
              <p className="text-xs font-bold tracking-[0.16em] text-[#0284C7]">LIVE PRODUCT CATALOG</p>
              <h2 className="mt-2 text-3xl font-extrabold tracking-tight sm:text-4xl">Products ready for the next delivery.</h2>
              <p className="mt-3 text-slate-600">Names, pack sizes, and prices come straight from the dairy&apos;s live catalog.</p>
            </div>

            {catalogState === 'loading' && (
              <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4" role="status" aria-label="Loading catalog">
                {Array.from({ length: 4 }, (_, index) => (
                  <div key={index} className="overflow-hidden rounded-2xl border border-slate-200 bg-white">
                    <div className="h-36 animate-pulse bg-slate-100" />
                    <div className="space-y-3 p-4">
                      <div className="h-4 w-2/3 animate-pulse rounded-full bg-slate-100" />
                      <div className="h-3 w-1/2 animate-pulse rounded-full bg-slate-100" />
                      <div className="h-10 animate-pulse rounded-2xl bg-slate-100" />
                    </div>
                  </div>
                ))}
              </div>
            )}

            {(catalogState === 'unavailable' || (catalogState === 'loaded' && products.length === 0)) && (
              <div className="mt-8 flex flex-col items-start gap-4 rounded-2xl border border-slate-200 bg-[#FAFAF8] p-6 sm:flex-row sm:items-center sm:justify-between">
                <div className="flex items-start gap-3">
                  <span className="grid h-11 w-11 shrink-0 place-items-center rounded-2xl bg-white text-[#0F5132] shadow-sm"><Milk size={20} /></span>
                  <div>
                    <p className="font-semibold">Catalog syncing with dairy inventory</p>
                    <p className="mt-1 text-sm text-slate-600">Sign in to view your assigned plan, or retry in a moment.</p>
                  </div>
                </div>
                <div className="flex w-full flex-col gap-2 sm:w-auto sm:flex-row">
                  <button type="button" onClick={() => setReloadKey((key) => key + 1)} className="inline-flex min-h-11 items-center justify-center gap-2 rounded-2xl bg-[#0F5132] px-4 text-sm font-semibold text-white">
                    <RefreshCw size={15} /> Retry
                  </button>
                  <Link to="/login" className="inline-flex min-h-11 items-center justify-center rounded-2xl border border-slate-200 bg-white px-4 text-sm font-semibold">
                    Sign in
                  </Link>
                </div>
              </div>
            )}

            {catalogState === 'loaded' && products.length > 0 && (
              <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
                {products.map((product) => (
                  <article key={product.product_id} className="flex flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm transition hover:-translate-y-1 hover:shadow-lg">
                    <div className="relative grid h-40 place-items-center bg-gradient-to-br from-emerald-50 via-white to-sky-50">
                      <span className="absolute left-3 top-3 z-10 rounded-full bg-white/90 px-2.5 py-1 text-[11px] font-bold uppercase tracking-wide text-[#0F5132]">
                        {product.category || 'Dairy'}
                      </span>
                      <span className={`absolute bottom-3 right-3 z-10 inline-flex items-center gap-1.5 rounded-full bg-white px-2.5 py-1 text-[11px] font-bold ${product.available ? 'text-[#15803D]' : 'text-amber-800'}`}>
                        <i className={`h-1.5 w-1.5 rounded-full ${product.available ? 'bg-[#15803D]' : 'bg-amber-500'}`} />
                        {product.available ? 'In stock' : 'Out of stock'}
                      </span>
                      <Milk size={36} className="text-[#0F5132]" aria-hidden="true" />
                      {product.image_url && (
                        <img src={product.image_url} alt="" className="absolute inset-0 h-full w-full object-cover" loading="lazy" decoding="async" referrerPolicy="no-referrer" onError={(event) => { event.currentTarget.hidden = true; }} />
                      )}
                    </div>
                    <div className="flex flex-1 flex-col p-4">
                      <div className="flex items-start justify-between gap-3">
                        <h3 className="text-lg font-bold leading-tight">{product.name}</h3>
                        <span className="shrink-0 rounded-xl bg-slate-50 px-2 py-1 text-xs font-semibold text-slate-600">{product.unit}</span>
                      </div>
                      <p className="mt-3 text-xl font-extrabold tracking-tight text-[#0F5132]">
                        ₹{formatPrice(product.price_per_unit)}
                        <span className="ml-1 text-xs font-semibold text-slate-500">/ {product.unit}</span>
                      </p>
                      <Link to="/signup" className="mt-4 inline-flex min-h-11 items-center justify-center gap-2 rounded-2xl border border-emerald-200 bg-emerald-50 text-sm font-semibold text-[#0F5132] transition hover:bg-[#0F5132] hover:text-white">
                        Subscribe / Order <ArrowRight size={15} />
                      </Link>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </div>
        </section>

        <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
          <div className="rounded-[1.75rem] bg-[#0F5132] px-6 py-12 text-white shadow-lg sm:px-10 lg:px-14">
            <div className="flex flex-col items-start justify-between gap-8 lg:flex-row lg:items-center">
              <div className="max-w-xl">
                <p className="text-xs font-bold tracking-[0.16em] text-emerald-100">READY FOR THE MORNING RUN</p>
                <h2 className="mt-3 text-3xl font-extrabold tracking-tight sm:text-4xl">Bring your dairy&apos;s daily work into one clear view</h2>
                <p className="mt-3 text-emerald-50/90">Customers, administrators, and delivery staff share one dependable workspace.</p>
              </div>
              <div className="flex w-full flex-col gap-3 sm:w-auto sm:flex-row">
                <Link to="/signup" className="inline-flex min-h-12 items-center justify-center rounded-2xl bg-white px-5 text-sm font-semibold text-[#0F5132] transition hover:bg-emerald-50">
                  Create a customer account
                </Link>
                <Link to="/login" className="inline-flex min-h-12 items-center justify-center rounded-2xl border border-white/30 px-5 text-sm font-semibold text-white transition hover:bg-white/10">
                  Team login
                </Link>
              </div>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto grid max-w-7xl gap-10 px-4 py-12 sm:px-6 md:grid-cols-4 lg:px-8">
          <div className="md:col-span-2">
            <Link to="/" className="inline-flex items-center gap-2 font-extrabold">
              <span className="grid h-9 w-9 place-items-center rounded-2xl bg-[#0F5132] text-white"><Milk size={16} /></span>
              Milkroute
            </Link>
            <p className="mt-3 max-w-sm text-sm leading-relaxed text-slate-600">Built for Indian milk dairies. Daily plans, routes, stock, and monthly bills in one practical workspace.</p>
          </div>
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.14em] text-slate-400">Explore</p>
            <ul className="mt-3 space-y-2 text-sm font-medium text-slate-700">
              {navLinks.map((link) => <li key={link.href}><a href={link.href} className="hover:text-[#0F5132]">{link.label}</a></li>)}
            </ul>
          </div>
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.14em] text-slate-400">Role login</p>
            <ul className="mt-3 space-y-2 text-sm font-medium text-slate-700">
              <li><Link to="/login?portal=CUSTOMER" className="hover:text-[#0F5132]">Customer</Link></li>
              <li><Link to="/login?portal=ADMIN" className="hover:text-[#0F5132]">Dairy administrator</Link></li>
              <li><Link to="/login?portal=DELIVERY" className="hover:text-[#0F5132]">Delivery executive</Link></li>
              <li><Link to="/signup" className="hover:text-[#0F5132]">Create customer account</Link></li>
            </ul>
          </div>
        </div>
        <div className="border-t border-slate-100">
          <p className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-3 gap-y-1 px-4 py-4 text-xs text-slate-500 sm:px-6 lg:px-8">
            <span>© {new Date().getFullYear()} Milkroute</span>
            <span aria-hidden="true">·</span>
            <span>Made for dependable dairy service</span>
            <span className="ml-auto hidden items-center gap-3 sm:flex">
              <Smartphone size={14} /> <ClipboardCheck size={14} /> <QrCode size={14} />
            </span>
          </p>
        </div>
      </footer>
    </div>
  );
}
