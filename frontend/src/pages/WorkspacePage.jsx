import { lazy, Suspense, useEffect, useRef, useState } from 'react';
import { Navigate, NavLink, Route, Routes, useLocation, useNavigate, useParams } from 'react-router-dom';
import {
  Archive, Bell, Boxes, CalendarDays, ChartNoAxesCombined,
  ClipboardList, CreditCard, FileBarChart, FileText, HeartHandshake, Home, LogOut, Menu,
  Milk, Package, Settings, ShoppingBag, ShoppingCart, Truck, UserRound,
  Users, X,
} from 'lucide-react';
import { useAuth } from './auth.jsx';
import LoginPage, { homeFor } from './pages/LoginPage.jsx';
import LandingPage from './pages/LandingPage.jsx';

// Re-export shared utilities and components
export {
  LineChart, DoughnutChart,
  useEndpoint, useNotice, formatDate, businessToday, offsetBusinessDate, money,
  Surface, SectionHeader, SubmitButton, accountDisplayName, customerGreeting,
  ProductImage, UserGlyph,
} from './pages/shared.jsx';

// Re-export shared role-based page components
export {
  ProductsPage, toggleProduct,
  OrdersPage, SubscriptionsPage, BillingPage, PaymentsPage, ComplaintsPage,
  DeliveriesPage, CustomerDeliveries, AdminDeliveries,
  SubscriptionActions, AdminSubscriptionActions, ComplaintStatus, RatingAction,
} from './pages/shared-pages.jsx';

// Re-export admin pages
export {
  AdminOverview, CustomersPage, EmployeesPage, InventoryPage, SuppliersPage,
  AnalyticsPage, ReportsPage, SettingsPage,
} from './pages/admin.jsx';

// Re-export customer pages
export { CustomerHome, ProfilePage, NotificationsPage } from './pages/customer.jsx';

// Re-export delivery pages
export { DeliveryToday, DeliveryHistory, VerifyPage } from './pages/delivery.jsx';

const AdminWorkspace = lazy(() => import('./pages/AdminWorkspace.jsx'));
const CustomerWorkspace = lazy(() => import('./pages/CustomerWorkspace.jsx'));
const DeliveryWorkspace = lazy(() => import('./pages/DeliveryWorkspace.jsx'));

const navItems = {
  ADMIN: [
    ['overview', 'Overview', Home], ['customers', 'Customers', Users], ['employees', 'Employees', UserRound],
    ['products', 'Products', Milk], ['inventory', 'Inventory', Boxes], ['orders', 'Orders', ShoppingCart],
    ['subscriptions', 'Subscriptions', CalendarDays], ['deliveries', 'Delivery management', Truck],
    ['billing', 'Billing', FileText], ['payments', 'Payments', CreditCard], ['complaints', 'Complaints', HeartHandshake],
    ['suppliers', 'Suppliers', Package], ['analytics', 'Analytics', ChartNoAxesCombined],
    ['reports', 'Reports', FileBarChart], ['settings', 'Settings', Settings], ['notifications', 'Notifications', Bell],
  ],
  CUSTOMER: [
    ['home', 'Home', Home], ['products', 'Browse products', Milk], ['subscriptions', 'My subscriptions', CalendarDays],
    ['deliveries', 'Delivery schedule', Truck], ['orders', 'Order history', ShoppingBag],
    ['invoices', 'Invoices', FileText], ['payments', 'Payments', CreditCard],
    ['complaints', 'Complaints', HeartHandshake], ['notifications', 'Notifications', Bell], ['profile', 'Profile', UserRound],
  ],
  DELIVERY: [
    ['today', 'Daily overview', Home], ['deliveries', 'Assigned deliveries', Truck],
    ['history', 'Delivery history', Archive], ['verify', 'QR verification', ClipboardList], ['notifications', 'Notifications', Bell],
  ],
};

function RequireRole({ children, roles }) {
  const { user } = useAuth();
  const location = useLocation();
  if (!user) return <Navigate to="/login" replace state={{ from: location }} />;
  if (!roles.includes(user.role)) return <Navigate to={homeFor(user.role)} replace />;
  return children;
}

function Shell() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const { page = 'overview' } = useParams();
  const location = useLocation();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [loggingOut, setLoggingOut] = useState(false);
  const menuButton = useRef(null);
  const sidebarRef = useRef(null);
  const closeMenu = () => { setMobileOpen(false); menuButton.current?.focus(); };
  useEffect(() => {
    if (!mobileOpen) return undefined;
    document.querySelector('.side-nav a')?.focus();
    const onKeyDown = (event) => {
      if (event.key === 'Escape') { closeMenu(); return; }
      if (event.key !== 'Tab') return;
      const focusable = [...(sidebarRef.current?.querySelectorAll('a[href], button:not([disabled])') || [])];
      if (!focusable.length) return;
      if (event.shiftKey && document.activeElement === focusable[0]) { event.preventDefault(); focusable.at(-1).focus(); }
      else if (!event.shiftKey && document.activeElement === focusable.at(-1)) { event.preventDefault(); focusable[0].focus(); }
    };
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, [mobileOpen]);
  const area = location.pathname.split('/')[1];
  const items = navItems[user.role] || [];
  const accountName = displayName(user.name, user.email);
  const current = items.find(([key]) => key === page)?.[1] || 'Workspace';
  const prefix = `/${area}`;
  const signOut = async () => {
    if (loggingOut) return;
    setLoggingOut(true);
    try {
      await Promise.all([logout(), new Promise((resolve) => window.setTimeout(resolve, 500))]);
    } catch {
      // Local credentials are cleared by AuthProvider even if the revoke request fails.
    } finally {
      navigate('/login', { replace: true });
    }
  };
  const linkList = <nav id="role-navigation" className="side-nav" aria-label="Main navigation">{items.map(([key, label, Icon]) => (
    <NavLink key={key} to={`${prefix}/${key}`} onClick={() => setMobileOpen(false)} className={({ isActive }) => `nav-item ${isActive ? 'nav-item-active' : ''}`}>
      <Icon size={18} strokeWidth={1.8} /><span>{label}</span>{key === 'complaints' && <span className="nav-dot" aria-hidden="true" />}
    </NavLink>
  ))}</nav>;
  return <div className="app-frame" data-role={user.role.toLowerCase()}>
    {mobileOpen && <button className="mobile-scrim" aria-label="Close navigation" onClick={closeMenu} />}
    <aside ref={sidebarRef} className={`sidebar ${mobileOpen ? 'sidebar-open' : ''}`}>
      <div className="sidebar-brand"><span className="brand-mark"><Milk size={21} /></span><span>Milkroute</span><button className="icon-button sidebar-close" aria-label="Close navigation" onClick={closeMenu}><X size={18} /></button></div>
      <div className="workspace-label">{workspaceTitle(user.role)}</div>{linkList}
      <div className="sidebar-bottom"><div className="service-card"><div className="service-status"><span /> Role-secured workspace</div><div>{roleLabel(user.role)} access</div></div>
        <div className="user-card">
          <span className="avatar">{accountName.split(' ').map((part) => part[0]).slice(0, 2).join('').toUpperCase()}</span>
          <span className="user-card-copy"><strong>{accountName}</strong><small>{roleLabel(user.role)}</small></span>
          <button className="icon-button signout-button" aria-label="Sign out" onClick={(event) => { event.stopPropagation(); signOut(); }}><LogOut size={16} /></button>
        </div>
      </div>
    </aside>
    <div className="main-column"><header className="topbar"><button ref={menuButton} className="icon-button mobile-menu" aria-label="Open navigation" aria-expanded={mobileOpen} aria-controls="role-navigation" onClick={() => setMobileOpen(true)}><Menu size={20} /></button>
        <div className="breadcrumb"><span>{roleLabel(user.role)}</span><span className="crumb-sep">/</span><strong>{current}</strong></div>
        <div className="topbar-actions"><button className="top-icon" title="Notification center" aria-label="Notification center" onClick={() => navigate(`${prefix}/notifications`)}><Bell size={18} /></button><span className="topbar-divider" /><span className="top-avatar">{accountName.slice(0, 1).toUpperCase()}</span><span className="top-user">{accountName}</span></div>
      </header><main className="content-area"><Suspense fallback={<div className="workspace-loading" role="status">Loading your workspace…</div>}>{(() => {
  const components = {
    ADMIN: AdminWorkspace,
    CUSTOMER: CustomerWorkspace,
    DELIVERY: DeliveryWorkspace,
  }[user.role];
  const Component = components;
  return <Component page={page} />;
})()}</Suspense></main><footer className="app-footer"><span>Milkroute</span><span>Milk Dairy Management and Home Delivery System</span></footer>
    </div>
    {loggingOut && <div className="logout-progress" role="status" aria-live="polite"><span>Signing you out…</span><div className="logout-progress-track" role="progressbar" aria-label="Signing out" aria-valuemin="0" aria-valuemax="100"><i /></div></div>}
  </div>;
}

function displayName(name, email) {
  if (typeof name === 'string' && name.trim() && !name.includes('@')) return name.trim();
  const localPart = (email || name || '').split('@')[0].replace(/[._-]+/g, ' ').trim();
  return localPart ? localPart.split(/\s+/).map((part) => part.charAt(0).toUpperCase() + part.slice(1)).join(' ') : 'Account';
}

function roleLabel(role) {
  return role === 'ADMIN' ? 'Dairy administrator' : role === 'DELIVERY' ? 'Delivery executive' : 'Customer';
}

function workspaceTitle(role) {
  return role === 'ADMIN' ? 'DAIRY OPERATIONS' : role === 'DELIVERY' ? 'DELIVERY ROUTE' : 'CUSTOMER ACCOUNT';
}

export function RoleRedirect() {
  const { user } = useAuth();
  return <Navigate to={user ? homeFor(user.role) : '/login'} replace />;
}
