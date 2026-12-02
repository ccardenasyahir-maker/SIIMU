"""
db.py - Conexión a SQL Server (Monster ASP) mediante pyodbc.

Lee las credenciales desde variables de entorno (archivo .env en la raíz del proyecto).
"""

from contextlib import contextmanager
import os
from pathlib import Path

from dotenv import load_dotenv
import pyodbc

ENV_PATH = Path(__file__).resolve().parent / ".env"
_ULTIMO_MTIME_ENV = None


def _cargar_env_si_cambio():
    """Carga .env desde la raíz del proyecto y lo recarga automáticamente si cambia."""
    global _ULTIMO_MTIME_ENV
    if not ENV_PATH.is_file():
        return
    mtime = ENV_PATH.stat().st_mtime
    if _ULTIMO_MTIME_ENV != mtime:
        load_dotenv(ENV_PATH, override=True)
        _ULTIMO_MTIME_ENV = mtime


_cargar_env_si_cambio()

DRIVERS_PREFERIDOS = (
    "ODBC Driver 18 for SQL Server",
    "ODBC Driver 17 for SQL Server",
    "SQL Server Native Client 11.0",
    "SQL Server",
)


class ErrorConexionBD(RuntimeError):
    """Error controlado cuando no se puede conectar o consultar la base de datos."""


def _elegir_driver():
    """Devuelve el driver configurado o el mejor driver SQL Server instalado."""
    instalados = pyodbc.drivers()
    solicitado = os.getenv("DB_DRIVER", "").strip()
    if solicitado:
        if solicitado in instalados:
            return solicitado
        for d in DRIVERS_PREFERIDOS:
            if d in instalados:
                return d
        return solicitado

    for d in DRIVERS_PREFERIDOS:
        if d in instalados:
            return d
    raise ErrorConexionBD(
        "No se encontró un driver ODBC para SQL Server instalado en este equipo."
    )


def construir_cadena_conexion():
    """Construye la cadena ODBC para Monster ASP (o usa DB_CONNECTION_STRING)."""
    _cargar_env_si_cambio()
    directa = os.getenv("DB_CONNECTION_STRING", "").strip()
    if directa:
        return directa

    servidor = os.getenv("DB_SERVER", "").strip()
    puerto = os.getenv("DB_PORT", "1433").strip()
    base = os.getenv("DB_NAME", "").strip()
    usuario = os.getenv("DB_USER", "").strip()
    clave = os.getenv("DB_PASSWORD", "")
    modo_auth = os.getenv("DB_AUTH_MODE", "sql").strip().lower()

    faltantes = [
        nombre
        for nombre, valor in (("DB_SERVER", servidor), ("DB_NAME", base))
        if not valor
    ]
    if modo_auth != "windows":
        if not usuario:
            faltantes.append("DB_USER")
        if not clave:
            faltantes.append("DB_PASSWORD")

    if faltantes:
        raise ErrorConexionBD(
            "Faltan variables de conexión en el archivo .env: " + ", ".join(faltantes)
        )

    driver = _elegir_driver()
    destino = servidor if ("," in servidor or not puerto) else f"{servidor},{puerto}"
    encrypt = os.getenv("DB_ENCRYPT", "yes").strip()
    trust_cert = os.getenv("DB_TRUST_CERT", "yes").strip()

    partes = [
        f"DRIVER={{{driver}}}",
        f"SERVER={destino}",
        f"DATABASE={base}",
    ]
    if modo_auth == "windows":
        partes.append("Trusted_Connection=yes")
    else:
        partes.append(f"UID={usuario}")
        partes.append(f"PWD={clave}")

    # ODBC Driver 18/17 requieren parámetros de cifrado explícitos para hosts remotos como Monster ASP
    if "18" in driver or "17" in driver:
        partes.append(f"Encrypt={encrypt}")
        partes.append(f"TrustServerCertificate={trust_cert}")

    return ";".join(partes) + ";"


def obtener_conexion():
    """Abre una nueva conexión a SQL Server."""
    cadena = construir_cadena_conexion()
    try:
        timeout = int(os.getenv("DB_TIMEOUT", "10"))
    except ValueError:
        timeout = 10

    try:
        return pyodbc.connect(cadena, timeout=timeout)
    except pyodbc.Error as exc:
        raise ErrorConexionBD(f"No se pudo conectar a SQL Server: {exc}") from exc


@contextmanager
def conexion():
    """Context manager que abre y cierra la conexión de forma segura."""
    conn = obtener_conexion()
    try:
        yield conn
    finally:
        conn.close()


def probar_conexion():
    """Ejecuta una verificación rápida contra SQL Server y devuelve versión y base activa."""
    with conexion() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DB_NAME(), @@VERSION")
        fila = cur.fetchone()
        return {"base": fila[0], "version": fila[1]}


if __name__ == "__main__":
    try:
        info = probar_conexion()
        print(f"Conexión exitosa a la base de datos: {info['base']}")
        print(info["version"].splitlines()[0])
    except ErrorConexionBD as err:
        print(f"Error de conexión: {err}")
