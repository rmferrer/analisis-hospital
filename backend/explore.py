"""Exploración/depuración del PDF del Hospital Ángeles.

Se usa durante el desarrollo para entender posiciones-x reales de los valores
y ajustar los límites de columna del extractor. No se importa en runtime.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

import pdfplumber

DEFAULT_PDF = Path(__file__).parent / "tests/fixtures/sample_estado_cuenta.pdf"


def group_chars_by_row(chars, y_tolerance: float = 1.5):
    rows: dict[float, list] = defaultdict(list)
    for c in chars:
        rows[round(c["top"] / y_tolerance) * y_tolerance].append(c)
    return [sorted(rows[y], key=lambda c: c["x0"]) for y in sorted(rows)]


def row_text(row) -> str:
    return "".join(c["text"] for c in row)


def is_data_row_text(text: str) -> bool:
    return len(text) > 30 and text[2:3] == "." and text[5:6] == "." and text[:2].isdigit()


def dump_header_positions(pdf_path: Path) -> None:
    """Imprime x0 de cada palabra del encabezado de la tabla."""
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            for row in group_chars_by_row(page.chars):
                text = row_text(row)
                if "Fecha" in text and "Código" in text and "Descripción" in text:
                    words = []
                    cur, cur_x, prev_x1 = "", None, None
                    for c in row:
                        if prev_x1 is None or c["x0"] - prev_x1 > 2.0:
                            if cur:
                                words.append((cur_x, cur))
                            cur, cur_x = c["text"], c["x0"]
                        else:
                            cur += c["text"]
                        prev_x1 = c["x1"]
                    if cur:
                        words.append((cur_x, cur))
                    for x, t in words:
                        print(f"  x={x:7.2f}  '{t}'")
                    return


def dump_value_ranges_on_page(pdf_path: Path, page_num: int, limit: int = 10) -> None:
    """Rangos x de campos en una página específica."""
    with pdfplumber.open(pdf_path) as pdf:
        page = pdf.pages[page_num - 1]
        count = 0
        for row in group_chars_by_row(page.chars):
            text = row_text(row)
            if not is_data_row_text(text):
                continue
            fields: list[tuple[float, float, str]] = []
            cur_text, cur_x0, cur_x1 = "", 0.0, 0.0
            for c in row:
                if not cur_text:
                    cur_text, cur_x0, cur_x1 = c["text"], c["x0"], c["x1"]
                    continue
                if c["x0"] - cur_x1 > 2.5:
                    fields.append((cur_x0, cur_x1, cur_text))
                    cur_text, cur_x0, cur_x1 = c["text"], c["x0"], c["x1"]
                else:
                    cur_text += c["text"]
                    cur_x1 = c["x1"]
            if cur_text:
                fields.append((cur_x0, cur_x1, cur_text))
            print(f"[p{page.page_number}] fields:")
            for x0, x1, t in fields:
                print(f"    x=[{x0:7.2f}..{x1:7.2f}]  '{t}'")
            print()
            count += 1
            if count >= limit:
                return


def dump_value_ranges(pdf_path: Path, sample_rows: int = 40) -> None:
    """Por cada fila de datos, imprime los rangos x0..x1 agrupados por 'campo'.

    Separa un campo cuando el hueco entre chars es > threshold. Útil para
    identificar el span real (no solo el x inicial del encabezado) de cada
    columna y ajustar los límites.
    """
    with pdfplumber.open(pdf_path) as pdf:
        count = 0
        for page in pdf.pages:
            for row in group_chars_by_row(page.chars):
                text = row_text(row)
                if not is_data_row_text(text):
                    continue
                fields: list[tuple[float, float, str]] = []
                cur_text, cur_x0, cur_x1 = "", None, None
                for c in row:
                    if cur_x0 is None:
                        cur_text, cur_x0, cur_x1 = c["text"], c["x0"], c["x1"]
                        continue
                    gap = c["x0"] - cur_x1
                    if gap > 1.5:
                        fields.append((cur_x0, cur_x1, cur_text))
                        cur_text, cur_x0, cur_x1 = c["text"], c["x0"], c["x1"]
                    else:
                        cur_text += c["text"]
                        cur_x1 = c["x1"]
                if cur_text:
                    fields.append((cur_x0, cur_x1, cur_text))
                print(f"[p{page.page_number}] fields:")
                for x0, x1, t in fields:
                    print(f"    x=[{x0:7.2f}..{x1:7.2f}]  '{t}'")
                print()
                count += 1
                if count >= sample_rows:
                    return


def dump_extracted_rows(pdf_path: Path, limit: int = 5) -> None:
    """Imprime las primeras N filas extraídas por el extractor actual."""
    from pdf_extractor import extract_cargos

    cargos = extract_cargos(pdf_path)
    print(f"Total cargos: {len(cargos)}")
    for c in cargos[:limit]:
        print(c)


def dump_row_by_code(pdf_path: Path, codigo: str) -> None:
    """Imprime los campos (x0..x1, texto) del renglón que contiene un código dado."""
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            for row in group_chars_by_row(page.chars):
                text = row_text(row)
                if codigo in text:
                    print(f"[p{page.page_number}] TEXT: {text}")
                    # Imprime fields por gap
                    fields: list[tuple[float, float, str]] = []
                    cur_text, cur_x0, cur_x1 = "", 0.0, 0.0
                    for c in row:
                        if not cur_text:
                            cur_text, cur_x0, cur_x1 = c["text"], c["x0"], c["x1"]
                            continue
                        if c["x0"] - cur_x1 > 2.5:
                            fields.append((cur_x0, cur_x1, cur_text))
                            cur_text, cur_x0, cur_x1 = c["text"], c["x0"], c["x1"]
                        else:
                            cur_text += c["text"]
                            cur_x1 = c["x1"]
                    if cur_text:
                        fields.append((cur_x0, cur_x1, cur_text))
                    print("  FIELDS:")
                    for x0, x1, t in fields:
                        print(f"    x=[{x0:7.2f}..{x1:7.2f}]  '{t}'")
                    print()


def dump_full_page(pdf_path: Path, page_num: int) -> None:
    """Imprime el texto con layout de una página específica."""
    with pdfplumber.open(pdf_path) as pdf:
        page = pdf.pages[page_num - 1]
        print(page.extract_text(layout=True))


def dump_per_page_stats(pdf_path: Path) -> None:
    """Cuenta cuántas filas de datos hay por página y muestra ejemplos."""
    from pdf_extractor import _group_chars_by_row, _row_to_columns, _is_data_row

    with pdfplumber.open(pdf_path) as pdf:
        print(f"Total páginas en el PDF: {len(pdf.pages)}")
        for page in pdf.pages:
            rows = group_chars_by_row(page.chars)
            data_count = 0
            first_date = None
            last_date = None
            for row in rows:
                cols = _row_to_columns(row)
                if _is_data_row(cols):
                    data_count += 1
                    if first_date is None:
                        first_date = cols.get("Fecha")
                    last_date = cols.get("Fecha")
            total_chars = len(page.chars)
            first_text = ""
            if rows:
                first_text = row_text(rows[0])[:80]
            print(
                f"  p{page.page_number:3d}  chars={total_chars:5d}  "
                f"data_rows={data_count:3d}  fechas={first_date}..{last_date}  "
                f"primera_linea={first_text!r}"
            )


def find_problem_rows(pdf_path: Path) -> None:
    """Busca renglones donde alguna columna numérica tenga texto inválido."""
    from pdf_extractor import _group_chars_by_row, _row_to_columns, _is_data_row

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            for row in group_chars_by_row(page.chars):
                cols = _row_to_columns(row)
                if not _is_data_row(cols):
                    continue
                for key in ("Importe", "Saldo", "Precio Part.", "Precio Cargo", "I.V.A."):
                    raw = cols.get(key, "").replace(",", "").strip()
                    if raw and " " in raw:
                        print(f"[p{page.page_number}] Columna '{key}' sospechosa:")
                        for k, v in cols.items():
                            print(f"    {k:15s} = {v!r}")
                        print()
                        break


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "header"
    # Argumento 2 es específico según el comando; pdf_path siempre es el default.
    pdf_path = DEFAULT_PDF
    if cmd == "header":
        dump_header_positions(pdf_path)
    elif cmd == "values":
        dump_value_ranges(pdf_path, sample_rows=10)
    elif cmd == "rows":
        dump_extracted_rows(pdf_path)
    elif cmd == "problems":
        find_problem_rows(pdf_path)
    elif cmd == "code":
        codigo = sys.argv[2]
        dump_row_by_code(pdf_path, codigo)
    elif cmd == "pages":
        dump_per_page_stats(pdf_path)
    elif cmd == "page":
        page_num = int(sys.argv[2])
        dump_full_page(pdf_path, page_num)
    elif cmd == "page-values":
        page_num = int(sys.argv[2])
        dump_value_ranges_on_page(pdf_path, page_num)
    else:
        print(f"Unknown command: {cmd}. Use: header | values | rows | problems | code <codigo> | pages")
        sys.exit(1)
