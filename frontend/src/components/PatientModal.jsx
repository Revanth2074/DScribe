import { useEffect, useState } from 'react';
import { X } from 'lucide-react';

const todayIst = () => new Date().toLocaleDateString('en-CA', { timeZone: 'Asia/Kolkata' });
const createEmptyForm = () => ({
  name: '',
  age: '',
  gender: '',
  ward: '',
  department: '',
  doctor: '',
  admission_date: todayIst(),
});

export default function PatientModal({ patient, options, onClose, onSave }) {
  const [form, setForm] = useState(createEmptyForm);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setError('');
    setForm(patient ? { ...patient, age: String(patient.age) } : createEmptyForm());
  }, [patient]);

  const update = (key, value) => setForm((old) => ({ ...old, [key]: value }));

  async function submit(event) {
    event.preventDefault();
    setError('');
    const trimmedName = form.name.trim();
    const rawAge = String(form.age).trim();
    const ageValue = rawAge === '' ? NaN : Number(rawAge);
    const payload = { ...form, name: trimmedName, age: ageValue };

    if (!/^[A-Za-z]+(?:\s+[A-Za-z]+)*$/.test(trimmedName)) {
      return setError('Name must contain letters and spaces only.');
    }
    if (!Number.isInteger(payload.age) || payload.age < 0 || payload.age > 120) {
      return setError('Age must be a whole number between 0 and 120.');
    }
    for (const key of ['gender', 'ward', 'department', 'doctor', 'admission_date']) {
      if (!payload[key]) return setError(`Please select or enter ${key.replace('_', ' ')}.`);
    }
    if (payload.admission_date > todayIst()) {
      return setError('Admission date cannot be in the future.');
    }

    setSaving(true);
    try {
      await onSave(payload);
    } catch (e) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  }

  const fields = [
    ['gender', 'Gender', options.genders],
    ['ward', 'Ward', options.wards],
    ['department', 'Department', options.departments],
    ['doctor', 'Doctor', options.doctors],
  ];

  return (
    <div className="overlay" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <section className="modal" role="dialog" aria-modal="true" aria-labelledby="modal-title">
        <div className="modal-head">
          <div>
            <span className="eyebrow">PATIENT RECORD</span>
            <h2 id="modal-title">{patient ? 'Edit patient' : 'Admit a patient'}</h2>
            <p>Enter the patient&apos;s admission details below.</p>
          </div>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="Close">
            <X size={19} />
          </button>
        </div>
        <form onSubmit={submit}>
          <div className="form-grid">
            <label className="field full">
              Patient name
              <input
                autoFocus
                value={form.name}
                onChange={(e) => update('name', e.target.value)}
                placeholder="e.g. Aarav Sharma"
                maxLength="120"
                required
                pattern="\s*[A-Za-z]+(\s+[A-Za-z]+)*\s*"
                title="Use letters and spaces only."
              />
            </label>
            <label className="field">
              Age
              <input
                type="number"
                min="0"
                max="120"
                step="1"
                value={form.age}
                onChange={(e) => update('age', e.target.value)}
                placeholder="Age in years"
                required
              />
            </label>
            <label className="field">
              Admission date
              <input
                type="date"
                max={todayIst()}
                value={form.admission_date}
                required
                onChange={(e) => update('admission_date', e.target.value)}
              />
            </label>
            {fields.map(([key, label, values]) => (
              <label className="field" key={key}>
                {label}
                <select value={form[key]} required onChange={(e) => update(key, e.target.value)}>
                  <option value="">Select {label.toLowerCase()}</option>
                  {(values || []).map((v) => (
                    <option key={v}>{v}</option>
                  ))}
                </select>
              </label>
            ))}
          </div>
          {error && (
            <div className="form-error" role="alert">
              {error}
            </div>
          )}
          <div className="modal-actions">
            <button type="button" className="btn btn-light" onClick={onClose}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={saving}>
              {saving ? 'Saving…' : patient ? 'Save changes' : 'Admit patient'}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}
