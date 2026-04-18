"""Extractor para estados de cuenta del Hospital Ángeles (PDF digital).

Lee el PDF, localiza la tabla "Desglose de Cargos" y devuelve una lista de
diccionarios con las 11 columnas requeridas:

    Fecha, Código, Descripción, Cant, Precio Part., Desc (%),
    Precio Cargo, I.V.A., Importe, Saldo, Hora, Usuario

El parser se basa en posiciones-x de caracteres. Los PDFs del hospital
colocan los valores con alineación fija por columna, pero la extracción de
texto plano mezcla los campos (ej. fecha pegada al código). Para evitar
ambigüedad, agrupamos los `chars` por renglón (y) y asignamos cada
carácter a su columna según el rango-x definido por los encabezados.
"""
from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable

import pdfplumber


# Nombres canónicos (exactamente los requeridos por el usuario).
COLUMN_NAMES = [
    "Fecha",
    "Código",
    "Descripción",
    "Cant",
    "Precio Part.",
    "Desc (%)",
    "Precio Cargo",
    "I.V.A.",
    "Importe",
    "Saldo",
    "Hora",
    "Usuario",
]

# Posiciones de referencia (x) derivadas empíricamente de varias filas reales
# del PDF del Hospital Ángeles. Ver explore.py values.
#
# Estrategia: las columnas numéricas están alineadas a la DERECHA y su tamaño
# varía mucho (p.ej. Saldo puede ser "772.63" o "148,489.00"), por lo que usar
# el inicio-x del encabezado como frontera es poco robusto. En su lugar,
# partimos el renglón en "campos" por huecos entre caracteres y asignamos cada
# campo a la columna cuya referencia quede más cerca del borde relevante:
#   * Fecha/Código/Descripción/Hora/Usuario: alineados a la IZQUIERDA → usa x0.
#   * Cant/Precio Part./Desc(%)/Precio Cargo/I.V.A./Importe/Saldo: DERECHA → usa x1.
# (columna, x_ref, tolerancia) — tolerancia grande en Hora/Usuario porque el
# valor puede ser corto (ej. usuario 'DDIC' arranca en x≈798, no en 785).
LEFT_ALIGNED_X: list[tuple[str, float, float]] = [
    ("Descripción", 121.0, 6.0),
    ("Hora", 744.0, 5.0),
    ("Usuario", 785.0, 20.0),
]
RIGHT_ALIGNED_X1: list[tuple[str, float, float]] = [
    ("Cant", 373.0, 8.0),
    ("Precio Part.", 438.0, 8.0),
    ("Desc (%)", 495.0, 8.0),
    ("Precio Cargo", 558.0, 8.0),
    ("I.V.A.", 617.0, 8.0),
    ("Importe", 679.0, 8.0),
    ("Saldo", 740.0, 8.0),
]
# Umbral (en pts) para considerar que dos caracteres consecutivos pertenecen
# a campos distintos. El ancho de un espacio es ~2.5 pts; un hueco > 2.5
# señala cambio de campo. Fecha y Código quedan pegados (gap ~1.15), por eso
# se separan aparte con lógica específica de longitud de fecha.
FIELD_GAP = 2.5

DATE_RE = re.compile(r"^\d{2}\.\d{2}\.\d{4}$")
TIME_RE = re.compile(r"^\d{2}:\d{2}$")
Y_TOLERANCE = 1.5  # pts: agrupar caracteres del mismo renglón


# __slots__ ahorra ~40% RAM vs __dict__ por objeto (1253 cargos × ahorro
# suma varios MB). No uso `@dataclass(slots=True)` porque Python 3.9 no lo
# soporta (Render corre 3.11, pero mantengo compatibilidad con entornos 3.9).
@dataclass
class Cargo:
    """Un renglón del desglose de cargos."""

    __slots__ = (
        "fecha", "codigo", "descripcion", "cant", "precio_part",
        "desc_pct", "precio_cargo", "iva", "importe", "saldo",
        "hora", "usuario",
    )

    fecha: str
    codigo: str
    descripcion: str
    cant: int
    precio_part: float
    desc_pct: float
    precio_cargo: float
    iva: float
    importe: float
    saldo: float
    hora: str
    usuario: str

    def to_dict(self) -> dict:
        return {
            "Fecha": self.fecha,
            "Código": self.codigo,
            "Descripción": self.descripcion,
            "Cant": self.cant,
            "Precio Part.": self.precio_part,
            "Desc (%)": self.desc_pct,
            "Precio Cargo": self.precio_cargo,
            "I.V.A.": self.iva,
            "Importe": self.importe,
            "Saldo": self.saldo,
            "Hora": self.hora,
            "Usuario": self.usuario,
        }


def _group_chars_by_row(chars: Iterable[dict], y_tolerance: float = Y_TOLERANCE) -> list[list[dict]]:
    """Agrupa chars por renglón (top-y) y los ordena de izquierda a derecha."""
    rows: dict[float, list[dict]] = defaultdict(list)
    for c in chars:
        key = round(c["top"] / y_tolerance) * y_tolerance
        rows[key].append(c)
    return [sorted(rows[y], key=lambda c: c["x0"]) for y in sorted(rows)]


def _split_fields(row: list[dict], gap: float = FIELD_GAP) -> list[tuple[float, float, str]]:
    """Parte el renglón en (x0, x1, texto) separando por huecos horizontales."""
    fields: list[tuple[float, float, str]] = []
    cur_text = ""
    cur_x0 = cur_x1 = 0.0
    for c in row:
        if not cur_text:
            cur_text, cur_x0, cur_x1 = c["text"], c["x0"], c["x1"]
            continue
        if c["x0"] - cur_x1 > gap:
            fields.append((cur_x0, cur_x1, cur_text))
            cur_text, cur_x0, cur_x1 = c["text"], c["x0"], c["x1"]
        else:
            # Inserta espacio si hay hueco menor pero notable (texto con espacios).
            if c["x0"] - cur_x1 > 1.2:
                cur_text += " "
            cur_text += c["text"]
            cur_x1 = c["x1"]
    if cur_text:
        fields.append((cur_x0, cur_x1, cur_text))
    return [piece for f in fields for piece in _split_concatenated_values(f)]


# Patrones de valores esperados en las columnas numéricas + Hora. El orden
# importa: decimales con coma (miles) primero para que no los "coma" \d+.
_VALUE_PATTERN = re.compile(
    r"(?:\d{1,3}(?:,\d{3})+\.\d{2})"  # 1,234,567.89
    r"|(?:\d+\.\d{2})"                  # 123.45
    r"|(?:\d{2}:\d{2})"                 # HH:MM
)


def _split_concatenated_values(
    field: tuple[float, float, str],
) -> list[tuple[float, float, str]]:
    """Re-parte un campo que concatena varios valores sin huecos.

    Sucede cuando Saldo es grande (7 cifras) y se pega con Hora, o cuando
    Importe + Saldo + Hora se unen. Usa regex para detectar los patrones
    esperados (decimales, HH:MM) y estima la posición x1 de cada pieza de
    forma proporcional al número de caracteres.
    """
    x0, x1, text = field
    matches = list(_VALUE_PATTERN.finditer(text))
    # Si sólo hay un valor (o ninguno), regresa el campo tal cual.
    if len(matches) < 2:
        return [field]
    total = len(text)
    if total == 0 or x1 <= x0:
        return [field]
    width_per_char = (x1 - x0) / total
    pieces: list[tuple[float, float, str]] = []
    for m in matches:
        piece_x0 = x0 + m.start() * width_per_char
        piece_x1 = x0 + m.end() * width_per_char
        pieces.append((piece_x0, piece_x1, m.group()))
    return pieces


def _row_to_columns(row: list[dict]) -> dict[str, str]:
    """Asigna cada campo del renglón a su columna.

    Combina dos señales:
      * Para campos izquierda-alineados (Descripción, Hora, Usuario): x0 cerca
        de la referencia del encabezado.
      * Para campos derecha-alineados (numéricos): x1 cerca de la referencia.
      * Fecha y Código vienen pegados en un solo campo (sin hueco): se
        separan por longitud fija (10 chars de fecha).
    """
    fields = _split_fields(row)
    result: dict[str, str] = {}
    for x0, x1, text in fields:
        # Caso especial: primer campo del renglón con fecha+código pegados.
        if x0 < 20.0 and len(text) >= 10 and DATE_RE.match(text[:10]):
            result["Fecha"] = text[:10]
            codigo = text[10:].strip()
            if codigo:
                result["Código"] = codigo
            continue
        left_match = _nearest_column(LEFT_ALIGNED_X, x0)
        right_match = _nearest_column(RIGHT_ALIGNED_X1, x1)
        # Caso especial: un solo campo empata con columna izquierda Y derecha
        # (p.ej. Descripción muy larga que pega con Cant sin dejar hueco). Se
        # separa el número final y se asignan por separado.
        if left_match and right_match:
            split = _split_left_right(text)
            if split is not None:
                left_text, right_text = split
                if left_text:
                    result[left_match[0]] = left_text
                if right_text:
                    result[right_match[0]] = right_text
                continue
            # Si no se pudo separar, gana la distancia más chica.
            best = left_match[0] if left_match[1] < right_match[1] else right_match[0]
            result[best] = text
        elif left_match:
            result[left_match[0]] = text
        elif right_match:
            result[right_match[0]] = text
    return result


def _nearest_column(
    refs: list[tuple[str, float, float]], x: float
) -> tuple[str, float] | None:
    """Devuelve (columna, distancia) de la referencia más cercana con tolerancia por columna."""
    best: tuple[str, float] | None = None
    for name, ref, tol in refs:
        d = abs(x - ref)
        if d <= tol and (best is None or d < best[1]):
            best = (name, d)
    return best


_TRAILING_NUMBER_RE = re.compile(r"^(.*?\S)\s+(\d[\d,]*(?:\.\d+)?)\s*$")


def _split_left_right(text: str) -> tuple[str, str] | None:
    """Separa texto + número trailing (ej. 'DESCRIPCIÓN ... 1' → ('DESCRIPCIÓN ...', '1'))."""
    m = _TRAILING_NUMBER_RE.match(text)
    if not m:
        return None
    return m.group(1).strip(), m.group(2).strip()


def _parse_number(raw: str) -> float:
    """Convierte '1,555.50' → 1555.50, tolera vacío."""
    s = raw.replace(",", "").strip()
    if not s:
        return 0.0
    return float(s)


def _parse_int(raw: str) -> int:
    s = raw.replace(",", "").strip()
    if not s:
        return 0
    return int(s)


def _is_data_row(cols: dict[str, str]) -> bool:
    """Es renglón de datos si hay fecha DD.MM.YYYY, código no vacío y hora HH:MM."""
    fecha = cols.get("Fecha", "").strip()
    codigo = cols.get("Código", "").strip()
    hora = cols.get("Hora", "").strip()
    if not DATE_RE.match(fecha):
        return False
    if not codigo:
        return False
    if not TIME_RE.match(hora):
        return False
    return True


def _cargo_from_cols(cols: dict[str, str]) -> Cargo:
    return Cargo(
        fecha=cols.get("Fecha", "").strip(),
        codigo=cols.get("Código", "").strip(),
        descripcion=cols.get("Descripción", "").strip(),
        cant=_parse_int(cols.get("Cant", "")),
        precio_part=_parse_number(cols.get("Precio Part.", "")),
        desc_pct=_parse_number(cols.get("Desc (%)", "")),
        precio_cargo=_parse_number(cols.get("Precio Cargo", "")),
        iva=_parse_number(cols.get("I.V.A.", "")),
        importe=_parse_number(cols.get("Importe", "")),
        saldo=_parse_number(cols.get("Saldo", "")),
        hora=cols.get("Hora", "").strip(),
        usuario=cols.get("Usuario", "").strip(),
    )


def extract_cargos(pdf_path: str | Path) -> list[Cargo]:
    """Extrae todos los cargos del desglose del estado de cuenta.

    Llamamos `page.flush_cache()` tras cada página para liberar los chars
    parseados (pdfplumber los cachea agresivamente). Sin esto, en plataformas
    con poca RAM (p.ej. Render free 512 MB) el acumulado de 43 páginas
    dispara OOM.
    """
    pdf_path = Path(pdf_path)
    cargos: list[Cargo] = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            rows = _group_chars_by_row(page.chars)
            for row in rows:
                cols = _row_to_columns(row)
                if _is_data_row(cols):
                    cargos.append(_cargo_from_cols(cols))
            page.flush_cache()
    return cargos


def extract_cargos_as_dicts(pdf_path: str | Path) -> list[dict]:
    """Versión que devuelve dicts con las claves exactas pedidas por el usuario."""
    return [c.to_dict() for c in extract_cargos(pdf_path)]
