"""Pruebas del extractor usando el PDF de muestra del Hospital Ángeles.

El PDF fijo en tests/fixtures/sample_estado_cuenta.pdf es el estado de
cuenta real de JAIME FRANCISCO MORENO RAMOS provisto por el usuario. Las
pruebas validan:
  * número mínimo razonable de filas extraídas,
  * que cada fila tenga los 11 campos con tipos correctos,
  * que los formatos de Fecha/Hora sean válidos,
  * que los valores conocidos del PDF (primer y último renglón) coincidan,
  * que la aritmética básica del estado (Precio Cargo + IVA ≈ Importe)
    se cumpla con tolerancia de centavos.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from pdf_extractor import (
    COLUMN_NAMES,
    Cargo,
    extract_cargos,
    extract_cargos_as_dicts,
)

FIXTURE = Path(__file__).parent / "fixtures" / "sample_estado_cuenta.pdf"

DATE_RE = re.compile(r"^\d{2}\.\d{2}\.\d{4}$")
TIME_RE = re.compile(r"^\d{2}:\d{2}$")


@pytest.fixture(scope="module")
def cargos() -> list[Cargo]:
    return extract_cargos(FIXTURE)


def test_fixture_exists():
    assert FIXTURE.exists(), f"Falta el fixture {FIXTURE}"


def test_extrae_cantidad_razonable_de_cargos(cargos: list[Cargo]):
    # El estado tiene 43 páginas; esperamos al menos varias decenas de filas.
    assert len(cargos) >= 100, f"Se esperaban muchos cargos, se obtuvieron {len(cargos)}"


def test_todas_las_filas_tienen_fecha_valida(cargos: list[Cargo]):
    for c in cargos:
        assert DATE_RE.match(c.fecha), f"Fecha inválida: {c.fecha!r}"


def test_todas_las_filas_tienen_hora_valida(cargos: list[Cargo]):
    for c in cargos:
        assert TIME_RE.match(c.hora), f"Hora inválida: {c.hora!r}"


def test_todas_las_filas_tienen_codigo_no_vacio(cargos: list[Cargo]):
    for c in cargos:
        assert c.codigo.strip(), "Código vacío encontrado"


def test_todas_las_filas_tienen_descripcion_no_vacia(cargos: list[Cargo]):
    for c in cargos:
        assert c.descripcion.strip(), f"Descripción vacía para código {c.codigo}"


def test_todas_las_filas_tienen_usuario_no_vacio(cargos: list[Cargo]):
    for c in cargos:
        assert c.usuario.strip(), f"Usuario vacío para código {c.codigo}"


def test_cant_es_entero_positivo(cargos: list[Cargo]):
    for c in cargos:
        assert isinstance(c.cant, int)
        assert c.cant >= 1, f"Cant inválida: {c.cant} para {c.codigo}"


def test_importes_no_negativos(cargos: list[Cargo]):
    for c in cargos:
        assert c.precio_part >= 0
        assert c.precio_cargo >= 0
        assert c.iva >= 0
        assert c.importe >= 0


def test_aritmetica_precio_cargo_mas_iva_igual_importe(cargos: list[Cargo]):
    """Importe ≈ Precio Cargo + IVA (tolerancia de 1 centavo por redondeo)."""
    for c in cargos:
        esperado = round(c.precio_cargo + c.iva, 2)
        assert abs(esperado - c.importe) <= 0.02, (
            f"Inconsistencia aritmética en {c.codigo}: "
            f"{c.precio_cargo} + {c.iva} = {esperado} ≠ {c.importe}"
        )


def test_saldo_es_monotono_no_decreciente(cargos: list[Cargo]):
    """El saldo acumulado nunca debe disminuir entre renglones consecutivos."""
    prev = 0.0
    for c in cargos:
        assert c.saldo >= prev - 0.01, (
            f"Saldo disminuye en {c.codigo}: anterior={prev}, actual={c.saldo}"
        )
        prev = c.saldo


def test_primer_cargo_coincide_con_pdf(cargos: list[Cargo]):
    """Valida el primer renglón exacto del PDF de muestra."""
    primero = cargos[0]
    assert primero.fecha == "04.08.2025"
    assert primero.codigo == "LAB-700733"
    assert "PERFIL PREOPERATORIO" in primero.descripcion
    assert primero.cant == 1
    assert primero.precio_part == pytest.approx(666.06)
    assert primero.desc_pct == pytest.approx(0.0)
    assert primero.precio_cargo == pytest.approx(666.06)
    assert primero.iva == pytest.approx(106.57)
    assert primero.importe == pytest.approx(772.63)
    assert primero.saldo == pytest.approx(772.63)
    assert primero.hora == "15:51"
    assert primero.usuario == "SOAPUSER"


def test_segundo_cargo_maneja_numeros_con_coma(cargos: list[Cargo]):
    """El segundo renglón tiene '3,061.91' — valida parseo de separador de miles."""
    segundo = cargos[1]
    assert segundo.codigo == "LAB-705303"
    assert segundo.precio_part == pytest.approx(3061.91)
    assert segundo.precio_cargo == pytest.approx(3061.91)
    assert segundo.importe == pytest.approx(3551.82)
    assert segundo.saldo == pytest.approx(4324.45)


def test_to_dict_usa_claves_canonicas(cargos: list[Cargo]):
    d = cargos[0].to_dict()
    for col in COLUMN_NAMES:
        assert col in d, f"Falta la columna {col} en el dict"


def test_extract_cargos_as_dicts_coincide_con_cargos(cargos: list[Cargo]):
    dicts = extract_cargos_as_dicts(FIXTURE)
    assert len(dicts) == len(cargos)
    assert dicts[0] == cargos[0].to_dict()


def test_usuarios_son_alfanumericos_mayusculas(cargos: list[Cargo]):
    """Los usuarios del sistema tienen formato identificador (letras/dígitos, Ñ permitida)."""
    pattern = re.compile(r"^[A-ZÑ0-9]+$")
    for c in cargos:
        assert pattern.match(c.usuario), f"Usuario con formato raro: {c.usuario!r}"
