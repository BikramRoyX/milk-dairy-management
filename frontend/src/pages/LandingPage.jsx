import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight, BarChart3, CalendarDays, Check, ClipboardCheck, Milk,
  PackageCheck, ReceiptText, ShieldCheck, Smartphone, Truck, Users,
} from 'lucide-react';
import { api } from '../api.js';

const features = [
  { icon: CalendarDays, title: 'Recurring milk plans', copy: 'Set delivery schedules with clear quantities and service dates.' },
  { icon: Truck, title: 'Delivery operations', copy: 'Assign deliveries, record progress, and keep customers informed.' },
  { icon: Users, title: 'Customer records', copy: 'Manage customer details, addresses, orders, and service history.' },
  { icon: PackageCheck, title: 'Stock visibility', copy: 'Record stock changes and review available inventory.' },
  { icon: ReceiptText, title: 'Bills and payments', copy: 'Review invoices, payment records, and outstanding balances.' },
  { icon: BarChart3, title: 'Operational reports', copy: 'Understand orders, deliveries, and billing from saved records.' },
];

export default function LandingPage() {
  const [products, setProducts] = useState([]);
  const [catalogState, setCatalogState] = useState('loading');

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

  return <div className="landing-page">
    <header className="landing-header">
      <div className="landing-nav-wrap">
        <Link className="landing-brand" to="/" aria-label="Milkroute home">
          <span className="landing-brand-mark"><Milk size={20} /></span><span>Milkroute</span>
        </Link>
        <nav className="landing-nav" aria-label="Main navigation">
          <a href="#features">Features</a><a href="#products">Products</a><a href="#about">About</a>
        </nav>
        <div className="landing-nav-actions"><Link to="/login" className="landing-login">Login</Link><Link to="/login?mode=register" className="landing-button landing-button-small">Get started <ArrowRight size={15} /></Link></div>
      </div>
    </header>

    <main>
      <section className="landing-hero">
        <div className="landing-hero-inner">
          <div className="landing-hero-copy">
            <div className="landing-kicker"><span className="landing-kicker-dot" /> Built for Indian milk dairies</div>
            <h1>Run your milk business from <span>one simple app.</span></h1>
            <p>Manage products, customer orders, recurring delivery, stock, and monthly bills in one practical workspace.</p>
            <div className="landing-hero-actions"><Link to="/login?mode=register" className="landing-button"><Users size={17} /> Create a customer account <ArrowRight size={17} /></Link><a href="#features" className="landing-text-link">Explore features</a></div>
            <div className="landing-trust"><ShieldCheck size={16} /><span>Separate access for administrators, customers, and delivery executives</span></div>
          </div>
          <div className="landing-hero-art" aria-label="Milkroute dairy operations" role="img">
            <div className="hero-interface"><div className="hero-window-bar"><span>Milkroute · daily operations</span><small>DAIRY WORKSPACE</small></div>
              <div className="hero-workspace"><div className="hero-screen-main"><div className="hero-screen-heading"><span>DAIRY OPERATIONS</span><strong>Today, at a glance</strong><small>One clear view for your team.</small></div>
                <div className="hero-screen-cards"><div><CalendarDays size={14} /><span>Subscriptions</span><b>Daily · Weekly</b></div><div><Truck size={14} /><span>Delivery list</span><b>Assigned stops</b></div></div>
                <div className="hero-screen-flow"><b>Daily workflow</b><span><i /> Review orders</span><span><i /> Assign delivery</span><span><i /> Review bills</span></div>
              </div></div>
            </div>
          </div>
        </div>
      </section>

      <section className="landing-proof-strip" aria-label="Platform capabilities"><div><ClipboardCheck size={19} /><span>Records for everyday dairy work</span></div><i /><div><Smartphone size={19} /><span>Customer and delivery views work on mobile</span></div><i /><div><ShieldCheck size={19} /><span>Role-based access</span></div></section>

      <section className="landing-section landing-features" id="features">
        <div className="landing-section-heading"><span className="landing-section-kicker">THE PLATFORM</span><h2>Everything your daily dairy work needs.</h2><p>Clear tools for the jobs that keep products moving from inventory to a customer's door.</p></div>
        <div className="landing-feature-grid">{features.map(({ icon: Icon, title, copy }, index) => <article className="landing-feature-card" key={title}>
          <div className={`landing-feature-icon feature-tone-${index % 3}`}><Icon size={20} strokeWidth={1.8} /></div><h3>{title}</h3><p>{copy}</p><span className="feature-card-index">0{index + 1}</span>
        </article>)}</div>
      </section>

      <section className="landing-section landing-products" id="products">
        <div className="landing-section-heading landing-products-heading"><span className="landing-section-kicker">LIVE PRODUCT CATALOG</span><h2>Products and delivery plans.</h2><p>Current product details and prices come from the dairy's catalog.</p></div>
        {catalogState === 'loading' && <div className="landing-catalog-message" role="status">Loading the live catalog…</div>}
        {catalogState === 'unavailable' && <div className="landing-catalog-empty"><Milk size={23} /><div><strong>Catalog is temporarily unavailable.</strong><span>Try again later or sign in to Milkroute.</span></div><Link to="/login">Open Milkroute <ArrowRight size={15} /></Link></div>}
        {catalogState === 'loaded' && products.length === 0 && <div className="landing-catalog-empty"><Milk size={23} /><div><strong>No products are published yet.</strong><span>The dairy administrator can add products from the workspace.</span></div></div>}
        {catalogState === 'loaded' && products.length > 0 && <div className="landing-product-grid">{products.map((product, index) => <article className="landing-product-card" key={product.product_id}>
          <div className={`landing-product-art product-art-${index % 4}`}><span className="product-art-orb" /><div className="product-art-vessel"><Milk className="product-art-fallback" size={25} />{product.image_url && <img src={product.image_url} alt={`${product.name} product`} loading="lazy" decoding="async" referrerPolicy="no-referrer" onError={(event) => { event.currentTarget.hidden = true; }} />}</div><span className="product-category">{product.category || 'Dairy'}</span><span className={`landing-product-status ${product.available ? '' : 'landing-product-status-off'}`}><i />{product.available ? 'Available' : 'Unavailable'}</span></div>
          <div className="landing-product-info"><div><h3>{product.name}</h3><span>₹{Number(product.price_per_unit).toLocaleString('en-IN', { maximumFractionDigits: 2 })} per {product.unit}</span></div><strong>{product.unit}</strong></div>
          <div className="landing-product-body"><p>{product.description || 'Ask the dairy team for product details.'}</p><div className="landing-plan-note"><CalendarDays size={15} /><span>Daily, weekly, or monthly delivery plans</span></div><Link to="/login?mode=register" className="landing-product-link">Create account to order <ArrowRight size={15} /></Link></div>
        </article>)}</div>}
        <div className="landing-product-footnote"><ShieldCheck size={15} /><span>Catalog information comes from the application database.</span></div>
      </section>

      <section className="landing-cta" id="about"><div className="landing-cta-mark"><Milk size={21} /></div><span className="landing-section-kicker landing-kicker-light">MADE FOR THE EVERYDAY ROUTINE</span><h2>Bring your dairy's daily work into one clear view.</h2><p>Browse the live catalog or sign in to the workspace for your role.</p><div className="landing-cta-actions"><Link to="/login?mode=register" className="landing-button landing-button-cream">Create a customer account <ArrowRight size={16} /></Link><Link to="/login" className="landing-cta-login">Team login <ArrowRight size={16} /></Link></div></section>
    </main>
    <footer className="landing-footer"><div className="landing-footer-main"><Link className="landing-brand landing-footer-brand" to="/"><span className="landing-brand-mark"><Milk size={19} /></span><span>Milkroute</span></Link><p>Simple tools for dairy management and home delivery.</p></div><div className="landing-footer-bottom"><span>© {new Date().getFullYear()} Milkroute</span><span>Made for dependable dairy service</span></div></footer>
  </div>;
}
