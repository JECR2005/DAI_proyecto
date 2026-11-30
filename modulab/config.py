"""Configuración única del proyecto: todo lo ajustable vive aquí o en .env."""
from __future__ import annotations

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # python-dotenv es opcional
    load_dotenv = None

RAIZ = Path(__file__).resolve().parent.parent
if load_dotenv:
    load_dotenv(RAIZ / ".env")


def _env(nombre: str, defecto: str = "") -> str:
    return os.getenv(nombre, defecto).strip()


# --- Modelos -------------------------------------------------------------
# MODELO: "gemini", "groq" o "simulado" (sin red, para pruebas y depuración).
MODELO = _env("MODELO", "gemini")
# Verifiquen el nombre exacto disponible en su cuenta antes de usarlo.
GEMINI_MODEL = _env("GEMINI_MODEL", "gemini-3.5-flash-lite")
GROQ_MODEL = _env("GROQ_MODEL", "openai/gpt-oss-120b")
GEMINI_API_KEY = _env("GEMINI_API_KEY")
GROQ_API_KEY = _env("GROQ_API_KEY")
TEMPERATURA = 0.0
REINTENTOS_POR_PROVEEDOR = int(_env("REINTENTOS_POR_PROVEEDOR", "2"))
USAR_CACHE = _env("USAR_CACHE", "1") == "1"
# Trazas: siempre se escriben en outputs/trazas/*.jsonl; con TRAZAS_EN_BASE=1 también en dbo.trazas.
TRAZAS_EN_BASE = _env("TRAZAS_EN_BASE", "1") == "1"

# --- Topes del ciclo (ficha, sección 6) ----------------------------------
MAX_PASOS_POR_TURNO = 8
MAX_PREGUNTAS = 6
MAX_REINTENTOS_VALIDADOR = 2

# --- Reglas comerciales ---------------------------------------------------
MODULOS_BASE = ["M01", "M02", "M03"]
VIGENCIA_DIAS = 15
FORMATO_FOLIO = "COT-{anio}-{numero:04d}"

# --- Rutas ------------------------------------------------------------------
DATA_DIR = RAIZ / "data"
CATALOGO_PATH = DATA_DIR / "catalogo.json"
PRECIOS_PATH = DATA_DIR / "precios.csv"
CORPUS_DIR = DATA_DIR / "corpus"
PROMPTS_DIR = RAIZ / "modulab" / "prompts"
TEMPLATES_DIR = RAIZ / "templates"          # maqueta Jinja2: base.html.j2 y modulos/Mxx.html.j2
OUTPUTS_DIR = RAIZ / "outputs"
TRAZAS_DIR = OUTPUTS_DIR / "trazas"
CACHE_DIR = RAIZ / ".cache_llm"

# --- RAG (Gustavo) -------------------------------------------------------------
# RAG_MODO: "auto" (RAG si hay llave e índice vigente; si no, búsqueda por palabras), "rag", "lexico" o
# "corpus" (cada búsqueda devuelve los 42 documentos completos: comparación de la ficha contra el RAG).
RAG_MODO = _env("RAG_MODO", "auto")
RAG_MODELO_EMBEDDINGS = _env("RAG_MODELO_EMBEDDINGS", "gemini-embedding-001")
RAG_DIMENSION = int(_env("RAG_DIMENSION", "768"))
# Similitud mínima para que un documento cuente como resultado. Se calibra con python -m modulab.rag.calibrar.
RAG_UMBRAL = float(_env("RAG_UMBRAL", "0.655"))
# Máximo de documentos de apoyo (casos, FAQ, condiciones) por búsqueda, para no desplazar a las fichas.
RAG_MAX_APOYO = int(_env("RAG_MAX_APOYO", "2"))
RAG_INDICE_PATH = DATA_DIR / "indice_rag.json"

# --- Registro en Google Sheets (python -m modulab.exportar_registro --sheets) ----
# Id de la hoja (de su URL) y ruta al JSON de la cuenta de servicio, guardado FUERA del repositorio.
SHEETS_ID = _env("MODULAB_SHEETS_ID")
SHEETS_CREDENCIALES = _env("MODULAB_SHEETS_CREDENCIALES")

# --- Base de datos -----------------------------------------------------------
# MODULAB_DB: "sqlserver" (real) o "memoria" (pruebas y demo simulada).
BASE_DATOS = _env("MODULAB_DB", "sqlserver")
DB_SERVER = _env("MODULAB_DB_SERVER", "localhost")
DB_NAME = _env("MODULAB_DB_NAME", "modulab")
DB_USER = _env("MODULAB_DB_USER")
DB_PASSWORD = _env("MODULAB_DB_PASSWORD")
