import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { ArrowDownToLine, ArrowRight, BadgeCheck, Bell, CalendarDays, Check, ClipboardList,
  Clock3, MapPin, QrCode, RefreshCw, Truck, Users,
} from 'lucide-react';
import { api } from '../api.js';
import {
  Button, DataTable, EmptyState, ErrorState, FieldInput, FormField, Modal,
  PageTitle, Spinner, StatCard, StatusBadge, Toast,
} from '../components/ui.jsx';
import {
  useEndpoint, useNotice, formatDate, businessToday, money, ProductImage,
  UserGlyph, Surface, SectionHeader, SubmitButton,
} from './shared.jsx';

function DeliveryToday() {
  const resource = useEndpoint('/deliveries/today');
  const { show, toast } = useNotice();
  const [failingId, setFailingId] = useState(null);
  const [reason, setReason] = useState('');
  const pending = resource.data?.filter((item) => item.status === 'PENDING').length || 0;
  const done = resource.data?.filter((item) => item.status === 'DELIVERED').length || 0;
  const fail = async (delivery) => {
    if (!reason.trim()) { show('Enter a reason for the failed delivery.', 'error'); return; }
    try { await api.post(`/deliveries/${delivery.delivery_id}/fail`, { reason }); show('Delivery exception recorded.'); setFailingId(null); setReason(''); resource.refresh(); }
    catch (error) { show(error.message, 'error'); }
  };
  return <><PageTitle eyebrow="TODAY'S ROUTE" title="Daily overview" description="Your assigned deliveries and customer instructions." action={<Button variant="outline" onClick={resource.refresh}><RefreshCw size={16} />Refresh route</Button>} />
    {resource.loading ? <Spinner /> : resource.error ? <ErrorState message={resource.error} onRetry={resource.refresh} /> : <>
      <div className="stats-grid"><StatCard label="Assigned stops" value={resource.data?.length || 0} detail="Today's route" icon={Truck} /><StatCard label="Delivered" value={done} detail="Confirmed today" icon={Check} tone="blue" /><StatCard label="Still pending" value={pending} detail="Awaiting completion" icon={Clock3} tone="gold" /></div>
      {resource.data?.length ? <div className="delivery-list">{resource.data.map((delivery, index) => <Surface key={delivery.delivery_id} className="delivery-card">
        <div className="route-index">{String(index + 1).padStart(2, '0')}</div><div className="delivery-main"><div className="delivery-card-title"><div><span className="eyebrow">{delivery.area}</span><h2>{delivery.customer}</h2></div><StatusBadge value={delivery.status} /></div>
          <div className="delivery-details"><div><span>ADDRESS</span><strong>{delivery.address}</strong></div><div><span>PRODUCT</span><strong>{delivery.product} · {delivery.quantity}</strong></div><div><span>CONTACT</span><strong>{delivery.phone}</strong></div>{delivery.order_id && <div><span>ORDER</span><strong>#{delivery.order_id}</strong></div>}</div>
          {delivery.status === 'PENDING' && <div className="delivery-controls">{failingId === delivery.delivery_id ? <div className="exception-form"><input className="field" value={reason} onChange={(event) => setReason(event.target.value)} placeholder="Reason for exception" aria-label="Reason for failed delivery" /><Button variant="danger" onClick={() => fail(delivery)}>Submit exception</Button><Button variant="outline" onClick={() => { setFailingId(null); setReason(''); }}>Cancel</Button></div> : <Button variant="danger-quiet" onClick={() => setFailingId(delivery.delivery_id)}>Report failed delivery</Button>}</div>}
        </div>
      </Surface>)}</div> : <EmptyState title="No stops assigned today">Your route is clear. Refresh later for new assignments.</EmptyState>}
    </>}{toast}</>;
}

function DeliveryHistory() {
  const resource = useEndpoint('/deliveries/history');
  const columns = [
    { key: 'scheduled_date', label: 'Date', render: (row) => formatDate(row.scheduled_date) },
    { key: 'source', label: 'Source', render: (row) => row.order_id ? `Order #${row.order_id}` : 'Subscription' },
    { key: 'customer', label: 'Customer' }, { key: 'address', label: 'Address' },
    { key: 'product', label: 'Product' }, { key: 'quantity', label: 'Qty' },
    { key: 'status', label: 'Result', render: (row) => <StatusBadge value={row.status} /> },
    { key: 'exception_reason', label: 'Exception' },
  ];
  return <><PageTitle eyebrow="ROUTE HISTORY" title="Delivery history" description="Completed and exception stops assigned to your account." action={<Button variant="outline" onClick={resource.refresh}><RefreshCw size={16} />Refresh</Button>} /><DataTable columns={columns} rows={resource.data || []} loading={resource.loading} error={resource.error} onRetry={resource.refresh} /></>;
}

function VerifyPage() {
  const [busy, setBusy] = useState(false);
  const [scannerError, setScannerError] = useState('');
  const { show, toast } = useNotice();
  const { register, handleSubmit, setValue, formState: { errors } } = useForm();
  useEffect(() => {
    let scanner;
    let cancelled = false;
    import('html5-qrcode').then(({ Html5QrcodeScanner }) => {
      if (cancelled) return;
      scanner = new Html5QrcodeScanner('dairyflow-qr-reader', { fps: 8, qrbox: { width: 230, height: 230 }, aspectRatio: 1 }, false);
      scanner.render((value) => {
        try {
          const payload = JSON.parse(value);
          if (payload.delivery_id && payload.hash) { setValue('delivery_id', String(payload.delivery_id)); setValue('hash', payload.hash); setScannerError('QR scanned. Confirm below to complete delivery.'); }
          else setScannerError('This QR code is not a Milkroute delivery code.');
        } catch { setScannerError('This QR code is not a Milkroute delivery code.'); }
      }, () => {});
    }).catch((error) => {
      if (!cancelled) setScannerError(`Camera scanner unavailable: ${error.message}`);
    });
    return () => { cancelled = true; if (scanner) scanner.clear().catch(() => {}); };
  }, [setValue]);
  const verify = async (data) => {
    setBusy(true);
    try { await api.post('/deliveries/verify', { delivery_id: Number(data.delivery_id), hash: data.hash }); show(`Delivery #${data.delivery_id} confirmed.`); setValue('delivery_id', ''); setValue('hash', ''); }
    catch (error) { show(error.message, 'error'); } finally { setBusy(false); }
  };
  return <><PageTitle eyebrow="SECURE HANDOFF" title="QR verification" description="Scan the customer's expiring Milkroute delivery code or enter it manually." />
    <div className="verify-grid"><Surface><SectionHeader title="Scan code" detail="Allow camera access to scan a QR from the customer." /><div id="dairyflow-qr-reader" className="qr-scanner" />{scannerError && <p className="muted" role="status">{scannerError}</p>}</Surface>
      <Surface><SectionHeader title="Confirm delivery" detail="Verification records the handoff and updates inventory." /><form className="form-grid" onSubmit={handleSubmit(verify)}>
        <FieldInput label="Delivery ID" register={register('delivery_id', { required: 'Scan a QR or enter the delivery ID' })} error={errors.delivery_id?.message} />
        <FormField label="Secure QR hash" error={errors.hash?.message}><textarea className="field textarea hash-input" rows="3" {...register('hash', { required: 'Scan a QR or enter its hash' })} /></FormField>
        <div className="verify-note"><BadgeCheck size={18} /><span>Codes expire at the end of their scheduled delivery day and can only be used once by the assigned executive.</span></div>
        <div className="form-actions"><SubmitButton busy={busy}>Verify and confirm</SubmitButton></div>
      </form></Surface></div>{toast}</>;
}

export { DeliveryToday, DeliveryHistory, VerifyPage };
