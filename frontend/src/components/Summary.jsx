import { formatMoney } from "../utils/format";

export function Summary({ totalCargos, totalImporte, saldoFinal, fileName, onReset }) {
  return (
    <section className="summary">
      <div>
        <p className="summary-label">Archivo analizado</p>
        <p className="summary-file">{fileName}</p>
      </div>
      <div className="summary-kpis">
        <div>
          <p className="summary-label">Cargos</p>
          <p className="summary-value">{totalCargos}</p>
        </div>
        <div>
          <p className="summary-label">Importe total</p>
          <p className="summary-value">{formatMoney(totalImporte)}</p>
        </div>
        <div>
          <p className="summary-label">Saldo final</p>
          <p className="summary-value">{formatMoney(saldoFinal)}</p>
        </div>
      </div>
      <button className="reset" onClick={onReset}>
        Analizar otro PDF
      </button>
    </section>
  );
}
