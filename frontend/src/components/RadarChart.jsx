import React from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer
} from 'recharts';

export default function RadarChart({ componentScores = {} }) {
  const data = [
    {
      subject: 'ANC 4+ Visits',
      District: componentScores.delivery_anc_4_or_more_visits_pct ?? 50,
      StateAverage: 72.0
    },
    {
      subject: 'Inst. Deliveries',
      District: componentScores.delivery_institutional_deliveries_pct ?? 50,
      StateAverage: 81.0
    },
    {
      subject: 'Immunization',
      District: componentScores.delivery_full_immunization_pct ?? 50,
      StateAverage: 78.0
    },
    {
      subject: 'Subcenter Cap',
      District: componentScores.scaled_infra_sub_center_count ?? 50,
      StateAverage: 50.0
    },
    {
      subject: 'PHC Cap',
      District: componentScores.scaled_infra_phc_count ?? 50,
      StateAverage: 50.0
    },
    {
      subject: 'CHC Cap',
      District: componentScores.scaled_infra_chc_count ?? 50,
      StateAverage: 50.0
    },
    {
      subject: 'Public Beds',
      District: componentScores.scaled_infra_public_bed_count ?? 50,
      StateAverage: 50.0
    },
    {
      subject: 'PHC Doctors',
      District: componentScores.scaled_infra_doctor_phc_count ?? 50,
      StateAverage: 50.0
    },
    {
      subject: 'CHC Specialists',
      District: componentScores.scaled_infra_specialist_chc_count ?? 50,
      StateAverage: 50.0
    }
  ];

  return (
    <div style={{ width: '100%', height: '100%', minHeight: '380px' }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={data}
          layout="y"
          margin={{ top: 10, right: 20, left: 10, bottom: 5 }}
        >
          <CartesianGrid strokeDasharray="3 3" horizontal={true} vertical={false} stroke="var(--border-color)" />
          <XAxis 
            type="number" 
            domain={[0, 100]} 
            stroke="var(--text-secondary)"
            fontSize={11}
            tickLine={false}
          />
          <YAxis 
            dataKey="subject" 
            type="category" 
            stroke="var(--text-secondary)"
            fontSize={11}
            width={110}
            tickLine={false}
          />
          <Tooltip 
            contentStyle={{ 
              backgroundColor: 'var(--bg-secondary)', 
              borderColor: 'var(--border-color)', 
              borderRadius: '8px', 
              color: 'var(--text-primary)',
              fontSize: '12px'
            }} 
          />
          <Legend 
            verticalAlign="top" 
            height={36} 
            wrapperStyle={{ fontSize: 12, fontWeight: 500 }} 
          />
          <Bar 
            dataKey="District" 
            fill="var(--primary)" 
            radius={[0, 4, 4, 0]} 
            barSize={10}
          />
          <Bar 
            dataKey="StateAverage" 
            name="State Average Baseline"
            fill="var(--slate-400)" 
            radius={[0, 4, 4, 0]} 
            barSize={10}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
