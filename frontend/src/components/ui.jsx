import { useEffect, useMemo, useRef, useState } from 'react';
import { AlertCircle, ChevronLeft, ChevronRight, LoaderCircle, Search } from 'lucide-react';

export function Button({ children, className = '', variant = 'primary', ...props }) {
  return <button className={`button button-${variant} ${className}`} {...props}>{children}</button>;
}

export function PageTitle({ eyebrow, title, description, action }) {
  return <div className="page-title">
    <div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1>{description && <p>{description}</p>}</div>
    {action && <div className="page-action">{action}</div>}
  </div>;
}

export function Spinner({ label = 'Loading data' }) {
  return <div className="state-panel" role="status"><LoaderCircle className="spin" size={20} /> <span>{label}</span></div>;
}

export function ErrorState({ message, onRetry }) {
  return <div className="state-panel state-error" role="alert"><AlertCircle size={20} /><span>{message || 'Something went wrong.'}</span>{onRetry && <Button variant="quiet" onClick={onRetry}>Try again</Button>}</div>;
}

export function EmptyState({ title = 'Nothing here yet', children }) {
  return <div className="empty-state"><span className="empty-mark">DF</span><h3>{title}</h3><p>{children || 'When there is data to show, it will appear here.'}</p></div>;
}

export function StatCard({ label, value, detail, icon: Icon, tone = 'green' }) {
  return <article className="stat-card"><div className={`stat-icon tone-${tone}`}><Icon size={18} /></div><div className="stat-label">{label}</div><div className="stat-value">{value ?? '—'}</div>{detail && <div className="stat-detail">{detail}</div>}</article>;
}

export function StatusBadge({ value }) {
  const status = String(value || 'UNKNOWN').toUpperCase();
  const tone = ['ACTIVE', 'PAID', 'DELIVERED', 'FULFILLED', 'RESOLVED'].includes(status) ? 'good'
    : ['OPEN', 'PENDING', 'PARTIAL', 'CONFIRMED', 'IN_PROGRESS', 'AWAITING_ASSIGNMENT'].includes(status) ? 'pending'
      : ['FAILED', 'CANCELLED', 'INACTIVE', 'EXPIRED'].includes(status) ? 'bad' : 'neutral';
  const label = status === 'AWAITING_ASSIGNMENT' ? 'Awaiting driver' : status.replaceAll('_', ' ');
  return <span className={`status-badge status-${tone}`}>{label}</span>;
}

export function DataTable({ columns, rows = [], loading, error, onRetry, emptyTitle, searchHint = 'Search records', filters = [], pageInfo, onServerPageChange, onServerSearch, onServerFilters }) {
  const [term, setTerm] = useState('');
  const [page, setPage] = useState(1);
  const [selectedFilters, setSelectedFilters] = useState({});
  const pageSize = 8;
  useEffect(() => {
    if (!onServerSearch) return undefined;
    const timer = window.setTimeout(() => onServerSearch(term.trim()), 250);
    return () => window.clearTimeout(timer);
  }, [term, onServerSearch]);
  useEffect(() => {
    if (onServerFilters) onServerFilters(selectedFilters);
  }, [selectedFilters, onServerFilters]);
  const filtered = useMemo(() => {
    const query = term.trim().toLowerCase();
    return rows.filter((row) => {
      const textMatch = !query || columns.some((column) => {
        if (column.searchable === false) return false;
        const value = column.value ? column.value(row) : row[column.key];
        return String(value ?? '').toLowerCase().includes(query);
      });
      return textMatch && filters.every((filter) => !selectedFilters[filter.key] || String(row[filter.key] ?? '') === selectedFilters[filter.key]);
    });
  }, [columns, rows, term, filters, selectedFilters]);
  const pages = Math.max(1, pageInfo?.pages ?? Math.ceil(filtered.length / pageSize));
  const currentPage = pageInfo?.page ?? page;
  const visible = pageInfo ? filtered : filtered.slice((page - 1) * pageSize, page * pageSize);
  return <div className="table-card">
    <div className="table-toolbar"><div className="table-tools"><label className="search-box"><Search size={16} /><input value={term} placeholder={searchHint} onChange={(event) => { setTerm(event.target.value); setPage(1); }} /></label>{filters.map((filter) => <label key={filter.key} className="table-filter"><span className="sr-only">{filter.label}</span><select className="table-select" value={selectedFilters[filter.key] || ''} onChange={(event) => { setSelectedFilters((current) => ({ ...current, [filter.key]: event.target.value })); setPage(1); }}><option value="">All {filter.label.toLowerCase()}</option>{filter.options.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}</select></label>)}</div>
      <span className="table-count">{pageInfo ? `${pageInfo.total} records` : `${filtered.length} records`}</span></div>
    {loading ? <Spinner /> : error ? <ErrorState message={error} onRetry={onRetry} /> : filtered.length === 0 ? <EmptyState title={emptyTitle || 'No matching records'} /> : <>
      <div className="table-scroll"><table><thead><tr>{columns.map((column) => <th key={column.key}>{column.label}</th>)}</tr></thead>
        <tbody>{visible.map((row, index) => <tr key={row.id ?? row.user_id ?? row.product_id ?? row.order_id ?? row.sub_id ?? row.bill_id ?? row.complaint_id ?? row.delivery_id ?? row.supplier_id ?? index}>
          {columns.map((column) => <td key={column.key}>{column.render ? column.render(row) : String(column.value ? column.value(row) ?? '' : row[column.key] ?? '')}</td>)}
        </tr>)}</tbody></table></div>
      <div className="table-footer"><span>Page {currentPage} of {pages}</span><div className="pagination"><button aria-label="Previous page" disabled={currentPage <= 1} onClick={() => pageInfo ? onServerPageChange?.(currentPage - 1) : setPage((n) => n - 1)}><ChevronLeft size={16} /></button><button aria-label="Next page" disabled={currentPage >= pages} onClick={() => pageInfo ? onServerPageChange?.(currentPage + 1) : setPage((n) => n + 1)}><ChevronRight size={16} /></button></div></div>
    </>}
  </div>;
}

export function FormField({ label, error, children, hint }) {
  return <label className="form-field"><span>{label}</span>{children}{hint && <small>{hint}</small>}{error && <small className="field-error">{error}</small>}</label>;
}

export function SelectField({ label, register, error, options, ...props }) {
  return <FormField label={label} error={error}><select className="field" {...register} {...props}>{options.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}</select></FormField>;
}

export function Modal({ title, onClose, children }) {
  const modalRef = useRef(null);
  const closeRef = useRef(onClose);
  useEffect(() => { closeRef.current = onClose; }, [onClose]);
  useEffect(() => {
    const focusable = () => [...(modalRef.current?.querySelectorAll('button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), a[href]') || [])];
    focusable()[0]?.focus();
    const handleKey = (event) => {
      if (event.key === 'Escape') closeRef.current();
      if (event.key === 'Tab') {
        const nodes = focusable();
        if (!nodes.length) return;
        if (event.shiftKey && document.activeElement === nodes[0]) { event.preventDefault(); nodes.at(-1).focus(); }
        else if (!event.shiftKey && document.activeElement === nodes.at(-1)) { event.preventDefault(); nodes[0].focus(); }
      }
    };
    document.addEventListener('keydown', handleKey);
    return () => document.removeEventListener('keydown', handleKey);
  }, []);
  return <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
    <section ref={modalRef} className="modal" role="dialog" aria-modal="true" aria-labelledby="modal-title"><div className="modal-head"><h2 id="modal-title">{title}</h2><button className="icon-button" aria-label="Close dialog" onClick={onClose}>×</button></div>{children}</section>
  </div>;
}

export function Toast({ message, tone = 'success', onClose }) {
  if (!message) return null;
  return <div className={`toast toast-${tone}`} role={tone === 'error' ? 'alert' : 'status'}><span>{message}</span><button aria-label="Dismiss notification" onClick={onClose}>×</button></div>;
}

export function FieldInput({ label, error, register, type = 'text', ...props }) {
  return <FormField label={label} error={error}><input className="field" type={type} {...register} {...props} /></FormField>;
}
