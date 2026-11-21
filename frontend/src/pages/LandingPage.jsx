import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowDown, ArrowRight, BarChart3, CalendarDays, Check, ChevronRight,
  ClipboardCheck, CreditCard, Menu, Milk, PackageCheck, ShieldCheck,
  Truck, Users, X,
} from 'lucide-react';
import { api } from '../api.js';

const features = [
  { icon: CalendarDays, title: 'Flexible subscriptions', copy: 'Manage recurring plans, pauses, skips, and changes in one place.' },
  { icon: Truck, title: 'Daily delivery tracking', copy: 'Build delivery schedules and record completion or exceptions.' },
  { icon: Users, title: 'Customer management', copy: 'Keep customer profiles, addresses, orders, and service history together.' },
  { icon: PackageCheck, title: 'Inventory control', copy: 'Track stock updates and movement history with low-stock visibility.' },
  { icon: CreditCard, title: 'Billing and payments', copy: 'Review itemized bills, payment records, and outstanding balances.' },
  { icon: BarChart3, title: 'Useful reporting', copy: 'Explore operational summaries built from the application records.' },
];

const steps = [
  ['01', 'Create an account', 'Register as a customer or sign in to your dairy workspace.'],
  ['02', 'Choose products', 'Browse the current catalog and place an order or request a subscription.'],
  ['03', 'Plan delivery', 'The dairy team schedules deliveries and assigns delivery executives.'],
  ['04', 'Track service', 'Review delivery updates, invoices, payment history, and support requests.'],
];

export default function LandingPage() {
  const [products, setProducts] = useState([]);
  const [catalogState, setCatalogState] = useState('loading');
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    let active = true;
    api.get('/products/?page=1&per_page=6')
      .then((result) => {
        if (!active) return;
        setProducts(Array.isArray(result.items) ? result.items : []);
        setCatalogState('loaded');
      })
      .catch(() => { if (active) setCatalogState('unavailable'); });
    return () => { active = false; };
  }, []);

  const closeMenu = () => setMenuOpen(false);

  return <div className="landing-page">
    <header className="landing-header">
      <div className="landing-nav-wrap">
        <Link className="landing-brand" to="/" aria-label="Milkroute home" onClick={closeMenu}>
          <span className="landing-brand-mark"><Milk size={20} /></span><span>Milkroute</span>
        </Link>
        <button className="landing-menu-toggle" aria-label={menuOpen ? 'Close menu' : 'Open menu'} aria-expanded={menuOpen} onClick={() => setMenuOpen((open) => !open)}>
          {menuOpen ? <X size={21} /> : <Menu size={21} />}
        </button>
        <nav className={`landing-nav ${menuOpen ? 'landing-nav-open' : ''}`} aria-label="Main navigation">
          <a href="#features" onClick={closeMenu}>Features</a>
          <a href="#how-it-works" onClick={closeMenu}>How it works</a>
          <a href="#products" onClick={closeMenu}>Products</a>
          <a href="#about" onClick={closeMenu}>About</a>
          <a href="#contact" onClick={closeMenu}>Contact</a>
          <Link className="landing-mobile-login" to="/login" onClick={closeMenu}>Login</Link>
          <Link className="landing-mobile-start" to="/login?mode=register" onClick={closeMenu}>Get started <ArrowRight size={15} /></Link>
        </nav>
        <div className="landing-nav-actions"><Link to="/login" className="landing-login">Login</Link><Link to="/login?mode=register" className="landing-button landing-button-small">Get started <ArrowRight size={15} /></Link></div>
      </div>
    </header>

    <main>
      <section className="landing-hero">
        <div className="landing-hero-inner">
          <div className="landing-hero-copy">
            <div className="landing-kicker"><span className="landing-kicker-dot" /> A clearer way to run your dairy</div>
            <h1>Fresh milk.<br /><span>Delivered simply.</span><br />Managed smartly.</h1>
            <p>Milkroute brings customer service, recurring deliveries, inventory, and billing together in one practical dairy management platform.</p>
            <div className="landing-hero-actions"><Link to="/login?mode=register" className="landing-button">Create your account <ArrowRight size={17} /></Link><a href="#features" className="landing-text-link">Explore the platform <ChevronRight size={16} /></a></div>
            <div className="landing-trust"><ShieldCheck size={16} /><span>Role-based access for dairy teams, customers, and delivery executives</span></div>
          </div>
          <div className="landing-hero-art" aria-label="Illustrative preview of the Milkroute dairy management workspace" role="img">
            <div className="hero-interface">
              <div className="hero-window-bar"><span className="hero-window-dots"><i /><i /><i /></span><span>Milkroute workspace</span><small>PRODUCT PREVIEW</small></div>
              <div className="hero-workspace">
                <aside className="hero-mini-nav" aria-hidden="true"><span className="hero-mini-brand"><Milk size={15} /></span><i /><i /><i /><i /><i /></aside>
                <div className="hero-screen-main">
                  <div className="hero-screen-heading"><span>DAIRY OPERATIONS</span><strong>One clear view of your day</strong><small>Products, customers and deliveries in one workspace.</small></div>
                  <div className="hero-screen-cards"><div><CalendarDays size={14} /><span>Subscriptions</span><b>Recurring plans</b></div><div><Truck size={14} /><span>Delivery schedule</span><b>Daily routes</b></div><div><PackageCheck size={14} /><span>Inventory</span><b>Stock movement</b></div></div>
                  <div className="hero-screen-detail"><div className="hero-screen-chart"><div><b>Daily operations</b><small>Illustrative preview</small></div><div className="hero-chart-bars" aria-hidden="true"><i /><i /><i /><i /><i /><i /><i /><i /></div></div><div className="hero-screen-flow"><b>From order to doorstep</b><span><i /> Customer order</span><span><i /> Delivery assigned</span><span><i /> Status recorded</span></div></div>
                </div>
              </div>
            </div>
            <div className="hero-art-note"><span className="hero-note-icon"><Check size={15} /></span><span><strong>One connected workflow</strong><small>Built for everyday dairy operations</small></span></div>
            <div className="hero-art-label">MILKROUTE <span>•</span> DAIRY OPERATIONS</div>
          </div>
        </div>
        <a href="#features" className="landing-scroll-cue" aria-label="Scroll to features"><ArrowDown size={16} /></a>
      </section>

      <section className="landing-proof-strip" aria-label="Platform capabilities">
        <div><ClipboardCheck size={19} /><span>One connected workflow</span></div><i /><div><CalendarDays size={19} /><span>Recurring delivery support</span></div><i /><div><ShieldCheck size={19} /><span>Role-aware workspaces</span></div>
      </section>

      <section className="landing-section landing-features" id="features">
        <div className="landing-section-heading"><span className="landing-section-kicker">THE PLATFORM</span><h2>Everything your daily dairy work needs.</h2><p>Clear tools for the jobs that keep products moving from inventory to a customer's door.</p></div>
        <div className="landing-feature-grid">{features.map(({ icon: Icon, title, copy }, index) => <article className="landing-feature-card" key={title}>
          <div className={`landing-feature-icon feature-tone-${index % 3}`}><Icon size={20} strokeWidth={1.8} /></div><h3>{title}</h3><p>{copy}</p><span className="feature-card-index">0{index + 1}</span>
        </article>)}</div>
      </section>

      <section className="landing-process" id="how-it-works">
        <div className="landing-process-inner"><div className="landing-process-intro"><span className="landing-section-kicker landing-kicker-light">HOW IT WORKS</span><h2>A simple flow.<br />A better routine.</h2><p>Customers and dairy teams use dedicated workspaces, while the API enforces access for each role.</p><Link to="/login?mode=register" className="landing-process-link">Start with an account <ArrowRight size={16} /></Link></div>
          <div className="landing-steps">{steps.map(([number, title, copy]) => <article className="landing-step" key={number}><span className="landing-step-number">{number}</span><div><h3>{title}</h3><p>{copy}</p></div></article>)}</div>
        </div>
      </section>

      <section className="landing-section landing-products" id="products">
        <div className="landing-section-heading landing-products-heading"><span className="landing-section-kicker">PRODUCT CATALOG</span><h2>See what your dairy has available.</h2><p>This catalog is loaded from Milkroute's public product API. Prices and availability reflect its current database.</p></div>
        {catalogState === 'loading' && <div className="landing-catalog-message" role="status">Loading the live catalog…</div>}
        {catalogState === 'unavailable' && <div className="landing-catalog-empty"><Milk size={23} /><div><strong>Catalog is temporarily unavailable.</strong><span>Product information appears here when the application API is connected.</span></div><Link to="/login">Open Milkroute <ArrowRight size={15} /></Link></div>}
        {catalogState === 'loaded' && products.length === 0 && <div className="landing-catalog-empty"><Milk size={23} /><div><strong>No products are published yet.</strong><span>The dairy administrator can add available products from the workspace.</span></div></div>}
        {catalogState === 'loaded' && products.length > 0 && <div className="landing-product-grid">{products.map((product, index) => <article className="landing-product-card" key={product.product_id}>
          <div className={`landing-product-art product-art-${index % 4}`}><span className="product-art-orb" /><div className="product-art-vessel">{product.image_url && <img src={product.image_url} alt="" loading="lazy" decoding="async" referrerPolicy="no-referrer" onLoad={(event) => { const fallback = event.currentTarget.parentElement.querySelector('.product-art-fallback'); if (fallback) fallback.hidden = true; }} onError={(event) => { event.currentTarget.hidden = true; const fallback = event.currentTarget.parentElement.querySelector('.product-art-fallback'); if (fallback) fallback.hidden = false; }} />}<Milk className="product-art-fallback" size={25} /></div><span className="product-category">{product.category}</span></div>
          <div className="landing-product-info"><div><h3>{product.name}</h3><span>Per {product.unit}</span></div><strong>₹{Number(product.price_per_unit).toLocaleString('en-IN', { maximumFractionDigits: 2 })}</strong></div>
          <div className="landing-product-availability"><span className={product.available ? 'availability-dot' : 'availability-dot availability-dot-off'} />{product.available ? 'Available now' : 'Currently unavailable'}</div>
        </article>)}</div>}
        <div className="landing-product-footnote"><ShieldCheck size={15} /><span>Catalog information comes from the application database; no sample prices are shown.</span></div>
      </section>

      <section className="landing-preview" id="about">
        <div className="landing-preview-inner"><div className="preview-copy"><span className="landing-section-kicker">BUILT FOR REAL WORK</span><h2>Operations in view.<br /><em>Decisions with context.</em></h2><p>Milkroute's role-based workspace connects customer records, products, deliveries, inventory, and billing. Dashboard summaries are requested from the backend, so an empty database stays an honest empty state.</p><ul><li><Check size={16} /> Dedicated admin, customer, and delivery workspaces</li><li><Check size={16} /> Delivery and inventory workflows in one system</li><li><Check size={16} /> Reports based on saved application records</li></ul><Link to="/login" className="landing-button landing-button-dark">Explore the workspace <ArrowRight size={16} /></Link></div>
          <div className="preview-window" aria-label="Illustrative dashboard layout preview">
            <div className="preview-window-top"><div className="preview-window-dots"><i /><i /><i /></div><span>Milkroute workspace preview</span><span className="preview-window-status">ILLUSTRATION</span></div>
            <div className="preview-window-body"><div className="preview-mini-sidebar"><span /><span /><span /><span /><span /><span /></div><div className="preview-mini-content"><div className="preview-greeting"><div><small>DAIRY OPERATIONS</small><b>Today's overview</b></div><span><CalendarDays size={14} /> Live data after sign in</span></div><div className="preview-mini-cards"><div><Users size={15} /><small>Customers</small><b>From your database</b></div><div><Truck size={15} /><small>Deliveries</small><b>From your database</b></div><div><Milk size={15} /><small>Products</small><b>From your database</b></div></div><div className="preview-chart"><div className="preview-chart-heading"><span>Operations activity</span><small>Illustrative layout</small></div><div className="preview-chart-lines"><i /><i /><i /><i /></div><svg viewBox="0 0 480 100" preserveAspectRatio="none" aria-hidden="true"><path d="M0 78 C45 72 52 30 95 46 S148 74 183 54 S233 29 268 43 S316 67 350 45 S405 30 435 39 S461 28 480 18" /></svg></div><div className="preview-activity"><PackageCheck size={15} /><span>Activity and totals load from connected records</span><ChevronRight size={14} /></div></div></div>
          </div>
        </div>
      </section>

      <section className="landing-cta" id="contact"><div className="landing-cta-mark"><Milk size={21} /></div><span className="landing-section-kicker landing-kicker-light">READY WHEN YOU ARE</span><h2>Make your next delivery day<br />a little more organized.</h2><p>Create a customer account to explore the live catalog, or sign in to your dairy workspace.</p><div className="landing-cta-actions"><Link to="/login?mode=register" className="landing-button landing-button-cream">Create a customer account <ArrowRight size={16} /></Link><Link to="/login" className="landing-cta-login">Team login <ChevronRight size={16} /></Link></div><small>For support, sign in and contact your dairy team through the Complaints workspace.</small></section>
    </main>

    <footer className="landing-footer"><div className="landing-footer-main"><Link className="landing-brand landing-footer-brand" to="/"><span className="landing-brand-mark"><Milk size={19} /></span><span>Milkroute</span></Link><p>Simple tools for dairy management and home delivery.</p><span className="landing-project-title">Milk Dairy Management and Home Delivery System</span></div><div className="landing-footer-links"><div><strong>Explore</strong><a href="#features">Features</a><a href="#how-it-works">How it works</a><a href="#products">Product catalog</a></div><div><strong>Account</strong><Link to="/login">Login</Link><Link to="/login?mode=register">Register</Link><Link to="/login">Customer support</Link></div></div><div className="landing-footer-bottom"><span>© {new Date().getFullYear()} Milkroute</span><span>Made for dependable dairy service</span></div></footer>
  </div>;
}
