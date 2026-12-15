import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { BarChart3, ChevronDown } from 'lucide-react';
import DepartmentChart from './DepartmentChart';
import WardChart from './WardChart';

const shortDate = (iso) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' });

export default function Analytics({ analytics, expanded, onToggle }) {
  if (!analytics) return null;

  const daily = (analytics.daily_admissions || []).map((item) => ({
    ...item,
    label: shortDate(item.date),
  }));

  return (
    <section className="panel analytics-panel">
      <div className="panel-head analytics-head">
        <div>
          <h2>Hospital analytics</h2>
          <p>Hospital-wide admission trends, department distribution, and active ward counts.</p>
        </div>
        <button
          type="button"
          className="btn btn-light refresh-btn"
          onClick={onToggle}
          aria-expanded={expanded}
        >
          <BarChart3 size={15} /> {expanded ? 'Hide charts' : 'Show charts'}{' '}
          <ChevronDown size={14} className={expanded ? 'rotated' : ''} />
        </button>
      </div>
      {expanded && (
        <div className="analytics-grid">
          <div className="chart-card">
            <div className="chart-head">
              <h3>Admissions trend</h3>
              <span>Last 14 days</span>
            </div>
            <div className="chart-box">
              <ResponsiveContainer width="100%" height={220}>
                <AreaChart data={daily} margin={{ top: 8, right: 12, left: -16, bottom: 4 }}>
                  <defs>
                    <linearGradient id="admissionsFill" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#8264cb" stopOpacity={0.28} />
                      <stop offset="95%" stopColor="#8264cb" stopOpacity={0.02} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#eef2f7" vertical={false} />
                  <XAxis
                    dataKey="label"
                    tick={{ fontSize: 11, fill: '#7d8c9e' }}
                    axisLine={false}
                    tickLine={false}
                    interval="preserveStartEnd"
                  />
                  <YAxis
                    allowDecimals={false}
                    tick={{ fontSize: 11, fill: '#7d8c9e' }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <Tooltip
                    contentStyle={{ borderRadius: 8, border: '1px solid #dfe6ef', fontSize: 12 }}
                    formatter={(value) => [`${value} admissions`, 'Admissions']}
                  />
                  <Area
                    type="monotone"
                    dataKey="count"
                    stroke="#8264cb"
                    strokeWidth={2.2}
                    fill="url(#admissionsFill)"
                    isAnimationActive={false}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
          <DepartmentChart data={analytics.by_department} />
          <WardChart data={analytics.by_ward} />
        </div>
      )}
    </section>
  );
}
