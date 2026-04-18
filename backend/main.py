"""API del analizador de estados de cuenta del Hospital Ángeles.

Recibe un PDF, extrae los cargos con `pdf_extractor` y devuelve tanto el
detalle como las agregaciones listas para graficar.
"""
from __future__ import annotations

import tempfile
from collections import defaultdict
from pathlib import Path

from fastapi import APIRouter, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.gzip import GZipMiddleware

from pdf_extractor import Cargo, extract_cargos

app = FastAPI(title="Analizador de Estados de Cuenta — Hospital Ángeles")

# Comprime respuestas > 1 KB. El JSON de 1253 cargos (~350 KB) baja a
# ~55 KB gzip — red más rápida y menos presión de memoria en el buffer.
app.add_middleware(GZipMiddleware, minimum_size=1024)

# En producción (Vercel) frontend y API comparten dominio, por lo que no
# hace falta CORS. En desarrollo local, Vite proxy-ea /api hacia este server
# (ver frontend/vite.config.js), así que tampoco se necesita.
router = APIRouter(prefix="/api")


def _aggregate_by_fecha(cargos: list[Cargo]) -> list[dict]:
    """Suma de importes por fecha, en orden cronológico (DD.MM.YYYY)."""
    totales: dict[str, float] = defaultdict(float)
    conteos: dict[str, int] = defaultdict(int)
    for c in cargos:
        totales[c.fecha] += c.importe
        conteos[c.fecha] += 1

    def _key(fecha: str) -> tuple[int, int, int]:
        d, m, y = fecha.split(".")
        return (int(y), int(m), int(d))

    return [
        {
            "fecha": f,
            "importe": round(totales[f], 2),
            "cargos": conteos[f],
        }
        for f in sorted(totales, key=_key)
    ]


def _aggregate_by_insumo(cargos: list[Cargo]) -> list[dict]:
    """Suma de importes por insumo (código+descripción), ordenada descendente."""
    totales: dict[tuple[str, str], float] = defaultdict(float)
    conteos: dict[tuple[str, str], int] = defaultdict(int)
    for c in cargos:
        key = (c.codigo, c.descripcion)
        totales[key] += c.importe
        conteos[key] += 1

    rows = [
        {
            "codigo": codigo,
            "descripcion": desc,
            "importe": round(totales[(codigo, desc)], 2),
            "cargos": conteos[(codigo, desc)],
        }
        for (codigo, desc) in totales
    ]
    rows.sort(key=lambda r: r["importe"], reverse=True)
    return rows


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.post("/upload")
async def upload(file: UploadFile = File(...)) -> dict:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Sólo se aceptan archivos PDF.")

    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="El archivo está vacío.")

    # pdfplumber necesita una ruta; escribe el PDF a un temporal.
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(contents)
        tmp_path = Path(tmp.name)

    try:
        cargos = extract_cargos(tmp_path)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=422,
            detail=f"No se pudo procesar el PDF: {exc}",
        ) from exc
    finally:
        tmp_path.unlink(missing_ok=True)

    if not cargos:
        raise HTTPException(
            status_code=422,
            detail="No se encontraron cargos en el PDF. ¿Es un estado de cuenta del Hospital Ángeles?",
        )

    total_importe = round(sum(c.importe for c in cargos), 2)

    return {
        "total_cargos": len(cargos),
        "total_importe": total_importe,
        "saldo_final": cargos[-1].saldo,
        "cargos": [c.to_dict() for c in cargos],
        "por_fecha": _aggregate_by_fecha(cargos),
        "por_insumo": _aggregate_by_insumo(cargos),
    }


app.include_router(router)
