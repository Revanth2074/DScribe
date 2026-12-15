import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

export default function DepartmentChart({ data = [] }) {
  return (
    <div className="chart-card">
      <div className="chart-head">
        <h3>Patients by department</h3>
        <span>Currently admitted</span>
      </div>
      {data.length === 0 ? (
        <div className="chart-empty">No admitted patients across departments.</div>
      ) : (
        <div className="chart-box">
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={data} layout="vertical" margin={{ top: 4, right: 16, left: 4, bottom: 4 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#eef2f7" horizontal={false} />
              <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11, fill: '#7d8c9e' }} axisLine={false} tickLine={false} />
              <YAxis
                type="category"
                dataKey="department"
                width={126}
                interval={0}
                tick={{ fontSize: 12, fill: '#3f5067' }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip
                cursor={{ fill: '#f4f8fd' }}
                contentStyle={{ borderRadius: 8, border: '1px solid #dfe6ef', fontSize: 12 }}
                formatter={(value) => [`${value} admitted`, 'Patients']}
              />
              <Bar dataKey="count" fill="#2578c7" radius={[0, 6, 6, 0]} barSize={16} isAnimationActive={false} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}
