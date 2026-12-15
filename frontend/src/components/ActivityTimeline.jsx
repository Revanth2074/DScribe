import { Activity, AlertCircle, CheckCircle2, FilePlus2, Pencil, Trash2, X } from 'lucide-react';

const ACTION_META = {
  CREATED: { label: 'Patient admitted', tone: 'created', icon: FilePlus2 },
  UPDATED: { label: 'Details updated', tone: 'updated', icon: Pencil },
  DISCHARGED: { label: 'Patient discharged', tone: 'discharged', icon: CheckCircle2 },
  DELETED: { label: 'Record deleted', tone: 'deleted', icon: Trash2 },
};

const FIELD_LABELS = {
  name: 'Name',
  age: 'Age',
  gender: 'Gender',
  ward: 'Ward',
  department: 'Department',
  doctor: 'Doctor',
  admission_date: 'Admission Date',
  status: 'Status',
};

const formatDateTime = (value) =>
  new Date(value).toLocaleString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    timeZone: 'Asia/Kolkata',
  });

function TimelineBody({ activities, loading, error, showPatientName }) {
  if (loading) {
    return (
      <div className="loading-state">
        <span className="loader" /> Loading activity history…
      </div>
    );
  }
  if (error) {
    return (
      <div className="error-banner" role="alert">
        <AlertCircle size={17} />
        <span>{error}</span>
      </div>
    );
  }
  if (!activities.length) {
    return (
      <div className="empty-state">
        <div className="empty-icon">
          <Activity size={22} />
        </div>
        <strong>No activity recorded yet</strong>
        <span>Actions on patient records will appear here chronologically.</span>
      </div>
    );
  }

  return (
    <ol className="timeline-list">
      {activities.map((item) => {
        const meta = ACTION_META[item.action] || { label: item.action, tone: 'updated', icon: Activity };
        const Icon = meta.icon;
        const changeEntries = item.changes ? Object.entries(item.changes) : [];

        return (
          <li className="timeline-item" key={item.id}>
            <div className={`timeline-dot ${meta.tone}`}>
              <Icon size={15} />
            </div>
            <div className="timeline-card">
              <div className="timeline-head">
                <div className="timeline-title-wrap">
                  <span className={`activity-badge ${meta.tone}`}>{meta.label}</span>
                  {showPatientName && (
                    <strong className="timeline-patient">
                      {item.patient_name}
                      {item.patient_id ? ` (#${item.patient_id})` : ' (Deleted)'}
                    </strong>
                  )}
                </div>
                <span className="timeline-meta">
                  {formatDateTime(item.created_at)} · {item.actor}
                </span>
              </div>
              <p className="timeline-desc">{item.description}</p>
              {changeEntries.length > 0 && (
                <ul className="change-list">
                  {changeEntries.map(([field, diff]) => (
                    <li className="change-chip" key={field}>
                      <strong>{FIELD_LABELS[field] || field}:</strong>{' '}
                      <span className="change-from">{String(diff.from)}</span> →{' '}
                      <span className="change-to">{String(diff.to)}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </li>
        );
      })}
    </ol>
  );
}

export default function ActivityTimeline({ patient, activities, loading, error, onClose, isModal = true }) {
  if (!isModal) {
    return <TimelineBody activities={activities} loading={loading} error={error} showPatientName />;
  }

  return (
    <div className="overlay" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <section className="modal timeline-modal" role="dialog" aria-modal="true" aria-labelledby="history-modal-title">
        <div className="modal-head">
          <div>
            <span className="eyebrow">AUDIT TRAIL</span>
            <h2 id="history-modal-title">Activity history · {patient?.name}</h2>
            <p>
              Patient ID #{patient?.id} · {patient?.ward} ({patient?.department})
            </p>
          </div>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="Close">
            <X size={19} />
          </button>
        </div>
        <div className="timeline-scroll">
          <TimelineBody activities={activities} loading={loading} error={error} showPatientName={false} />
        </div>
        <div className="modal-actions">
          <button type="button" className="btn btn-light" onClick={onClose}>
            Close
          </button>
        </div>
      </section>
    </div>
  );
}
