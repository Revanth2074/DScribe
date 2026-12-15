import { useEffect, useMemo, useRef, useState } from 'react';
import {
  Activity,
  AlertCircle,
  ArrowUpRight,
  Check,
  ChevronDown,
  ClipboardList,
  Clock3,
  Download,
  HeartPulse,
  Plus,
  RefreshCw,
  Search,
  SlidersHorizontal,
  Stethoscope,
  Users,
  X,
} from 'lucide-react';
import { api } from './api';
import PatientModal from './components/PatientModal';

const blankOptions = { genders: [], wards: [], departments: [], doctors: [], statuses: [] };
const sortOptions = [
  ['recent', 'Recently added'],
  ['admission_desc', 'Admission date (Newest)'],
  ['admission_asc', 'Admission date (Oldest)'],
  ['name_asc', 'Name (A–Z)'],
  ['age_asc', 'Age (Youngest)'],
  ['age_desc', 'Age (Oldest)'],
];

const initials = (name = '') => name.split(' ').map((x) => x[0]).slice(0, 2).join('').toUpperCase();
const dateLabel = (value) =>
  new Date(`${value}T00:00:00`).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });

const escapeCsv = (value) => {
  const str = String(value ?? '');
  return /[",\n\r]/.test(str) ? `"${str.replace(/"/g, '""')}"` : str;
};

export default function App() {
  const [options, setOptions] = useState(blankOptions);
  const [patients, setPatients] = useState([]);
  const [filters, setFilters] = useState({ search: '', ward: '', department: '', doctor: '', status: '' });
  const [sort, setSort] = useState('recent');
  const [modalPatient, setModalPatient] = useState(undefined);
  const [deletePatient, setDeletePatient] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [toast, setToast] = useState('');
  const [showFilters, setShowFilters] = useState(() => (typeof window !== 'undefined' ? window.innerWidth > 760 : true));
  const [refreshing, setRefreshing] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);
  const searchInputRef = useRef(null);

  // Dropdown data is stable; fetch it once instead of on every search/filter change.
  useEffect(() => {
    const controller = new AbortController();
    api
      .options({ signal: controller.signal })
      .then(setOptions)
      .catch((e) => {
        if (e.name !== 'AbortError') setError(e.message);
      });
    return () => controller.abort();
  }, []);

  // Debounce search and cancel stale requests so older results cannot overwrite newer ones.
  useEffect(() => {
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      setLoading(true);
      setError('');
      try {
        const query = { ...filters, ...(sort !== 'recent' ? { sort } : {}) };
        const rows = await api.patients(query, { signal: controller.signal });
        setPatients(rows);
      } catch (e) {
        if (e.name !== 'AbortError') setError(e.message);
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
          setRefreshing(false);
        }
      }
    }, 250);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [filters, sort, refreshKey]);

  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(''), 3000);
    return () => clearTimeout(timer);
  }, [toast]);

  // Keyboard shortcuts: Esc closes open modals, '/' focuses search when outside inputs.
  useEffect(() => {
    function onKeyDown(event) {
      if (event.key === 'Escape') {
        if (deletePatient) {
          setDeletePatient(null);
        } else if (modalPatient !== undefined) {
          setModalPatient(undefined);
        }
        return;
      }
      if (event.key === '/' && modalPatient === undefined && !deletePatient) {
        const tag = event.target?.tagName;
        if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || event.target?.isContentEditable) return;
        event.preventDefault();
        searchInputRef.current?.focus();
      }
    }
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [modalPatient, deletePatient]);

  const counts = useMemo(
    () => ({
      total: patients.length,
      admitted: patients.filter((p) => p.status === 'Admitted').length,
      discharged: patients.filter((p) => p.status === 'Discharged').length,
    }),
    [patients]
  );

  async function savePatient(data) {
    if (modalPatient) await api.update(modalPatient.id, data);
    else await api.create(data);
    setModalPatient(undefined);
    setToast(modalPatient ? 'Patient details updated.' : 'Patient admitted successfully.');
    setRefreshKey((key) => key + 1);
  }

  async function discharge(patient) {
    try {
      await api.discharge(patient.id);
      setToast(`${patient.name} marked as discharged.`);
      setRefreshKey((key) => key + 1);
    } catch (e) {
      setError(e.message);
    }
  }

  async function removePatient() {
    try {
      await api.remove(deletePatient.id);
      setDeletePatient(null);
      setToast('Patient record deleted.');
      setRefreshKey((key) => key + 1);
    } catch (e) {
      setError(e.message);
      setDeletePatient(null);
    }
  }

  function exportCsv() {
    if (!patients.length) return;
    const headers = ['ID', 'Name', 'Age', 'Gender', 'Ward', 'Department', 'Doctor', 'Admission Date', 'Status'];
    const lines = [
      headers.join(','),
      ...patients.map((p) =>
        [p.id, p.name, p.age, p.gender, p.ward, p.department, p.doctor, p.admission_date, p.status]
          .map(escapeCsv)
          .join(',')
      ),
    ];
    const blob = new Blob([lines.join('\r\n')], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    const stamp = new Date().toLocaleDateString('en-CA', { timeZone: 'Asia/Kolkata' });
    link.href = url;
    link.download = `patients-${stamp}.csv`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    setToast(`Exported ${patients.length} patient ${patients.length === 1 ? 'record' : 'records'} to CSV.`);
  }

  const activeFilters = Object.values(filters).filter(Boolean).length;
  const setFilter = (key, value) => setFilters((old) => ({ ...old, [key]: value }));
  const toggleStatusFilter = (targetStatus) =>
    setFilter('status', filters.status === targetStatus ? '' : targetStatus);

  const filterFields = [
    ['ward', 'All wards', options.wards],
    ['department', 'All departments', options.departments],
    ['doctor', 'All doctors', options.doctors],
    ['status', 'All statuses', options.statuses],
  ];

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">
            <HeartPulse size={22} />
          </div>
          <div>
            <strong>careflow</strong>
            <span>HOSPITAL CONSOLE</span>
          </div>
        </div>
        <div className="side-label">WORKSPACE</div>
        <a className="nav-item active">
          <ClipboardList size={18} /> Patient admissions <span className="nav-count">{counts.total}</span>
        </a>
        <div className="side-note">
          <div className="note-icon">
            <Activity size={17} />
          </div>
          <strong>Care starts here.</strong>
          <p>A clear view of every patient, every ward, every day.</p>
        </div>
        <div className="sidebar-bottom">
          <div className="online-dot" /> System workspace <span>•</span> Demo
        </div>
      </aside>
      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb">
            Workspace <span>/</span> <strong>Patient admissions</strong>
          </div>
          <div className="top-actions">
            <span className="today-label">
              <Clock3 size={15} />{' '}
              {new Date().toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short' })}
            </span>
            <div className="avatar">CF</div>
          </div>
        </header>
        <div className="content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">HOSPITAL OVERVIEW</div>
              <h1>Patient admissions</h1>
              <p>Manage patient records and keep your care teams in sync.</p>
            </div>
            <button className="btn btn-primary admit-btn" onClick={() => setModalPatient(null)}>
              <Plus size={17} /> Admit patient
            </button>
          </div>
          <div className="stats-grid">
            <Stat
              icon={<Users size={19} />}
              label="Total patients"
              value={counts.total}
              helper={filters.status ? 'Click to show all statuses' : 'Matching current view'}
              tone="blue"
              active={!filters.status}
              onClick={() => setFilter('status', '')}
            />
            <Stat
              icon={<Activity size={19} />}
              label="Currently admitted"
              value={counts.admitted}
              helper={filters.status === 'Admitted' ? 'Filtered · click to clear' : 'Click to filter admitted'}
              tone="green"
              active={filters.status === 'Admitted'}
              onClick={() => toggleStatusFilter('Admitted')}
            />
            <Stat
              icon={<Check size={19} />}
              label="Discharged"
              value={counts.discharged}
              helper={filters.status === 'Discharged' ? 'Filtered · click to clear' : 'Click to filter discharged'}
              tone="purple"
              active={filters.status === 'Discharged'}
              onClick={() => toggleStatusFilter('Discharged')}
            />
          </div>
          <section className="panel">
            <div className="panel-head">
              <div>
                <h2>Patient directory</h2>
                <p>Browse, search and manage admitted patients.</p>
              </div>
              <div className="panel-actions">
                <button
                  className="btn btn-light refresh-btn"
                  onClick={exportCsv}
                  disabled={loading || patients.length === 0}
                  title="Download current view as CSV"
                >
                  <Download size={15} /> Export CSV
                </button>
                <button
                  className="btn btn-light refresh-btn"
                  onClick={() => {
                    setRefreshing(true);
                    setRefreshKey((key) => key + 1);
                  }}
                  disabled={refreshing}
                >
                  <RefreshCw size={15} className={refreshing ? 'spin' : ''} /> Refresh
                </button>
              </div>
            </div>
            <div className="toolbar">
              <div className="search-box">
                <Search size={17} />
                <input
                  ref={searchInputRef}
                  value={filters.search}
                  onChange={(e) => setFilter('search', e.target.value)}
                  placeholder="Search by patient name…"
                  aria-label="Search by patient name"
                />
                <kbd title="Press / to focus search">/</kbd>
              </div>
              <button
                type="button"
                className={`btn btn-filter ${showFilters ? 'selected' : ''}`}
                aria-expanded={showFilters}
                onClick={() => setShowFilters((visible) => !visible)}
              >
                <SlidersHorizontal size={16} /> Filters{' '}
                {activeFilters > 0 && <span className="filter-count">{activeFilters}</span>}
                <ChevronDown size={14} className={showFilters ? 'rotated' : ''} />
              </button>
              <button
                className="btn btn-light clear-btn"
                onClick={() => setFilters({ search: '', ward: '', department: '', doctor: '', status: '' })}
                disabled={!activeFilters}
              >
                <X size={14} /> Clear
              </button>
            </div>
            <div className={`filter-grid ${showFilters ? 'show' : ''}`}>
              {filterFields.map(([key, label, values]) => (
                <label className="filter-field" key={key}>
                  <span>{key === 'status' ? 'STATUS' : key.toUpperCase()}</span>
                  <select value={filters[key]} onChange={(e) => setFilter(key, e.target.value)}>
                    <option value="">{label}</option>
                    {(values || []).map((v) => (
                      <option key={v}>{v}</option>
                    ))}
                  </select>
                </label>
              ))}
            </div>
            {error && (
              <div className="error-banner">
                <AlertCircle size={17} />
                <span>{error}</span>
                <button onClick={() => setRefreshKey((key) => key + 1)}>
                  <RefreshCw size={14} /> Retry
                </button>
              </div>
            )}
            <div className="table-meta">
              <span>
                {loading ? (
                  'Loading records…'
                ) : (
                  <>
                    <strong>{patients.length}</strong> {patients.length === 1 ? 'patient' : 'patients'} found
                  </>
                )}
              </span>
              <label className="sort-control">
                <span className="sr-only">Sort patients</span>
                <select value={sort} onChange={(e) => setSort(e.target.value)} aria-label="Sort patients">
                  {sortOptions.map(([value, label]) => (
                    <option key={value} value={value}>
                      {label}
                    </option>
                  ))}
                </select>
                <ChevronDown size={14} />
              </label>
            </div>
            <div className="patient-table-wrap">
              <table className="patient-table">
                <thead>
                  <tr>
                    <th>PATIENT</th>
                    <th>WARD / DEPARTMENT</th>
                    <th>DOCTOR</th>
                    <th>ADMISSION DATE</th>
                    <th>STATUS</th>
                    <th className="actions-col">ACTIONS</th>
                  </tr>
                </thead>
                <tbody>
                  {!loading &&
                    patients.map((p) => (
                      <tr key={p.id}>
                        <td>
                          <div className="patient-cell">
                            <div className="patient-avatar">{initials(p.name)}</div>
                            <div>
                              <strong>{p.name}</strong>
                              <span>
                                {p.age} years <i>·</i> {p.gender}
                              </span>
                            </div>
                          </div>
                        </td>
                        <td>
                          <strong className="ward-name">{p.ward}</strong>
                          <span className="sub-cell">{p.department}</span>
                        </td>
                        <td>
                          <div className="doctor-cell">
                            <span className="doctor-icon">
                              <Stethoscope size={14} />
                            </span>
                            {p.doctor}
                          </div>
                        </td>
                        <td className="date-cell">{dateLabel(p.admission_date)}</td>
                        <td>
                          <span className={`status-pill ${p.status.toLowerCase()}`}>
                            <i />
                            {p.status}
                          </span>
                        </td>
                        <td>
                          <div className="row-actions">
                            <button title="Edit patient" onClick={() => setModalPatient(p)}>
                              Edit
                            </button>
                            {p.status === 'Admitted' && (
                              <button
                                className="discharge-action"
                                title="Mark as discharged"
                                onClick={() => discharge(p)}
                              >
                                Discharge
                              </button>
                            )}
                            <button className="delete-action" title="Delete patient" onClick={() => setDeletePatient(p)}>
                              Delete
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  {loading && (
                    <tr>
                      <td colSpan="6">
                        <div className="loading-state">
                          <span className="loader" /> Loading patient records…
                        </div>
                      </td>
                    </tr>
                  )}
                  {!loading && !error && patients.length === 0 && (
                    <tr>
                      <td colSpan="6">
                        <div className="empty-state">
                          <div className="empty-icon">
                            <Users size={22} />
                          </div>
                          <strong>No patients found</strong>
                          <span>
                            {activeFilters ? 'Try adjusting your search or filters.' : 'Start by admitting your first patient.'}
                          </span>
                          {activeFilters ? (
                            <button
                              className="btn btn-light"
                              onClick={() => setFilters({ search: '', ward: '', department: '', doctor: '', status: '' })}
                            >
                              Clear filters
                            </button>
                          ) : (
                            <button className="btn btn-primary" onClick={() => setModalPatient(null)}>
                              <Plus size={15} /> Admit patient
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
            <div className="table-footer">
              <span>Patient information is stored securely in the connected database.</span>
              <span>Showing {patients.length} records</span>
            </div>
          </section>
          <footer className="page-footer">
            Careflow <span>·</span> Patient Admission Management <span>·</span> Built for better care coordination
          </footer>
        </div>
      </main>
      {modalPatient !== undefined && (
        <PatientModal
          patient={modalPatient}
          options={options}
          onClose={() => setModalPatient(undefined)}
          onSave={savePatient}
        />
      )}
      {deletePatient && (
        <div className="overlay" onMouseDown={(e) => e.target === e.currentTarget && setDeletePatient(null)}>
          <section className="confirm-modal" role="dialog" aria-modal="true">
            <div className="confirm-icon">
              <AlertCircle size={22} />
            </div>
            <h2>Delete patient record?</h2>
            <p>
              This will permanently delete <strong>{deletePatient.name}</strong> from{' '}
              <strong>{deletePatient.ward}</strong>. This action cannot be undone.
            </p>
            <div className="modal-actions">
              <button className="btn btn-light" onClick={() => setDeletePatient(null)}>
                Cancel
              </button>
              <button className="btn btn-danger" onClick={removePatient}>
                Delete record
              </button>
            </div>
          </section>
        </div>
      )}
      {toast && (
        <div className="toast">
          <Check size={17} />
          {toast}
        </div>
      )}
    </div>
  );
}

function Stat({ icon, label, value, helper, tone, active, onClick }) {
  return (
    <button
      type="button"
      className={`stat-card interactive ${active ? `active ${tone}` : ''}`}
      onClick={onClick}
      aria-pressed={active}
    >
      <div className={`stat-icon ${tone}`}>{icon}</div>
      <div className="stat-copy">
        <span>{label}</span>
        <strong>{value}</strong>
        <small>{helper}</small>
      </div>
      <div className="stat-trend">
        <ArrowUpRight size={16} />
      </div>
    </button>
  );
}
