import { useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { formatMoney } from "../utils/format";

const TOP_CHOICES = [10, 20, 50];

export function ChargesByItem({ data }) {
  const [top, setTop] = useState(20);
  const [query, setQuery] = useState("");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return data;
    return data.filter(
      (d) =>
        d.descripcion.toLowerCase().includes(q) ||
        d.codigo.toLowerCase().includes(q),
    );
  }, [data, query]);

  const chartData = filtered.slice(0, top).map((d) => ({
    label: d.descripcion.length > 40 ? d.descripcion.slice(0, 37) + "…" : d.descripcion,
    importe: d.importe,
    codigo: d.codigo,
    descripcion: d.descripcion,
    cargos: d.cargos,
  }));

  return (
    <section className="panel">
      <header>
        <h2>Cargos acumulados por insumo</h2>
        <p className="sub">
          Suma de importes agrupados por (código + descripción). Los más caros primero.
        </p>
      </header>

      <div className="controls">
        <label>
          Top
          <select value={top} onChange={(e) => setTop(Number(e.target.value))}>
            {TOP_CHOICES.map((n) => (
              <option key={n} value={n}>
                {n}
              </option>
            ))}
          </select>
        </label>
        <input
          className="search"
          placeholder="Buscar por código o descripción…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </div>

      <div className="chart">
        <ResponsiveContainer width="100%" height={Math.max(320, chartData.length * 26)}>
          <BarChart
            data={chartData}
            layout="vertical"
            margin={{ top: 8, right: 24, left: 180, bottom: 8 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
            <XAxis
              type="number"
              tick={{ fill: "#475569", fontSize: 12 }}
              tickFormatter={(v) => (v >= 1000 ? `${(v / 1000).toFixed(0)}k` : v)}
            />
            <YAxis
              type="category"
              dataKey="label"
              tick={{ fill: "#475569", fontSize: 12 }}
              width={180}
            />
            <Tooltip
              formatter={(v) => formatMoney(v)}
              labelFormatter={(_, payload) =>
                payload?.[0]?.payload
                  ? `${payload[0].payload.codigo} — ${payload[0].payload.descripcion}`
                  : ""
              }
              contentStyle={{ borderRadius: 8 }}
            />
            <Bar dataKey="importe" fill="#10b981" radius={[0, 4, 4, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <table className="data-table">
        <thead>
          <tr>
            <th>Código</th>
            <th>Descripción</th>
            <th className="num">Cargos</th>
            <th className="num">Importe</th>
          </tr>
        </thead>
        <tbody>
          {filtered.slice(0, top).map((d) => (
            <tr key={`${d.codigo}|${d.descripcion}`}>
              <td className="mono">{d.codigo}</td>
              <td>{d.descripcion}</td>
              <td className="num">{d.cargos}</td>
              <td className="num">{formatMoney(d.importe)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
