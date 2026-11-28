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

function ProductImage({ product, className = '' }) {
  return <span className={`product-image-wrap ${className}`} aria-hidden="true">
    <Milk className="product-image-fallback" size={20} strokeWidth={1.7} />
    {product.image_url && <img src={product.image_url} alt="" loading="lazy" decoding="async" referrerPolicy="no-referrer" onLoad={(event) => { const fallback = event.currentTarget.parentElement.querySelector('.product-image-fallback'); if (fallback) fallback.hidden = true; }} onError={(event) => { event.currentTarget.hidden = true; const fallback = event.currentTarget.parentElement.querySelector('.product-image-fallback'); if (fallback) fallback.hidden = false; }} />}
  </span>;
}

function UserGlyph() { return <Users size={16} />; }

export {
  LineChart, DoughnutChart, chartOptions,
  useEndpoint, useNotice, formatDate, businessToday, offsetBusinessDate, money,
  Surface, SectionHeader, SubmitButton, accountDisplayName, customerGreeting,
  ProductImage, UserGlyph,
  api, newIdempotencyKey,
};
