"""Configuración de pytest: añade el directorio backend/ al sys.path.

Permite que las pruebas hagan `from pdf_extractor import ...` sin instalar
el módulo como paquete.
"""
from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
