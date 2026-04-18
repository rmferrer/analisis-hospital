import { useState } from "react";
import { Dropzone } from "./components/Dropzone";
import { Summary } from "./components/Summary";
import { Tabs } from "./components/Tabs";
import { Desglose } from "./components/Desglose";
import { ChargesByDate } from "./components/ChargesByDate";
import { ChargesByItem } from "./components/ChargesByItem";
import { uploadPdf } from "./api";
import "./App.css";

const TABS = [
  { id: "analisis", label: "Análisis" },
  { id: "desglose", label: "Desglose" },
];

export default function App() {
  const [result, setResult] = useState(null);
  const [fileName, setFileName] = useState("");
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [tab, setTab] = useState("analisis");

  async function handleFile(file) {
    setError("");
    setUploading(true);
    setFileName(file.name);
    try {
      const data = await uploadPdf(file);
      setResult(data);
      setTab("analisis");
    } catch (e) {
      const msg = e?.response?.data?.detail ?? e?.message ?? "Error desconocido";
      setError(msg);
      setResult(null);
    } finally {
      setUploading(false);
    }
  }

  function reset() {
    setResult(null);
    setFileName("");
    setError("");
  }

  return (
    <div className="app">
      <header className="app-header">
        <h1>Analizador de Estados de Cuenta</h1>
        <p className="tagline">Hospital Ángeles · análisis de cargos</p>
      </header>

      <div className="demo-banner">
        <strong>Demo público.</strong> No subas datos reales de pacientes. El
        PDF se procesa en memoria y se descarta al terminar la sesión; no
        guardamos nada.
      </div>

      {!result && (
        <Dropzone onFile={handleFile} disabled={uploading} uploading={uploading} />
      )}

      {error && <div className="error-banner">{error}</div>}

      {result && (
        <>
          <Summary
            totalCargos={result.total_cargos}
            totalImporte={result.total_importe}
            saldoFinal={result.saldo_final}
            fileName={fileName}
            onReset={reset}
          />
          <Tabs tabs={TABS} active={tab} onChange={setTab} />
          {tab === "analisis" && (
            <>
              <ChargesByDate data={result.por_fecha} />
              <ChargesByItem data={result.por_insumo} />
            </>
          )}
          {tab === "desglose" && <Desglose cargos={result.cargos} />}
        </>
      )}
    </div>
  );
}
