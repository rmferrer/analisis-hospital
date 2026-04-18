import {
  BarChart,
  Bar,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { formatMoney, shortDate } from "../utils/format";

export function ChargesByDate({ data }) {
  const chartData = data.map((d) => ({
    fechaCorta: shortDate(d.fecha),
    fecha: d.fecha,
    importe: d.importe,
    cargos: d.cargos,
  }));

  return (
    <section className="panel">
      <header>
        <h2>Cargos acumulados por fecha</h2>
        <p className="sub">Suma de importes agrupados por día del estado de cuenta.</p>
      </header>
      <div className="chart">
        <ResponsiveContainer width="100%" height={320}>
          <BarChart data={chartData} margin={{ top: 8, right: 16, left: 16, bottom: 8 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
            <XAxis dataKey="fechaCorta" tick={{ fill: "#475569", fontSize: 12 }} />
            <YAxis
              tick={{ fill: "#475569", fontSize: 12 }}
              tickFormatter={(v) => (v >= 1000 ? `${(v / 1000).toFixed(0)}k` : v)}
            />
            <Tooltip
              formatter={(v) => formatMoney(v)}
              labelFormatter={(_, payload) => payload?.[0]?.payload?.fecha ?? ""}
              contentStyle={{ borderRadius: 8 }}
            />
            <Bar dataKey="importe" fill="#2563eb" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <table className="data-table">
        <thead>
          <tr>
            <th>Fecha</th>
            <th className="num">Cargos</th>
            <th className="num">Importe</th>
          </tr>
        </thead>
        <tbody>
          {chartData.map((d) => (
            <tr key={d.fecha}>
              <td>{d.fecha}</td>
              <td className="num">{d.cargos}</td>
              <td className="num">{formatMoney(d.importe)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
