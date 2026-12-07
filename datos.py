"""
datos.py - Datos de ejemplo de SIIMU.

IMPORTANTE: este archivo SUSTITUYE a la base de datos mientras el proyecto
es solo de interfaces. El resto del codigo (app.py) solo habla con las
funciones de abajo. Cuando exista la base de datos, solo hay que reescribir
este archivo y las pantallas no se tocan.
"""

import hmac
import re
import unicodedata
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

import pyodbc
from werkzeug.security import check_password_hash, generate_password_hash

import db

# ---------------------------------------------------------------------------
# Catalogo: departamentos, colores y tipos de problema
# ---------------------------------------------------------------------------
DEPARTAMENTOS = {
    "Ordenamiento Territorial": {
        "color": "#F88331",  # Naranja
        "problemas": ["Construcción sin permiso", "Invasión de espacio público", "Lote baldío"],
    },
    "Justicia": {
        "color": "#F5C400",  # Amarillo
        "problemas": ["Ruido excesivo", "Venta en vía pública", "Conflicto vecinal"],
    },
    "Obras Públicas": {
        "color": "#E8003D",  # Rojo
        "problemas": ["Bache", "Calle dañada", "Alcantarilla / fuga de agua", "Alumbrado público dañado"],
    },
    "Aseo Urbano": {
        "color": "#38B6FF",  # Celeste
        "problemas": ["Basura acumulada", "Basurero clandestino", "Contenedor dañado"],
    },
    "Unidad Ambiental": {
        "color": "#2E9E4F",  # Verde
        "problemas": ["Árbol caído o en riesgo", "Quema", "Contaminación de río o quebrada"],
    },
    "Gerencia de Proyectos": {
        "color": "#B05CE0",  # Morado
        "problemas": ["Obra en ejecución", "Obra retrasada", "Solicitud de proyecto"],
    },
}

ESTADOS = ["Sin asignar", "Visitado", "Trabajando", "Terminado"]
PRIORIDADES = ["Alta", "Media", "Baja"]

# Datos de contacto que ve el ciudadano (RELLENO: cambiar por los reales)
CONTACTO_ALCALDIA = {
    "telefono": "2647-0000",
    "horario": "Lunes a viernes, 8:00 a.m. a 4:00 p.m.",
    "direccion": "Alcaldía Municipal de El Progreso, Yoro",
}

# ---------------------------------------------------------------------------
# Mapeo de roles de dbo.Usuarios -> apartados de SIIMU
# Los usuarios y credenciales se consultan directamente en SQL Server (Monster ASP).
# ---------------------------------------------------------------------------
ROLES_BD = {
    "administrador": "admin",
    "inspector": "inspector",
    "jefe ordenamiento territorial": "empleado",
    "jefe justicia": "empleado",
    "jefe obras publicas": "empleado",
    "jefe aseo urbano": "empleado",
    "jefe unidad ambiental": "empleado",
    "jefe gerencia de proyectos": "empleado",
}

ROLES_USUARIO_OPCIONES = [
    "Administrador",
    "Inspector",
    "Jefe Ordenamiento Territorial",
    "Jefe Justicia",
    "Jefe Obras Públicas",
    "Jefe Aseo Urbano",
    "Jefe Unidad Ambiental",
    "Jefe Gerencia de Proyectos",
]

MAPA_ROL_DEPARTAMENTO = {
    "Administrador": "Administracion",
    "Inspector": "Inspectores",
    "Jefe Ordenamiento Territorial": "Ordenamiento Territorial",
    "Jefe Justicia": "Justicia",
    "Jefe Obras Públicas": "Obras Públicas",
    "Jefe Aseo Urbano": "Aseo Urbano",
    "Jefe Unidad Ambiental": "Unidad Ambiental",
    "Jefe Gerencia de Proyectos": "Gerencia de Proyectos",
}

TABLAS_PREFIJOS = {
    "Usuarios": "USR",
    "Credenciales": "CRD",
    "Categorias": "CAT",
    "Emergencias": "EMR",
    "Maquinarias_desplegadas": "MDS",
    "Cuadrillas": "CUA",
    "Maquinarias": "MQR",
    "Ahorro_Reprocesos_Config": "ARP",
    "Ahorro_Reprocesos_Movimientos": "ARM",
    "Respuesta_Viejo": "RPV",
    "Actividad": "ACT",
    "Denuncias": "DEN",
    "Incidencias": "INC",
    "Incidencias_Fotos": "IFT",
    "Orden_trabajo": "ODT",
    "Materiales_Usados": "MUS",
    "Inventario": "INV",
    "Auditorias": "AUD",
    "Auditorias_Fotos": "AFT",
    "Asignar_rutas": "RUT",
    "Rutas_completas": "RCP",
    "Rutas_completas_fotos": "RCF",
    "Registro_Rio_Ulua": "RUA",
}

EMERGENCIA_RIO_ULUA_ID = "EMR-2026-000001"
NIVEL_ALERTA_RIO_ULUA_M = Decimal("10.00")

ESTADOS_ACTIVIDAD = ["Emitida", "Asignada", "Visitado", "En proceso", "Trabajando", "Terminado"]
ESTADOS_AUDITORIA = ["Trabajando", "Terminado"]

TIPOS_EMERGENCIA = ["COMUN", "MAQUINARIA", "RIO_ULUA"]

_RE_NOMBRE = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ](?:[A-Za-zÁÉÍÓÚÜÑáéíóúüñ\s'\-]{0,118}[A-Za-zÁÉÍÓÚÜÑáéíóúüñ])?$")
_RE_CORREO_COM = re.compile(r"^[a-z0-9][a-z0-9._%+\-]{0,63}@[a-z0-9](?:[a-z0-9\-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9\-]*[a-z0-9])?)*\.com$")
_RE_USUARIO = re.compile(r"^[a-z0-9][a-z0-9._\-]{2,119}$")

# Perímetro geográfico válido para El Progreso, Yoro y zonas aledañas
LAT_MIN_MUNICIPIO = Decimal("15.10")
LAT_MAX_MUNICIPIO = Decimal("15.65")
LNG_MIN_MUNICIPIO = Decimal("-88.15")
LNG_MAX_MUNICIPIO = Decimal("-87.45")


def validar_nombre_persona(texto, etiqueta="Nombre"):
    """Valida que nombre o apellido contenga únicamente letras y espacios (sin números ni símbolos)."""
    limpio = " ".join((texto or "").strip().split())
    if len(limpio) < 2:
        return None, f"{etiqueta} debe tener al menos 2 caracteres."
    if len(limpio) > 120:
        return None, f"{etiqueta} no puede exceder 120 caracteres."
    if not _RE_NOMBRE.fullmatch(limpio) or sum(c.isalpha() for c in limpio) < 2:
        return None, f"{etiqueta} solo puede contener letras y espacios (sin números ni símbolos inválidos)."
    if any(seq in limpio for seq in ("--", "''", " -", "- ", " '", "' ")):
        return None, f"{etiqueta} contiene signos repetidos o mal ubicados."
    return limpio, None


def validar_correo_com(texto):
    """Valida formato de correo electrónico terminado en .com y rechaza usuarios/dominios solo numéricos."""
    limpio = (texto or "").strip().lower()
    if not limpio:
        return None, "Ingrese el correo electrónico."
    if len(limpio) > 180:
        return None, "El correo electrónico no puede exceder 180 caracteres."
    if ".." in limpio or not _RE_CORREO_COM.fullmatch(limpio):
        return None, "Ingrese un correo válido que termine en .com (ej. nombre@ejemplo.com)."
    local, dominio = limpio.split("@", 1)
    if not any(c.isalpha() for c in local):
        return None, "El correo electrónico no puede estar compuesto únicamente por números antes de '@'."
    dom_sin_tld = dominio[:-4]  # quitar '.com'
    if not any(c.isalpha() for c in dom_sin_tld):
        return None, "El dominio del correo electrónico debe contener letras válidas (ej. ejemplo.com)."
    return limpio, None


def validar_telefono_hn(texto, obligatorio=False):
    """Valida teléfono nacional de Honduras: exactamente 8 dígitos numéricos (ej. 9960-2879 o 99602879)."""
    raw = (texto or "").strip()
    if not raw:
        if obligatorio:
            return None, "Ingrese el número de contacto (8 dígitos numéricos)."
        return None, None
    if not re.fullmatch(r"[0-9\-\s]+", raw):
        return None, "El contacto debe ser un teléfono numérico de 8 dígitos (sin letras ni símbolos)."
    digitos = re.sub(r"[\s\-]", "", raw)
    if len(digitos) != 8 or not digitos.isdigit():
        return None, "El número de contacto debe tener exactamente 8 dígitos (teléfono nacional de Honduras)."
    return f"{digitos[:4]}-{digitos[4:]}", None


def validar_texto_descriptivo(texto, etiqueta, min_len=5, max_len=500, obligatorio=True):
    """Valida longitud y composición de textos (impide cadenas solo de espacios, números o símbolos)."""
    limpio = " ".join((texto or "").strip().split())
    if not limpio:
        if obligatorio:
            return None, f"{etiqueta} es obligatorio (entre {min_len} y {max_len} caracteres)."
        return None, None
    if len(limpio) < min_len:
        return None, f"{etiqueta} debe tener al menos {min_len} caracteres."
    if len(limpio) > max_len:
        return None, f"{etiqueta} no puede exceder {max_len} caracteres."
    if sum(c.isalpha() for c in limpio) < 3:
        return None, f"{etiqueta} debe contener texto descriptivo válido con letras."
    return limpio, None


def validar_coordenadas_municipio(lat_txt, lng_txt):
    """Valida que Latitud y Longitud sean numéricas y estén dentro del perímetro de El Progreso, Yoro."""
    errores = []
    lat_dec, err = _parsear_coordenada(lat_txt, -90, 90, "latitud")
    if err:
        errores.append(err)
    lng_dec, err = _parsear_coordenada(lng_txt, -180, 180, "longitud")
    if err:
        errores.append(err)
    if not errores:
        if not (LAT_MIN_MUNICIPIO <= lat_dec <= LAT_MAX_MUNICIPIO and LNG_MIN_MUNICIPIO <= lng_dec <= LNG_MAX_MUNICIPIO):
            errores.append(
                "Las coordenadas GPS deben ubicarse dentro del perímetro municipal de El Progreso, Yoro "
                f"(Latitud {LAT_MIN_MUNICIPIO} a {LAT_MAX_MUNICIPIO}, Longitud {LNG_MIN_MUNICIPIO} a {LNG_MAX_MUNICIPIO})."
            )
    return lat_dec, lng_dec, errores


def validar_nombre_usuario(texto):
    """Valida nombre de usuario para dbo.Credenciales (sin espacios, 3-120 caracteres)."""
    limpio = (texto or "").strip().lower()
    if len(limpio) < 3 or len(limpio) > 120 or not _RE_USUARIO.fullmatch(limpio):
        return None, "El usuario debe tener entre 3 y 120 caracteres (letras, números, punto, guion o guion bajo, sin espacios)."
    return limpio, None


def generar_siguiente_id(cur, tabla, prefijo=None, anio=2026):
    """
    Genera el siguiente ID secuencial con formato PREFIJO-2026-000001
    incrementando los últimos 6 dígitos respecto al máximo registrado en la BD.
    """
    if tabla not in TABLAS_PREFIJOS:
        raise ValueError(f"Tabla no permitida para generación de ID: {tabla}")
    pref = prefijo or TABLAS_PREFIJOS[tabla]
    cur.execute(f"SELECT id FROM dbo.{tabla} WHERE id LIKE ?", (f"{pref}-%",))
    max_num = 0
    for (rid,) in cur.fetchall():
        if not rid:
            continue
        partes = str(rid).strip().rsplit("-", 1)
        if len(partes) == 2 and partes[1].isdigit():
            max_num = max(max_num, int(partes[1]))
    return f"{pref}-{anio}-{max_num + 1:06d}"


def _normalizar_texto(texto):
    """Quita tildes, espacios extra y pasa a minúsculas para comparar roles."""
    limpio = " ".join((texto or "").strip().split())
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFKD", limpio) if not unicodedata.combining(c)
    )
    return sin_tildes.lower()


def mapear_rol_bd(rol_bd):
    """Traduce Usuarios.Rol al rol interno ('admin', 'inspector', 'empleado') o None."""
    return ROLES_BD.get(_normalizar_texto(rol_bd))


def _verificar_clave(guardada, ingresada):
    """Soporta contraseñas hasheadas (Werkzeug) y texto plano temporal de la BD."""
    if not guardada or ingresada is None:
        return False
    if guardada.startswith(("scrypt:", "pbkdf2:", "argon2:")):
        return check_password_hash(guardada, ingresada)
    return hmac.compare_digest(guardada, ingresada)


def _construir_usuario(fila):
    """Convierte una fila SQL (Usuarios + Departamentos + Credenciales) en dict."""
    uid, rol_bd, nombre, apellido, correo, depto_id, depto_nombre, usuario = fila[:8]
    rol_app = mapear_rol_bd(rol_bd)
    nombre_completo = " ".join(p for p in ((nombre or "").strip(), (apellido or "").strip()) if p)
    depto_limpio = (depto_nombre or "").strip() or None
    return {
        "id": str(uid).strip(),
        "usuario": (usuario or "").strip(),
        "rol": rol_app,
        "rol_db": (rol_bd or "").strip(),
        "nombre": nombre_completo,
        "correo": (correo or "").strip(),
        "depto_id": str(depto_id).strip() if depto_id is not None else None,
        "depto": depto_limpio if rol_app == "empleado" else None,
    }

# ---------------------------------------------------------------------------
# Datos de ejemplo. Las fechas se guardan en formato ISO (2026-10-23) y se
# muestran como 23/10/26 con la funcion fcorta().
# Centro de El Progreso: 15.4019, -87.7958
# ---------------------------------------------------------------------------
INCIDENCIAS = [
    {"id": "001", "depto": "Obras Públicas", "tipo": "Bache", "prioridad": "Alta", "zona": "Bendeck",
     "fecha": "2026-10-23", "lat": 15.4032, "lng": -87.7921, "detalles": "En medio de la calle",
     "estado": "Trabajando", "inspector": "Juan Carlos", "cierre": None, "foto": None, "por_auditar": True},
    {"id": "002", "depto": "Aseo Urbano", "tipo": "Basura acumulada", "prioridad": "Media", "zona": "Inva",
     "fecha": "2026-10-23", "lat": 15.4005, "lng": -87.7985, "detalles": "Frente al parque",
     "estado": "Visitado", "inspector": "Jorge Luis", "cierre": None, "foto": None, "por_auditar": False},
    {"id": "003", "depto": "Unidad Ambiental", "tipo": "Árbol caído o en riesgo", "prioridad": "Media", "zona": "Palermo",
     "fecha": "2026-10-22", "lat": 15.3988, "lng": -87.7940, "detalles": "Ramas sobre la acera",
     "estado": "Terminado", "inspector": "Pedro Pablo", "cierre": "2026-10-24", "foto": None, "por_auditar": False},
    {"id": "004", "depto": "Obras Públicas", "tipo": "Alcantarilla / fuga de agua", "prioridad": "Alta", "zona": "Palermo",
     "fecha": "2026-10-24", "lat": 15.4050, "lng": -87.7990, "detalles": "Tragante tapado, se inunda al llover",
     "estado": "Sin asignar", "inspector": "Sin asignar", "cierre": None, "foto": None, "por_auditar": False},
    {"id": "005", "depto": "Justicia", "tipo": "Ruido excesivo", "prioridad": "Baja", "zona": "Bendeck",
     "fecha": "2026-10-24", "lat": 15.4070, "lng": -87.7950, "detalles": "Música alta en horas de la noche",
     "estado": "Visitado", "inspector": "Juan Carlos", "cierre": None, "foto": None, "por_auditar": False},
    {"id": "006", "depto": "Obras Públicas", "tipo": "Calle dañada", "prioridad": "Media", "zona": "Inva",
     "fecha": "2026-10-20", "lat": 15.3995, "lng": -87.8010, "detalles": "Hundimiento junto a la esquina",
     "estado": "Terminado", "inspector": "Jorge Luis", "cierre": "2026-10-23", "foto": None, "por_auditar": False},
    {"id": "007", "depto": "Aseo Urbano", "tipo": "Basurero clandestino", "prioridad": "Alta", "zona": "Palermo",
     "fecha": "2026-10-21", "lat": 15.4022, "lng": -87.8003, "detalles": "Lote baldío con basura",
     "estado": "Terminado", "inspector": "Pedro Pablo", "cierre": "2026-10-23", "foto": None, "por_auditar": False},
]

# Informes ligados a cada incidencia (inspeccion, contrarreporte, auditoria)
INFORMES = [
    {"incidencia": "001", "tipo": "Inspección", "autor": "Juan Carlos", "fecha": "2026-10-23",
     "foto": None, "texto": "Bache de aproximadamente 1 metro, riesgo para vehículos."},
    {"incidencia": "001", "tipo": "Contrarreporte", "autor": "Jefe de Obras Públicas", "fecha": "2026-10-25",
     "texto": "Cuadrilla enviada. Se inicia el relleno con mezcla asfáltica."},
    {"incidencia": "003", "tipo": "Inspección", "autor": "Pedro Pablo", "fecha": "2026-10-22",
     "texto": "Árbol con ramas sobre la acera."},
    {"incidencia": "003", "tipo": "Contrarreporte", "autor": "Unidad Ambiental", "fecha": "2026-10-23",
     "texto": "Ramas podadas y retiradas."},
    {"incidencia": "003", "tipo": "Auditoría", "autor": "Pedro Pablo", "fecha": "2026-10-24",
     "texto": "Trabajo verificado en sitio. Todo en orden."},
]

# Actividades: personal que el jefe de departamento envia a atender una incidencia
ACTIVIDADES = [
    {"id": "A001", "incidencia": "001", "depto": "Obras Públicas", "personal": "Cuadrilla 2 (4 personas)",
     "fecha": "2026-10-24", "instrucciones": "Rellenar con mezcla asfáltica", "autor": "Jefe de Obras Públicas"},
]

# Rutas / visitas asignadas a inspectores (IDs alineados con los inspectores en SQL: USR-2026-000008..000012)
RUTAS = [
    {"id": "R001", "inspector_id": "USR-2026-000008", "tipo": "Visita", "incidencia": None, "zona": "Bendeck", "fecha": "2026-10-23",
     "lat": 15.4032, "lng": -87.7921, "notas": "", "estado": "Pendiente"},
    {"id": "R002", "inspector_id": "USR-2026-000008", "tipo": "Visita", "incidencia": None, "zona": "Inva", "fecha": "2026-10-23",
     "lat": 15.4005, "lng": -87.7985, "notas": "", "estado": "Pendiente"},
    {"id": "R003", "inspector_id": "USR-2026-000008", "tipo": "Auditoría", "incidencia": "005", "zona": "Palermo", "fecha": "2026-10-23",
     "lat": 15.4070, "lng": -87.7950, "notas": "Verificar nivel de ruido", "estado": "Pendiente"},
    {"id": "R004", "inspector_id": "USR-2026-000010", "tipo": "Auditoría", "incidencia": "003", "zona": "Palermo", "fecha": "2026-10-24",
     "lat": 15.3988, "lng": -87.7940, "notas": "", "estado": "Terminada"},
]

# Tickets creados a partir de llamadas de ciudadanos
PETICIONES = [
    {"id": "P001", "nombre": "María López", "telefono": "9958-5888", "prioridad": "Alta", "zona": "Bendeck",
     "fecha": "2026-10-23", "detalles": "Basura acumulada en la esquina", "lat": 15.4040, "lng": -87.7930,
     "inspector_id": None, "ruta": None},
    {"id": "P002", "nombre": "Carlos Reyes", "telefono": "8889-9874", "prioridad": "Media", "zona": "Inva",
     "fecha": "2026-10-23", "detalles": "Árbol inclinado sobre el cable", "lat": 15.4001, "lng": -87.7995,
     "inspector_id": None, "ruta": None},
    {"id": "P003", "nombre": "Ana Martínez", "telefono": "8899-5522", "prioridad": "Baja", "zona": "Palermo",
     "fecha": "2026-10-23", "detalles": "Bache pequeño frente a la escuela", "lat": 15.3992, "lng": -87.7948,
     "inspector_id": None, "ruta": None},
]

# Incidencias y peticiones eliminadas (quedan aqui con su motivo)
HISTORIAL = []


# ---------------------------------------------------------------------------
# Funciones que usa app.py (esta es la "puerta" hacia los datos)
# ---------------------------------------------------------------------------
def autenticar_portal(usuario, clave, rol):
    """
    Autentica contra dbo.Credenciales + dbo.Usuarios + dbo.Departamentos.
    Devuelve (usuario_dict, mensaje_error).
    """
    usuario_limpio = (usuario or "").strip()
    if not usuario_limpio or not clave:
        return None, "Ingrese su usuario y contraseña."

    consulta = """
        SELECT
            u.id,
            u.Rol,
            u.Nombre,
            u.Apellido,
            u.Correo,
            u.id_Departamento,
            d.Nombre AS Departamento,
            c.Usuario,
            c.[Contraseña] AS Clave
        FROM dbo.Credenciales AS c
        INNER JOIN dbo.Usuarios AS u ON u.id = c.id_Usuario
        INNER JOIN dbo.Departamentos AS d ON d.id = u.id_Departamento
        WHERE c.Usuario = ?
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta, (usuario_limpio,))
            fila = cur.fetchone()
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar credenciales: {exc}") from exc

    if not fila or not _verificar_clave(fila[8], clave):
        return None, "Usuario o contraseña incorrectos."

    datos_usuario = _construir_usuario(fila)
    if datos_usuario["rol"] is None:
        return None, f"El rol '{datos_usuario['rol_db']}' no tiene acceso configurado en SIIMU."
    if datos_usuario["rol"] != rol:
        return None, f"Su cuenta ({datos_usuario['rol_db']}) no corresponde a este apartado de ingreso."
    if datos_usuario["rol"] == "empleado" and not datos_usuario["depto"]:
        return None, "Su cuenta de empleado no tiene un departamento asignado."

    return datos_usuario, None


def autenticar(usuario, clave, rol):
    """Devuelve el usuario si usuario, clave y rol coinciden en la BD; si no, None."""
    datos_usuario, _ = autenticar_portal(usuario, clave, rol)
    return datos_usuario


def obtener_usuario_por_id(uid):
    """Obtiene un usuario vigente desde SQL Server para revalidar la sesión activa."""
    uid_limpio = str(uid).strip() if uid is not None else ""
    if not uid_limpio:
        return None
    consulta = """
        SELECT
            u.id,
            u.Rol,
            u.Nombre,
            u.Apellido,
            u.Correo,
            u.id_Departamento,
            d.Nombre AS Departamento,
            c.Usuario
        FROM dbo.Usuarios AS u
        INNER JOIN dbo.Departamentos AS d ON d.id = u.id_Departamento
        INNER JOIN dbo.Credenciales AS c ON c.id_Usuario = u.id
        WHERE u.id = ?
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta, (uid_limpio,))
            fila = cur.fetchone()
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al validar usuario en BD: {exc}") from exc

    if not fila:
        return None
    return _construir_usuario(fila)


def identidad_valida(texto):
    """Valida identidad hondureña: 13 digitos, con o sin guiones (0801-1990-12345)."""
    return re.fullmatch(r"\d{4}-?\d{4}-?\d{5}", texto.strip()) is not None


def hoy():
    return date.today().isoformat()


def fcorta(iso):
    """2026-10-23 -> 23/10/26"""
    try:
        return datetime.strptime(iso, "%Y-%m-%d").strftime("%d/%m/%y")
    except (TypeError, ValueError):
        return iso or "-"


def _siguiente(prefijo, lista):
    n = max([int(x["id"][len(prefijo):]) for x in lista] or [0]) + 1
    return f"{prefijo}{n:03d}"


def tipo_a_depto(tipo):
    for nombre, d in DEPARTAMENTOS.items():
        if tipo in d["problemas"]:
            return nombre
    return None


def color_depto(depto):
    return DEPARTAMENTOS[depto]["color"]


# --- Inspectores (consultados desde SQL Server) ----------------------------
def inspectores():
    consulta = """
        SELECT
            u.id,
            u.Rol,
            u.Nombre,
            u.Apellido,
            u.Correo,
            u.id_Departamento,
            d.Nombre AS Departamento,
            c.Usuario
        FROM dbo.Usuarios AS u
        INNER JOIN dbo.Departamentos AS d ON d.id = u.id_Departamento
        INNER JOIN dbo.Credenciales AS c ON c.id_Usuario = u.id
        ORDER BY u.id
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta)
            filas = cur.fetchall()
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar inspectores: {exc}") from exc

    resultado = []
    for fila in filas:
        u = _construir_usuario(fila)
        if u["rol"] == "inspector":
            resultado.append(u)
    return resultado


def obtener_inspector(iid):
    usuario = obtener_usuario_por_id(iid)
    if usuario and usuario["rol"] == "inspector":
        return usuario
    return None


# --- Procesos administrativos: Usuarios, Credenciales y Departamentos -------
def listar_departamentos_bd():
    """Devuelve los departamentos registrados en dbo.Departamentos."""
    consulta = "SELECT id, Nombre, Codigod_de_color FROM dbo.Departamentos ORDER BY id"
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta)
            return [
                {
                    "id": str(r[0]).strip(),
                    "nombre": (r[1] or "").strip(),
                    "color": (r[2] or "").strip(),
                }
                for r in cur.fetchall()
            ]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar departamentos: {exc}") from exc


def listar_usuarios_bd():
    """Devuelve todos los usuarios registrados junto con su departamento y usuario de acceso."""
    consulta = """
        SELECT
            u.id,
            u.Rol,
            u.Nombre,
            u.Apellido,
            u.Correo,
            u.id_Departamento,
            d.Nombre AS Departamento,
            c.Usuario,
            c.id AS id_Credencial
        FROM dbo.Usuarios AS u
        INNER JOIN dbo.Departamentos AS d ON d.id = u.id_Departamento
        LEFT JOIN dbo.Credenciales AS c ON c.id_Usuario = u.id
        ORDER BY u.id DESC
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta)
            resultado = []
            for r in cur.fetchall():
                nombre = " ".join(p for p in ((r[2] or "").strip(), (r[3] or "").strip()) if p)
                resultado.append({
                    "id": str(r[0]).strip(),
                    "rol": (r[1] or "").strip(),
                    "nombre": nombre,
                    "correo": (r[4] or "").strip(),
                    "depto_id": str(r[5]).strip(),
                    "depto": (r[6] or "").strip(),
                    "usuario": (r[7] or "").strip(),
                    "credencial_id": str(r[8]).strip() if r[8] else "",
                })
            return resultado
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar usuarios: {exc}") from exc


def crear_usuario_con_credenciales(rol, nombre, apellido, correo, id_departamento, usuario, clave):
    """
    Valida e inserta un nuevo usuario en dbo.Usuarios y sus accesos en dbo.Credenciales
    dentro de una transacción atómica. Devuelve (registro_dict, lista_errores).
    """
    errores = []
    rol_limpio = (rol or "").strip()
    if rol_limpio not in ROLES_USUARIO_OPCIONES:
        errores.append("Seleccione un rol válido de la lista.")

    nombre_ok, err = validar_nombre_persona(nombre, "Nombre")
    if err:
        errores.append(err)

    apellido_ok, err = validar_nombre_persona(apellido, "Apellido")
    if err:
        errores.append(err)

    correo_ok, err = validar_correo_com(correo)
    if err:
        errores.append(err)

    depto_esperado_nombre = MAPA_ROL_DEPARTAMENTO.get(rol_limpio)
    depto_id_limpio = (id_departamento or "").strip()
    if not depto_esperado_nombre and not depto_id_limpio:
        errores.append("Seleccione un rol para asignar su departamento.")

    usuario_ok, err = validar_nombre_usuario(usuario)
    if err:
        errores.append(err)

    clave_txt = clave or ""
    if len(clave_txt) < 6:
        errores.append("La contraseña debe tener mínimo 6 caracteres.")
    elif len(clave_txt) > 128:
        errores.append("La contraseña no puede exceder 128 caracteres.")

    if errores:
        return None, errores

    try:
        with db.conexion() as conn:
            cur = conn.cursor()

            # El departamento se deriva siempre del rol seleccionado (no manipulable)
            depto_fila = None
            if depto_esperado_nombre:
                cur.execute("SELECT id, Nombre FROM dbo.Departamentos ORDER BY id")
                esperado_norm = _normalizar_texto(depto_esperado_nombre)
                for df in cur.fetchall():
                    if _normalizar_texto(df[1]) == esperado_norm:
                        depto_fila = df
                        depto_id_limpio = str(df[0]).strip()
                        break
            if not depto_fila and depto_id_limpio:
                cur.execute("SELECT id, Nombre FROM dbo.Departamentos WHERE id = ?", (depto_id_limpio,))
                depto_fila = cur.fetchone()
            if not depto_fila:
                return None, ["El departamento correspondiente al rol no existe en la base de datos."]

            cur.execute("SELECT 1 FROM dbo.Credenciales WHERE LOWER(Usuario) = ?", (usuario_ok,))
            if cur.fetchone():
                return None, [f"El nombre de usuario '{usuario_ok}' ya está registrado."]

            nuevo_uid = generar_siguiente_id(cur, "Usuarios", "USR", 2026)
            nuevo_cid = generar_siguiente_id(cur, "Credenciales", "CRD", 2026)
            clave_hash = generate_password_hash(clave_txt)

            try:
                cur.execute(
                    """
                    INSERT INTO dbo.Usuarios (id, Rol, Nombre, Apellido, Correo, id_Departamento)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (nuevo_uid, rol_limpio, nombre_ok, apellido_ok, correo_ok, depto_id_limpio),
                )
                cur.execute(
                    """
                    INSERT INTO dbo.Credenciales (id, id_Usuario, Usuario, [Contraseña])
                    VALUES (?, ?, ?, ?)
                    """,
                    (nuevo_cid, nuevo_uid, usuario_ok, clave_hash),
                )
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise

            return {
                "id": nuevo_uid,
                "credencial_id": nuevo_cid,
                "rol": rol_limpio,
                "nombre": f"{nombre_ok} {apellido_ok}",
                "correo": correo_ok,
                "depto_id": depto_id_limpio,
                "depto": (depto_fila[1] or "").strip(),
                "usuario": usuario_ok,
            }, None
    except pyodbc.IntegrityError:
        return None, ["No se pudo guardar: el usuario o identificador ya existe en la base de datos."]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al registrar usuario en BD: {exc}") from exc


# --- Procesos administrativos: Categorías ----------------------------------
def listar_categorias_bd():
    """Devuelve todas las categorías registradas junto con su departamento."""
    consulta = """
        SELECT
            c.id,
            c.Nombre,
            c.Prioridad,
            c.id_Departamento,
            d.Nombre AS Departamento
        FROM dbo.Categorias AS c
        INNER JOIN dbo.Departamentos AS d ON d.id = c.id_Departamento
        ORDER BY c.id DESC
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta)
            return [
                {
                    "id": str(r[0]).strip(),
                    "nombre": (r[1] or "").strip(),
                    "prioridad": (r[2] or "").strip(),
                    "depto_id": str(r[3]).strip(),
                    "depto": (r[4] or "").strip(),
                }
                for r in cur.fetchall()
            ]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar categorías: {exc}") from exc


def crear_categoria_bd(nombre, prioridad, id_departamento):
    """
    Valida e inserta una nueva categoría en dbo.Categorias con ID CAT-2026-000XXX.
    Devuelve (registro_dict, lista_errores).
    """
    errores = []
    nombre_limpio = " ".join((nombre or "").strip().split())
    if not nombre_limpio:
        errores.append("Debe llenar el nombre de la categoría.")
    elif len(nombre_limpio) < 2:
        errores.append("El nombre de la categoría debe tener al menos 2 caracteres.")
    elif len(nombre_limpio) > 150:
        errores.append("El nombre de la categoría no puede exceder 150 caracteres.")
    elif sum(c.isalpha() for c in nombre_limpio) < 2:
        errores.append("Ingrese un nombre de categoría válido.")

    prioridad_limpia = (prioridad or "").strip()
    if prioridad_limpia not in PRIORIDADES:
        errores.append("La prioridad solo puede ser Alta, Media o Baja.")

    depto_id_limpio = (id_departamento or "").strip()
    if not depto_id_limpio:
        errores.append("Seleccione un departamento.")

    if errores:
        return None, errores

    try:
        with db.conexion() as conn:
            cur = conn.cursor()

            cur.execute("SELECT id, Nombre FROM dbo.Departamentos WHERE id = ?", (depto_id_limpio,))
            depto_fila = cur.fetchone()
            if not depto_fila:
                return None, ["El departamento seleccionado no existe en la base de datos."]

            cur.execute(
                "SELECT 1 FROM dbo.Categorias WHERE LOWER(Nombre) = ? AND id_Departamento = ?",
                (nombre_limpio.lower(), depto_id_limpio),
            )
            if cur.fetchone():
                return None, [f"Ya existe la categoría '{nombre_limpio}' en {depto_fila[1]}."]

            nuevo_id = generar_siguiente_id(cur, "Categorias", "CAT", 2026)
            try:
                cur.execute(
                    """
                    INSERT INTO dbo.Categorias (id, Nombre, Prioridad, id_Departamento)
                    VALUES (?, ?, ?, ?)
                    """,
                    (nuevo_id, nombre_limpio, prioridad_limpia, depto_id_limpio),
                )
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise

            return {
                "id": nuevo_id,
                "nombre": nombre_limpio,
                "prioridad": prioridad_limpia,
                "depto_id": depto_id_limpio,
                "depto": (depto_fila[1] or "").strip(),
            }, None
    except pyodbc.IntegrityError:
        return None, ["No se pudo guardar la categoría porque el registro ya existe."]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al crear categoría en BD: {exc}") from exc


# --- Procesos administrativos: Maquinarias ---------------------------------
def _validar_texto_catalogo(texto, etiqueta):
    limpio = " ".join((texto or "").strip().split())
    if not limpio:
        return None, f"Debe llenar el campo {etiqueta}."
    if len(limpio) < 2:
        return None, f"{etiqueta} debe tener al menos 2 caracteres."
    if len(limpio) > 150:
        return None, f"{etiqueta} no puede exceder 150 caracteres."
    return limpio, None


def listar_maquinarias_bd():
    """Devuelve todas las maquinarias registradas en dbo.Maquinarias."""
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute("SELECT id, modelo FROM dbo.Maquinarias ORDER BY id DESC")
            return [
                {"id": str(r[0]).strip(), "modelo": (r[1] or "").strip()}
                for r in cur.fetchall()
            ]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar maquinarias: {exc}") from exc


def obtener_maquinaria_bd(mid):
    mid_limpio = (mid or "").strip()
    if not mid_limpio:
        return None
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute("SELECT id, modelo FROM dbo.Maquinarias WHERE id = ?", (mid_limpio,))
            r = cur.fetchone()
            return {"id": str(r[0]).strip(), "modelo": (r[1] or "").strip()} if r else None
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar maquinaria: {exc}") from exc


def crear_maquinaria_bd(modelo):
    """Valida e inserta una maquinaria en dbo.Maquinarias con ID MQR-2026-000XXX."""
    modelo_ok, err = _validar_texto_catalogo(modelo, "Modelo")
    if err:
        return None, [err]

    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute("SELECT 1 FROM dbo.Maquinarias WHERE LOWER(modelo) = ?", (modelo_ok.lower(),))
            if cur.fetchone():
                return None, [f"Ya existe una maquinaria registrada con el modelo '{modelo_ok}'."]

            nuevo_id = generar_siguiente_id(cur, "Maquinarias", "MQR", 2026)
            try:
                cur.execute("INSERT INTO dbo.Maquinarias (id, modelo) VALUES (?, ?)", (nuevo_id, modelo_ok))
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise
            return {"id": nuevo_id, "modelo": modelo_ok}, None
    except pyodbc.IntegrityError:
        return None, ["No se pudo guardar la maquinaria porque el registro ya existe."]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al registrar maquinaria en BD: {exc}") from exc


def actualizar_maquinaria_bd(mid, modelo):
    """Actualiza el modelo de una maquinaria existente en dbo.Maquinarias."""
    mid_limpio = (mid or "").strip()
    modelo_ok, err = _validar_texto_catalogo(modelo, "Modelo")
    if err:
        return None, [err]

    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute("SELECT 1 FROM dbo.Maquinarias WHERE id = ?", (mid_limpio,))
            if not cur.fetchone():
                return None, ["La maquinaria seleccionada no existe en la base de datos."]

            cur.execute(
                "SELECT 1 FROM dbo.Maquinarias WHERE LOWER(modelo) = ? AND id <> ?",
                (modelo_ok.lower(), mid_limpio),
            )
            if cur.fetchone():
                return None, [f"Ya existe otra maquinaria con el modelo '{modelo_ok}'."]

            try:
                cur.execute("UPDATE dbo.Maquinarias SET modelo = ? WHERE id = ?", (modelo_ok, mid_limpio))
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise
            return {"id": mid_limpio, "modelo": modelo_ok}, None
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al actualizar maquinaria en BD: {exc}") from exc


# --- Procesos administrativos: Cuadrillas ----------------------------------
def listar_cuadrillas_bd():
    """Devuelve todas las cuadrillas registradas en dbo.Cuadrillas."""
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute("SELECT id, Nombre FROM dbo.Cuadrillas ORDER BY id DESC")
            return [
                {"id": str(r[0]).strip(), "nombre": (r[1] or "").strip()}
                for r in cur.fetchall()
            ]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar cuadrillas: {exc}") from exc


def obtener_cuadrilla_bd(cid):
    cid_limpio = (cid or "").strip()
    if not cid_limpio:
        return None
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute("SELECT id, Nombre FROM dbo.Cuadrillas WHERE id = ?", (cid_limpio,))
            r = cur.fetchone()
            return {"id": str(r[0]).strip(), "nombre": (r[1] or "").strip()} if r else None
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar cuadrilla: {exc}") from exc


def crear_cuadrilla_bd(nombre):
    """Valida e inserta una cuadrilla en dbo.Cuadrillas con ID CUA-2026-000XXX."""
    nombre_ok, err = _validar_texto_catalogo(nombre, "Nombre")
    if err:
        return None, [err]

    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute("SELECT 1 FROM dbo.Cuadrillas WHERE LOWER(Nombre) = ?", (nombre_ok.lower(),))
            if cur.fetchone():
                return None, [f"Ya existe una cuadrilla registrada con el nombre '{nombre_ok}'."]

            nuevo_id = generar_siguiente_id(cur, "Cuadrillas", "CUA", 2026)
            try:
                cur.execute("INSERT INTO dbo.Cuadrillas (id, Nombre) VALUES (?, ?)", (nuevo_id, nombre_ok))
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise
            return {"id": nuevo_id, "nombre": nombre_ok}, None
    except pyodbc.IntegrityError:
        return None, ["No se pudo guardar la cuadrilla porque el registro ya existe."]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al registrar cuadrilla en BD: {exc}") from exc


def actualizar_cuadrilla_bd(cid, nombre):
    """Actualiza el nombre de una cuadrilla existente en dbo.Cuadrillas."""
    cid_limpio = (cid or "").strip()
    nombre_ok, err = _validar_texto_catalogo(nombre, "Nombre")
    if err:
        return None, [err]

    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute("SELECT 1 FROM dbo.Cuadrillas WHERE id = ?", (cid_limpio,))
            if not cur.fetchone():
                return None, ["La cuadrilla seleccionada no existe en la base de datos."]

            cur.execute(
                "SELECT 1 FROM dbo.Cuadrillas WHERE LOWER(Nombre) = ? AND id <> ?",
                (nombre_ok.lower(), cid_limpio),
            )
            if cur.fetchone():
                return None, [f"Ya existe otra cuadrilla con el nombre '{nombre_ok}'."]

            try:
                cur.execute("UPDATE dbo.Cuadrillas SET Nombre = ? WHERE id = ?", (nombre_ok, cid_limpio))
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise
            return {"id": cid_limpio, "nombre": nombre_ok}, None
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al actualizar cuadrilla en BD: {exc}") from exc


# --- Procesos administrativos: Zonas y Emergencias -------------------------
def _parsear_fecha_hora(texto, etiqueta, obligatorio=False):
    """Convierte 'YYYY-MM-DDTHH:MM' o 'YYYY-MM-DD' en datetime; permite fechas pasadas."""
    limpio = (texto or "").strip()
    if not limpio:
        if obligatorio:
            return None, f"Debe indicar la {etiqueta}."
        return None, None
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(limpio, fmt), None
        except ValueError:
            continue
    return None, f"Formato de {etiqueta} no válido."


def _formatear_dt_input(valor):
    if isinstance(valor, datetime):
        return valor.strftime("%Y-%m-%dT%H:%M")
    return ""


def _formatear_dt_vista(valor):
    if isinstance(valor, datetime):
        return valor.strftime("%d/%m/%y %H:%M")
    return "-"


def listar_zonas_bd():
    """Devuelve todas las zonas de dbo.Zonas ordenadas alfabéticamente por nombre."""
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute("SELECT id, Nombre FROM dbo.Zonas ORDER BY Nombre")
            return [
                {"id": str(r[0]).strip(), "nombre": (r[1] or "").strip()}
                for r in cur.fetchall()
            ]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar zonas: {exc}") from exc


def _construir_emergencia(r):
    fi, ff = r[3], r[4]
    return {
        "id": str(r[0]).strip(),
        "tipo": (r[1] or "").strip(),
        "nombre_evento": (r[2] or "").strip(),
        "fecha_inicio": fi,
        "fecha_inicio_input": _formatear_dt_input(fi),
        "fecha_inicio_txt": _formatear_dt_vista(fi),
        "fecha_fin": ff,
        "fecha_fin_input": _formatear_dt_input(ff),
        "fecha_fin_txt": _formatear_dt_vista(ff) if ff else "En curso",
        "activa": ff is None,
        "zona": (r[5] or "").strip() if r[5] else "",
    }


def listar_emergencias_bd():
    """Devuelve todas las emergencias registradas en dbo.Emergencias."""
    consulta = """
        SELECT id, tipo, nombre_evento, fecha_inicio, fecha_fin, zona_vulnerable_afectada
        FROM dbo.Emergencias
        ORDER BY id DESC
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta)
            return [_construir_emergencia(r) for r in cur.fetchall()]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar emergencias: {exc}") from exc


def obtener_emergencia_bd(eid):
    eid_limpio = (eid or "").strip()
    if not eid_limpio:
        return None
    consulta = """
        SELECT id, tipo, nombre_evento, fecha_inicio, fecha_fin, zona_vulnerable_afectada
        FROM dbo.Emergencias
        WHERE id = ?
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta, (eid_limpio,))
            r = cur.fetchone()
            return _construir_emergencia(r) if r else None
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar emergencia: {exc}") from exc


def _validar_datos_emergencia(tipo, nombre_evento, fecha_inicio_dt, fecha_fin, zona):
    errores = []
    tipo_limpio = (tipo or "").strip().upper()
    if tipo_limpio not in TIPOS_EMERGENCIA:
        errores.append("El tipo solo puede ser COMUN, MAQUINARIA o RIO_ULUA.")

    nombre_ok, err = _validar_texto_catalogo(nombre_evento, "Nombre del evento")
    if err:
        errores.append(err)

    ff_dt, err = _parsear_fecha_hora(fecha_fin, "fecha de fin", obligatorio=False)
    if err:
        errores.append(err)

    if fecha_inicio_dt and ff_dt:
        inicio_min = fecha_inicio_dt.replace(second=0, microsecond=0)
        if ff_dt < inicio_min:
            errores.append("La fecha de fin no puede ser anterior a la fecha de inicio.")

    zona_limpia = (zona or "").strip() or None
    return (tipo_limpio, nombre_ok, fecha_inicio_dt, ff_dt, zona_limpia), errores


def crear_emergencia_bd(tipo, nombre_evento, fecha_inicio, fecha_fin, zona):
    """
    Valida e inserta una emergencia en dbo.Emergencias con ID EMR-2026-000XXX.
    La fecha de inicio siempre se captura automáticamente del servidor al crear la entrada;
    solo fecha_fin es editable (>= fecha de inicio).
    """
    fi_ahora = datetime.now()
    (tipo_ok, nombre_ok, fi_dt, ff_dt, zona_ok), errores = _validar_datos_emergencia(
        tipo, nombre_evento, fi_ahora, fecha_fin, zona
    )
    if errores:
        return None, errores

    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            if zona_ok:
                cur.execute("SELECT Nombre FROM dbo.Zonas WHERE Nombre = ?", (zona_ok,))
                zf = cur.fetchone()
                if not zf:
                    return None, ["Seleccione una zona válida de la lista."]
                zona_ok = (zf[0] or "").strip()

            nuevo_id = generar_siguiente_id(cur, "Emergencias", "EMR", 2026)
            try:
                cur.execute(
                    """
                    INSERT INTO dbo.Emergencias
                        (id, tipo, nombre_evento, fecha_inicio, fecha_fin, zona_vulnerable_afectada)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (nuevo_id, tipo_ok, nombre_ok, fi_dt, ff_dt, zona_ok),
                )
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise
            return {
                "id": nuevo_id,
                "tipo": tipo_ok,
                "nombre_evento": nombre_ok,
                "fecha_inicio": fi_dt,
                "fecha_fin": ff_dt,
                "zona": zona_ok or "",
            }, None
    except pyodbc.IntegrityError:
        return None, ["No se pudo guardar la emergencia por una restricción de la base de datos."]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al registrar emergencia en BD: {exc}") from exc


def actualizar_emergencia_bd(eid, tipo, nombre_evento, fecha_inicio, fecha_fin, zona):
    """Actualiza una emergencia existente conservando su fecha_inicio original; permite editar fecha_fin (>= fecha_inicio)."""
    eid_limpio = (eid or "").strip()
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute("SELECT id, fecha_inicio FROM dbo.Emergencias WHERE id = ?", (eid_limpio,))
            fila_em = cur.fetchone()
            if not fila_em:
                return None, ["La emergencia seleccionada no existe en la base de datos."]

            fi_original = fila_em[1]
            if not isinstance(fi_original, datetime):
                fi_original, _ = _parsear_fecha_hora(str(fi_original or ""), "fecha de inicio", obligatorio=False)
                fi_original = fi_original or datetime.now()

            (tipo_ok, nombre_ok, fi_dt, ff_dt, zona_ok), errores = _validar_datos_emergencia(
                tipo, nombre_evento, fi_original, fecha_fin, zona
            )
            if errores:
                return None, errores

            if zona_ok:
                cur.execute("SELECT Nombre FROM dbo.Zonas WHERE Nombre = ?", (zona_ok,))
                zf = cur.fetchone()
                if not zf:
                    return None, ["Seleccione una zona válida de la lista."]
                zona_ok = (zf[0] or "").strip()

            try:
                cur.execute(
                    """
                    UPDATE dbo.Emergencias
                    SET tipo = ?, nombre_evento = ?, fecha_inicio = ?, fecha_fin = ?, zona_vulnerable_afectada = ?
                    WHERE id = ?
                    """,
                    (tipo_ok, nombre_ok, fi_dt, ff_dt, zona_ok, eid_limpio),
                )
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise
            return {
                "id": eid_limpio,
                "tipo": tipo_ok,
                "nombre_evento": nombre_ok,
                "fecha_inicio": fi_dt,
                "fecha_fin": ff_dt,
                "zona": zona_ok or "",
            }, None
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al actualizar emergencia en BD: {exc}") from exc


# --- Procesos administrativos: Maquinarias desplegadas ---------------------
def listar_emergencias_maquinaria_bd():
    """Devuelve únicamente las emergencias con tipo = 'MAQUINARIA'."""
    consulta = """
        SELECT id, nombre_evento, zona_vulnerable_afectada, fecha_inicio, fecha_fin
        FROM dbo.Emergencias
        WHERE tipo = 'MAQUINARIA'
        ORDER BY id DESC
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta)
            return [
                {
                    "id": str(r[0]).strip(),
                    "nombre": (r[1] or "").strip(),
                    "zona": (r[2] or "").strip() if r[2] else "",
                    "activa": r[4] is None,
                }
                for r in cur.fetchall()
            ]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar emergencias de maquinaria: {exc}") from exc


def listar_maquinarias_desplegadas_bd():
    """Devuelve los despliegues registrados junto con nombre de emergencia y modelo."""
    consulta = """
        SELECT
            md.id,
            md.id_emergencia,
            e.nombre_evento,
            md.id_maquinaria,
            m.modelo,
            md.unidades_desplegadas
        FROM dbo.Maquinarias_desplegadas AS md
        INNER JOIN dbo.Emergencias AS e ON e.id = md.id_emergencia
        INNER JOIN dbo.Maquinarias AS m ON m.id = md.id_maquinaria
        ORDER BY md.id DESC
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta)
            return [
                {
                    "id": str(r[0]).strip(),
                    "id_emergencia": str(r[1]).strip(),
                    "emergencia": (r[2] or "").strip(),
                    "id_maquinaria": str(r[3]).strip(),
                    "maquinaria": (r[4] or "").strip(),
                    "unidades": int(r[5]),
                }
                for r in cur.fetchall()
            ]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar maquinarias desplegadas: {exc}") from exc


def obtener_maquinaria_desplegada_bd(mdid):
    mdid_limpio = (mdid or "").strip()
    if not mdid_limpio:
        return None
    consulta = """
        SELECT
            md.id,
            md.id_emergencia,
            e.nombre_evento,
            md.id_maquinaria,
            m.modelo,
            md.unidades_desplegadas
        FROM dbo.Maquinarias_desplegadas AS md
        INNER JOIN dbo.Emergencias AS e ON e.id = md.id_emergencia
        INNER JOIN dbo.Maquinarias AS m ON m.id = md.id_maquinaria
        WHERE md.id = ?
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta, (mdid_limpio,))
            r = cur.fetchone()
            if not r:
                return None
            return {
                "id": str(r[0]).strip(),
                "id_emergencia": str(r[1]).strip(),
                "emergencia": (r[2] or "").strip(),
                "id_maquinaria": str(r[3]).strip(),
                "maquinaria": (r[4] or "").strip(),
                "unidades": int(r[5]),
            }
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar despliegue de maquinaria: {exc}") from exc


def _validar_despliegue_basico(id_emergencia, id_maquinaria, unidades_txt):
    errores = []
    emr_id = (id_emergencia or "").strip()
    maq_id = (id_maquinaria or "").strip()
    if not emr_id:
        errores.append("Seleccione una emergencia válida de tipo MAQUINARIA.")
    if not maq_id:
        errores.append("Seleccione una maquinaria válida de la lista.")

    unidades = None
    txt = str(unidades_txt or "").strip()
    if not txt:
        errores.append("Ingrese la cantidad de unidades desplegadas.")
    else:
        try:
            unidades = int(txt)
            if unidades <= 0 or unidades >= 10:
                errores.append("Las unidades desplegadas deben ser un número positivo menor que 10 (entre 1 y 9).")
        except ValueError:
            errores.append("Las unidades desplegadas deben ser un número entero entre 1 y 9.")
    return (emr_id, maq_id, unidades), errores


def crear_maquinaria_desplegada_bd(id_emergencia, id_maquinaria, unidades_txt):
    """
    Valida e inserta un despliegue en dbo.Maquinarias_desplegadas con ID MDS-2026-000XXX.
    Exige emergencia tipo MAQUINARIA y total de unidades < 10 por emergencia.
    """
    (emr_id, maq_id, unidades), errores = _validar_despliegue_basico(id_emergencia, id_maquinaria, unidades_txt)
    if errores:
        return None, errores

    try:
        with db.conexion() as conn:
            cur = conn.cursor()

            cur.execute("SELECT id, tipo, nombre_evento FROM dbo.Emergencias WHERE id = ?", (emr_id,))
            ef = cur.fetchone()
            if not ef:
                return None, ["La emergencia seleccionada no existe en la base de datos."]
            if (ef[1] or "").strip().upper() != "MAQUINARIA":
                return None, ["Solo se puede desplegar maquinaria en emergencias de tipo MAQUINARIA."]

            cur.execute("SELECT id, modelo FROM dbo.Maquinarias WHERE id = ?", (maq_id,))
            mf = cur.fetchone()
            if not mf:
                return None, ["La maquinaria seleccionada no existe en la base de datos."]

            cur.execute(
                "SELECT COALESCE(SUM(unidades_desplegadas), 0) FROM dbo.Maquinarias_desplegadas WHERE id_emergencia = ?",
                (emr_id,),
            )
            total_actual = int(cur.fetchone()[0] or 0)
            if total_actual + unidades >= 10:
                disponibles = max(0, 9 - total_actual)
                return None, [
                    f"Esta emergencia ya tiene {total_actual} unidades desplegadas. "
                    f"El límite por emergencia es menor que 10 (disponibles: {disponibles})."
                ]

            nuevo_id = generar_siguiente_id(cur, "Maquinarias_desplegadas", "MDS", 2026)
            try:
                cur.execute(
                    """
                    INSERT INTO dbo.Maquinarias_desplegadas
                        (id, id_emergencia, id_maquinaria, unidades_desplegadas)
                    VALUES (?, ?, ?, ?)
                    """,
                    (nuevo_id, emr_id, maq_id, unidades),
                )
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise

            return {
                "id": nuevo_id,
                "id_emergencia": emr_id,
                "emergencia": (ef[2] or "").strip(),
                "id_maquinaria": maq_id,
                "maquinaria": (mf[1] or "").strip(),
                "unidades": unidades,
            }, None
    except pyodbc.IntegrityError:
        return None, ["No se pudo registrar el despliegue por una restricción de la base de datos."]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al registrar maquinaria desplegada: {exc}") from exc


def actualizar_maquinaria_desplegada_bd(mdid, id_emergencia, id_maquinaria, unidades_txt):
    """Actualiza un registro existente en dbo.Maquinarias_desplegadas validando el límite < 10."""
    mdid_limpio = (mdid or "").strip()
    (emr_id, maq_id, unidades), errores = _validar_despliegue_basico(id_emergencia, id_maquinaria, unidades_txt)
    if errores:
        return None, errores

    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute("SELECT 1 FROM dbo.Maquinarias_desplegadas WHERE id = ?", (mdid_limpio,))
            if not cur.fetchone():
                return None, ["El registro de despliegue seleccionado no existe."]

            cur.execute("SELECT id, tipo, nombre_evento FROM dbo.Emergencias WHERE id = ?", (emr_id,))
            ef = cur.fetchone()
            if not ef:
                return None, ["La emergencia seleccionada no existe en la base de datos."]
            if (ef[1] or "").strip().upper() != "MAQUINARIA":
                return None, ["Solo se puede desplegar maquinaria en emergencias de tipo MAQUINARIA."]

            cur.execute("SELECT id, modelo FROM dbo.Maquinarias WHERE id = ?", (maq_id,))
            mf = cur.fetchone()
            if not mf:
                return None, ["La maquinaria seleccionada no existe en la base de datos."]

            cur.execute(
                """
                SELECT COALESCE(SUM(unidades_desplegadas), 0)
                FROM dbo.Maquinarias_desplegadas
                WHERE id_emergencia = ? AND id <> ?
                """,
                (emr_id, mdid_limpio),
            )
            otros_actual = int(cur.fetchone()[0] or 0)
            if otros_actual + unidades >= 10:
                disponibles = max(0, 9 - otros_actual)
                return None, [
                    f"Esta emergencia ya tiene {otros_actual} unidades en otros despliegues. "
                    f"El límite por emergencia es menor que 10 (máximo para este registro: {disponibles})."
                ]

            try:
                cur.execute(
                    """
                    UPDATE dbo.Maquinarias_desplegadas
                    SET id_emergencia = ?, id_maquinaria = ?, unidades_desplegadas = ?
                    WHERE id = ?
                    """,
                    (emr_id, maq_id, unidades, mdid_limpio),
                )
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise

            return {
                "id": mdid_limpio,
                "id_emergencia": emr_id,
                "emergencia": (ef[2] or "").strip(),
                "id_maquinaria": maq_id,
                "maquinaria": (mf[1] or "").strip(),
                "unidades": unidades,
            }, None
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al actualizar maquinaria desplegada: {exc}") from exc


# --- Peticiones Ciudadanas (dbo.Denuncias + dbo.Actividad) y Mapa real -----
def _parsear_coordenada(valor, minimo, maximo, etiqueta):
    txt = str(valor or "").strip().replace(",", ".")
    if not txt:
        return None, f"Indique la {etiqueta} (toque el mapa para seleccionarla)."
    try:
        dec = Decimal(txt).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    except InvalidOperation:
        return None, f"La {etiqueta} debe ser un número decimal válido."
    if dec < Decimal(str(minimo)) or dec > Decimal(str(maximo)):
        return None, f"La {etiqueta} está fuera de rango ({minimo} a {maximo})."
    return dec, None


def crear_denuncia_bd(
    fecha_txt,
    id_categoria,
    id_zona,
    id_departamento,
    nombre_denunciante,
    contacto,
    lat_txt,
    lng_txt,
    referencia,
    descripcion,
):
    """
    Crea en una transacción atómica:
    1) dbo.Actividad (ACT-2026-000XXX, fecha_creacion=ahora, estado='Emitida')
    2) dbo.Denuncias (DEN-2026-000XXX, id_actividad=ACT-..., Estado='Emitida')
    La fecha siempre se captura automáticamente del servidor al momento de crear el registro.
    """
    errores = []
    fecha_dt = datetime.now()

    cat_id = (id_categoria or "").strip()
    if not cat_id:
        errores.append("Seleccione una categoría válida de la lista.")

    zona_id = (id_zona or "").strip()
    if not zona_id:
        errores.append("Seleccione una zona válida de la lista.")

    depto_id = (id_departamento or "").strip()

    nombre_raw = (nombre_denunciante or "").strip()
    if nombre_raw:
        nombre_limpio, err = validar_nombre_persona(nombre_raw, "Nombre del denunciante")
        if err:
            errores.append(err)
    else:
        nombre_limpio = None

    contacto_limpio, err = validar_telefono_hn(contacto, obligatorio=False)
    if err:
        errores.append(err)

    lat_dec, lng_dec, errs_coord = validar_coordenadas_municipio(lat_txt, lng_txt)
    errores.extend(errs_coord)

    ref_limpia, err = validar_texto_descriptivo(referencia, "La referencia del lugar", min_len=5, max_len=150, obligatorio=False)
    if err:
        errores.append(err)

    desc_limpia, err = validar_texto_descriptivo(descripcion, "La descripción de la queja", min_len=10, max_len=500, obligatorio=True)
    if err:
        errores.append(err)

    if errores:
        return None, errores

    estado_inicial = "Emitida"
    try:
        with db.conexion() as conn:
            cur = conn.cursor()

            cur.execute("SELECT id, Nombre, id_Departamento FROM dbo.Categorias WHERE id = ?", (cat_id,))
            cf = cur.fetchone()
            if not cf:
                return None, ["La categoría seleccionada no existe en la base de datos."]

            # El departamento SIEMPRE se deriva de la categoría (no manipulable)
            depto_id = str(cf[2]).strip()

            cur.execute("SELECT id, Nombre FROM dbo.Zonas WHERE id = ?", (zona_id,))
            zf = cur.fetchone()
            if not zf:
                return None, ["La zona seleccionada no existe en la base de datos."]

            cur.execute("SELECT id, Nombre FROM dbo.Departamentos WHERE id = ?", (depto_id,))
            df = cur.fetchone()
            if not df:
                return None, ["El departamento seleccionado no existe en la base de datos."]

            act_id = generar_siguiente_id(cur, "Actividad", "ACT", 2026)
            den_id = generar_siguiente_id(cur, "Denuncias", "DEN", 2026)

            try:
                cur.execute(
                    "INSERT INTO dbo.Actividad (id, fecha_creacion, estado) VALUES (?, ?, ?)",
                    (act_id, fecha_dt, estado_inicial),
                )
                cur.execute(
                    """
                    INSERT INTO dbo.Denuncias (
                        id, fecha, id_actividad, id_categoria, id_zona, id_departamento,
                        Nombre_denunciante, Contacto, Latitud, Longitud, Referencia, [Descripción], Estado
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        den_id, fecha_dt, act_id, cat_id, zona_id, depto_id,
                        nombre_limpio, contacto_limpio, lat_dec, lng_dec,
                        ref_limpia, desc_limpia, estado_inicial,
                    ),
                )
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise

            return {
                "id": den_id,
                "id_actividad": act_id,
                "estado": estado_inicial,
                "categoria": (cf[1] or "").strip(),
                "zona": (zf[1] or "").strip(),
                "departamento": (df[1] or "").strip(),
            }, None
    except pyodbc.IntegrityError:
        return None, ["No se pudo registrar la denuncia por una restricción de la base de datos."]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al registrar denuncia en BD: {exc}") from exc


def actualizar_estado_actividad_bd(id_actividad, nuevo_estado):
    """
    Actualiza el estado en dbo.Actividad y lo propaga en cascada a todas las tablas
    que comparten el mismo id_actividad (Denuncias, Incidencias, Orden_trabajo, Auditorias, Asignar_rutas).
    """
    act_id = (id_actividad or "").strip()
    estado_limpio = (nuevo_estado or "").strip()
    if not act_id:
        return False, "ID de actividad inválido."
    if not estado_limpio or len(estado_limpio) > 50:
        return False, "Seleccione un estado válido."

    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute("SELECT 1 FROM dbo.Actividad WHERE id = ?", (act_id,))
            if not cur.fetchone():
                return False, "La actividad indicada no existe."

            try:
                cur.execute("UPDATE dbo.Actividad SET estado = ? WHERE id = ?", (estado_limpio, act_id))
                cur.execute("UPDATE dbo.Denuncias SET Estado = ? WHERE id_actividad = ?", (estado_limpio, act_id))
                cur.execute("UPDATE dbo.Incidencias SET Estado = ? WHERE id_actividad = ?", (estado_limpio, act_id))
                cur.execute("UPDATE dbo.Orden_trabajo SET Estado = ? WHERE id_actividad = ?", (estado_limpio, act_id))
                cur.execute("UPDATE dbo.Auditorias SET Estado = ? WHERE id_actividad = ?", (estado_limpio, act_id))
                cur.execute(
                    """
                    UPDATE dbo.Asignar_rutas
                    SET Estado = ?
                    WHERE id_denuncia IN (SELECT id FROM dbo.Denuncias WHERE id_actividad = ?)
                    """,
                    (estado_limpio, act_id),
                )
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise
            return True, None
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al sincronizar estado de actividad: {exc}") from exc


def listar_actividades_mapa_bd(depto_nombre=None):
    """
    Devuelve los pins para el mapa a partir de dbo.Actividad + reportes asociados.
    El color y departamento del pin se rescatan desde Categorias.id_Departamento -> Departamentos.Codigod_de_color.
    """
    consulta = """
        SELECT
            a.id AS id_actividad,
            a.fecha_creacion,
            a.estado AS estado_actividad,
            COALESCE(inc.Latitud, den.Latitud) AS lat,
            COALESCE(inc.Longitud, den.Longitud) AS lng,
            cat.id AS id_categoria,
            cat.Nombre AS categoria,
            cat.Prioridad AS prioridad,
            d.id AS id_departamento,
            d.Nombre AS departamento,
            d.Codigod_de_color AS color,
            COALESCE(z.Nombre, 'Sin zona') AS zona,
            COALESCE(inc.[Descripción], den.[Descripción], '') AS descripcion,
            COALESCE(inc.Referencia, den.Referencia, '') AS referencia,
            LTRIM(RTRIM(CONCAT(COALESCE(u.Nombre, ''), ' ', COALESCE(u.Apellido, '')))) AS inspector,
            (SELECT COUNT(*) FROM dbo.Denuncias x WHERE x.id_actividad = a.id) AS n_denuncias,
            (SELECT COUNT(*) FROM dbo.Incidencias x WHERE x.id_actividad = a.id) AS n_incidencias,
            (SELECT COUNT(*) FROM dbo.Orden_trabajo x WHERE x.id_actividad = a.id) AS n_ordenes,
            (SELECT COUNT(*) FROM dbo.Auditorias x WHERE x.id_actividad = a.id) AS n_auditorias
        FROM dbo.Actividad AS a
        OUTER APPLY (
            SELECT TOP 1 * FROM dbo.Incidencias i WHERE i.id_actividad = a.id ORDER BY i.fecha DESC, i.id DESC
        ) AS inc
        OUTER APPLY (
            SELECT TOP 1 * FROM dbo.Denuncias dn WHERE dn.id_actividad = a.id ORDER BY dn.fecha DESC, dn.id DESC
        ) AS den
        INNER JOIN dbo.Categorias AS cat ON cat.id = COALESCE(inc.id_categoria, den.id_categoria)
        INNER JOIN dbo.Departamentos AS d ON d.id = cat.id_Departamento
        LEFT JOIN dbo.Zonas AS z ON z.id = COALESCE(inc.id_zona, den.id_zona)
        LEFT JOIN dbo.Usuarios AS u ON u.id = inc.id_inspector
        WHERE COALESCE(inc.Latitud, den.Latitud) IS NOT NULL
          AND COALESCE(inc.Longitud, den.Longitud) IS NOT NULL
        ORDER BY a.fecha_creacion DESC, a.id DESC
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta)
            filas = cur.fetchall()
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar pins del mapa: {exc}") from exc

    resultado = []
    filtro_depto = _normalizar_texto(depto_nombre) if depto_nombre else ""
    for r in filas:
        depto_txt = (r[9] or "").strip()
        if filtro_depto and _normalizar_texto(depto_txt) != filtro_depto:
            continue
        fc = r[1]
        fecha_iso = fc.strftime("%Y-%m-%d") if isinstance(fc, datetime) else str(fc or "")[:10]
        inspector_txt = (r[14] or "").strip() or "Sin asignar"
        resultado.append({
            "id": str(r[0]).strip(),
            "fecha": fecha_iso,
            "fecha_txt": _formatear_dt_vista(fc),
            "estado": (r[2] or "").strip(),
            "lat": float(r[3]),
            "lng": float(r[4]),
            "categoria_id": str(r[5]).strip(),
            "tipo": (r[6] or "").strip(),
            "prioridad": (r[7] or "").strip(),
            "depto_id": str(r[8]).strip(),
            "depto": depto_txt,
            "color": (r[10] or "#FF8C32").strip(),
            "zona": (r[11] or "Sin zona").strip(),
            "detalles": (r[12] or "").strip(),
            "referencia": (r[13] or "").strip(),
            "inspector": inspector_txt,
            "foto": None,
            "por_auditar": False,
            "conteos": {
                "denuncias": int(r[15] or 0),
                "incidencias": int(r[16] or 0),
                "ordenes": int(r[17] or 0),
                "auditorias": int(r[18] or 0),
            },
        })
    return resultado


def obtener_actividad_completa_bd(id_actividad):
    """
    Devuelve la actividad junto con TODOS los reportes asociados a su id_actividad:
    Denuncias, Incidencias, Orden_trabajo y Auditorias.
    """
    act_id = (id_actividad or "").strip()
    if not act_id:
        return None
    try:
        with db.conexion() as conn:
            cur = conn.cursor()

            cur.execute("SELECT id, fecha_creacion, estado FROM dbo.Actividad WHERE id = ?", (act_id,))
            af = cur.fetchone()
            if not af:
                return None

            cur.execute(
                """
                SELECT dn.id, dn.fecha, cat.Nombre, cat.Prioridad, d.id, d.Nombre, d.Codigod_de_color,
                       z.Nombre, dn.Nombre_denunciante, dn.Contacto, dn.Latitud, dn.Longitud,
                       dn.Referencia, dn.[Descripción], dn.Estado
                FROM dbo.Denuncias AS dn
                INNER JOIN dbo.Categorias AS cat ON cat.id = dn.id_categoria
                INNER JOIN dbo.Departamentos AS d ON d.id = cat.id_Departamento
                INNER JOIN dbo.Zonas AS z ON z.id = dn.id_zona
                WHERE dn.id_actividad = ?
                ORDER BY dn.fecha DESC, dn.id DESC
                """,
                (act_id,),
            )
            denuncias = [
                {
                    "id": str(r[0]).strip(),
                    "fecha_txt": _formatear_dt_vista(r[1]),
                    "categoria": (r[2] or "").strip(),
                    "prioridad": (r[3] or "").strip(),
                    "depto_id": str(r[4]).strip(),
                    "depto": (r[5] or "").strip(),
                    "color": (r[6] or "#FF8C32").strip(),
                    "zona": (r[7] or "").strip(),
                    "denunciante": (r[8] or "").strip() if r[8] else "Anónimo",
                    "contacto": (r[9] or "").strip() if r[9] else "-",
                    "lat": float(r[10]),
                    "lng": float(r[11]),
                    "referencia": (r[12] or "").strip() if r[12] else "-",
                    "descripcion": (r[13] or "").strip() if r[13] else "",
                    "estado": (r[14] or "").strip(),
                    "inspector_asignado_id": None,
                }
                for r in cur.fetchall()
            ]

            if denuncias:
                cur.execute(
                    """
                    SELECT ar.id_denuncia, ar.id_inspector
                    FROM dbo.Asignar_rutas AS ar
                    INNER JOIN dbo.Denuncias AS dn ON dn.id = ar.id_denuncia
                    WHERE dn.id_actividad = ?
                    ORDER BY ar.fecha_asignacion DESC, ar.id DESC
                    """,
                    (act_id,),
                )
                asignado_por_den = {}
                for f_did, f_iid in cur.fetchall():
                    key = str(f_did).strip()
                    if key not in asignado_por_den and f_iid:
                        asignado_por_den[key] = str(f_iid).strip()
                for d_item in denuncias:
                    d_item["inspector_asignado_id"] = asignado_por_den.get(d_item["id"])

            cur.execute(
                """
                SELECT i.id, i.fecha, cat.Nombre, cat.Prioridad, d.id, d.Nombre, d.Codigod_de_color,
                       COALESCE(z.Nombre, 'Sin zona'),
                       LTRIM(RTRIM(CONCAT(u.Nombre, ' ', u.Apellido))),
                       COALESCE(em.nombre_evento, '-'),
                       i.Latitud, i.Longitud, i.Referencia, i.[Descripción], i.Estado
                FROM dbo.Incidencias AS i
                INNER JOIN dbo.Categorias AS cat ON cat.id = i.id_categoria
                INNER JOIN dbo.Departamentos AS d ON d.id = cat.id_Departamento
                INNER JOIN dbo.Usuarios AS u ON u.id = i.id_inspector
                LEFT JOIN dbo.Zonas AS z ON z.id = i.id_zona
                LEFT JOIN dbo.Emergencias AS em ON em.id = i.id_emergencia
                WHERE i.id_actividad = ?
                ORDER BY i.fecha DESC, i.id DESC
                """,
                (act_id,),
            )
            incidencias = [
                {
                    "id": str(r[0]).strip(),
                    "fecha_txt": _formatear_dt_vista(r[1]),
                    "categoria": (r[2] or "").strip(),
                    "prioridad": (r[3] or "").strip(),
                    "depto_id": str(r[4]).strip(),
                    "depto": (r[5] or "").strip(),
                    "color": (r[6] or "#FF8C32").strip(),
                    "zona": (r[7] or "").strip(),
                    "inspector": (r[8] or "").strip(),
                    "emergencia": (r[9] or "-").strip(),
                    "lat": float(r[10]),
                    "lng": float(r[11]),
                    "referencia": (r[12] or "").strip() if r[12] else "-",
                    "descripcion": (r[13] or "").strip() if r[13] else "",
                    "estado": (r[14] or "").strip(),
                }
                for r in cur.fetchall()
            ]

            cur.execute(
                """
                SELECT f.id_incidencia, f.ruta_archivo
                FROM dbo.Incidencias_Fotos AS f
                INNER JOIN dbo.Incidencias AS i ON i.id = f.id_incidencia
                WHERE i.id_actividad = ?
                ORDER BY f.id
                """,
                (act_id,),
            )
            fotos_por_inc = {}
            for fid_inc, ruta_arch in cur.fetchall():
                key = str(fid_inc).strip()
                fotos_por_inc.setdefault(key, []).append((ruta_arch or "").strip())

            for inc_item in incidencias:
                inc_item["fotos"] = fotos_por_inc.get(inc_item["id"], [])

            cur.execute(
                """
                SELECT ot.id, ot.fecha,
                       LTRIM(RTRIM(CONCAT(u.Nombre, ' ', u.Apellido))),
                       c.Nombre, ot.Instrucciones, ot.[Descripción], ot.Estado
                FROM dbo.Orden_trabajo AS ot
                INNER JOIN dbo.Usuarios AS u ON u.id = ot.id_encargado
                INNER JOIN dbo.Cuadrillas AS c ON c.id = ot.id_cuadrilla
                WHERE ot.id_actividad = ?
                ORDER BY ot.fecha DESC, ot.id DESC
                """,
                (act_id,),
            )
            ordenes = [
                {
                    "id": str(r[0]).strip(),
                    "fecha_txt": _formatear_dt_vista(r[1]),
                    "encargado": (r[2] or "").strip(),
                    "cuadrilla": (r[3] or "").strip(),
                    "instrucciones": (r[4] or "").strip() if r[4] else "-",
                    "descripcion": (r[5] or "").strip() if r[5] else "-",
                    "estado": (r[6] or "").strip(),
                    "materiales": [],
                }
                for r in cur.fetchall()
            ]

            if ordenes:
                cur.execute(
                    """
                    SELECT mu.id, mu.id_orden, inv.Nombre, inv.Presentacion_cantidad,
                           inv.Unidad_medida, mu.cantidad
                    FROM dbo.Materiales_Usados AS mu
                    INNER JOIN dbo.Orden_trabajo AS ot ON ot.id = mu.id_orden
                    INNER JOIN dbo.Inventario AS inv ON inv.id = mu.id_inventario
                    WHERE ot.id_actividad = ?
                    ORDER BY mu.id
                    """,
                    (act_id,),
                )
                mat_por_orden = {}
                for mr in cur.fetchall():
                    pres = Decimal(str(mr[3]))
                    cant = Decimal(str(mr[5]))
                    total = (pres * cant).quantize(Decimal("0.01"))
                    mat_por_orden.setdefault(str(mr[1]).strip(), []).append({
                        "id": str(mr[0]).strip(),
                        "nombre": (mr[2] or "").strip(),
                        "presentacion": float(pres),
                        "unidad": (mr[4] or "").strip(),
                        "cantidad": int(cant) if cant == int(cant) else float(cant),
                        "total": float(total),
                    })
                for o in ordenes:
                    o["materiales"] = mat_por_orden.get(o["id"], [])

            cur.execute(
                """
                SELECT au.id, au.fecha,
                       LTRIM(RTRIM(CONCAT(u.Nombre, ' ', u.Apellido))),
                       au.Estado, au.[Observación]
                FROM dbo.Auditorias AS au
                INNER JOIN dbo.Usuarios AS u ON u.id = au.id_inspector
                WHERE au.id_actividad = ?
                ORDER BY au.fecha DESC, au.id DESC
                """,
                (act_id,),
            )
            auditorias = [
                {
                    "id": str(r[0]).strip(),
                    "fecha_txt": _formatear_dt_vista(r[1]),
                    "inspector": (r[2] or "").strip(),
                    "estado": (r[3] or "").strip(),
                    "observacion": (r[4] or "").strip() if r[4] else "-",
                    "fotos": [],
                }
                for r in cur.fetchall()
            ]

            if auditorias:
                cur.execute(
                    """
                    SELECT f.id_auditoria, f.ruta_archivo
                    FROM dbo.Auditorias_Fotos AS f
                    INNER JOIN dbo.Auditorias AS au ON au.id = f.id_auditoria
                    WHERE au.id_actividad = ?
                    ORDER BY f.id
                    """,
                    (act_id,),
                )
                fotos_por_aud = {}
                for fid_aud, ruta_arch in cur.fetchall():
                    key = str(fid_aud).strip()
                    fotos_por_aud.setdefault(key, []).append((ruta_arch or "").strip())
                for aud_item in auditorias:
                    aud_item["fotos"] = fotos_por_aud.get(aud_item["id"], [])

            estado_act = (af[2] or "").strip()
            fecha_inicio_txt = _formatear_dt_vista(af[1])
            resumen_cierre = None
            if _normalizar_texto(estado_act) == "terminado":
                aud_terminada = next(
                    (au for au in auditorias if _normalizar_texto(au["estado"]) == "terminado"),
                    None,
                )
                foto_antes = None
                for inc_item in reversed(incidencias):
                    if inc_item.get("fotos"):
                        foto_antes = inc_item["fotos"][0]
                        break
                foto_despues = None
                if aud_terminada and aud_terminada.get("fotos"):
                    foto_despues = aud_terminada["fotos"][0]
                else:
                    for aud_item in auditorias:
                        if aud_item.get("fotos"):
                            foto_despues = aud_item["fotos"][0]
                            break
                resumen_cierre = {
                    "fecha_inicio_txt": fecha_inicio_txt,
                    "fecha_fin_txt": aud_terminada["fecha_txt"] if aud_terminada else "-",
                    "auditoria_id": aud_terminada["id"] if aud_terminada else None,
                    "auditoria_inspector": aud_terminada["inspector"] if aud_terminada else None,
                    "auditoria_obs": aud_terminada["observacion"] if aud_terminada else None,
                    "foto_antes": foto_antes,
                    "foto_despues": foto_despues,
                }

            primero = incidencias[0] if incidencias else (denuncias[0] if denuncias else None)
            return {
                "id": str(af[0]).strip(),
                "fecha_txt": fecha_inicio_txt,
                "estado": estado_act,
                "depto_id": primero["depto_id"] if primero else None,
                "depto": primero["depto"] if primero else "Sin departamento",
                "color": primero["color"] if primero else "#FF8C32",
                "categoria": primero["categoria"] if primero else "-",
                "prioridad": primero["prioridad"] if primero else "-",
                "zona": primero["zona"] if primero else "-",
                "lat": primero["lat"] if primero else None,
                "lng": primero["lng"] if primero else None,
                "denuncias": denuncias,
                "incidencias": incidencias,
                "ordenes": ordenes,
                "auditorias": auditorias,
                "resumen_cierre": resumen_cierre,
            }
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar actividad completa: {exc}") from exc


# --- Asignar rutas (dbo.Asignar_rutas: Visitas por Denuncia y Protocolo) ----
def listar_denuncias_emitidas_bd():
    """Devuelve todas las denuncias cuyo Estado es 'Emitida' para asignar visita."""
    consulta = """
        SELECT
            dn.id,
            dn.fecha,
            dn.id_actividad,
            dn.id_categoria,
            cat.Nombre AS categoria,
            cat.Prioridad,
            dn.id_zona,
            z.Nombre AS zona,
            dn.id_departamento,
            d.Nombre AS departamento,
            dn.Nombre_denunciante,
            dn.Contacto,
            dn.Latitud,
            dn.Longitud,
            dn.Referencia,
            dn.[Descripción],
            dn.Estado
        FROM dbo.Denuncias AS dn
        INNER JOIN dbo.Categorias AS cat ON cat.id = dn.id_categoria
        INNER JOIN dbo.Zonas AS z ON z.id = dn.id_zona
        INNER JOIN dbo.Departamentos AS d ON d.id = dn.id_departamento
        WHERE dn.Estado = 'Emitida'
        ORDER BY dn.fecha DESC, dn.id DESC
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta)
            return [
                {
                    "id": str(r[0]).strip(),
                    "fecha_txt": _formatear_dt_vista(r[1]),
                    "id_actividad": str(r[2]).strip(),
                    "id_categoria": str(r[3]).strip(),
                    "categoria": (r[4] or "").strip(),
                    "prioridad": (r[5] or "").strip(),
                    "id_zona": str(r[6]).strip(),
                    "zona": (r[7] or "").strip(),
                    "id_departamento": str(r[8]).strip(),
                    "departamento": (r[9] or "").strip(),
                    "denunciante": (r[10] or "").strip() if r[10] else "Anónimo",
                    "contacto": (r[11] or "").strip() if r[11] else "-",
                    "lat": float(r[12]),
                    "lng": float(r[13]),
                    "referencia": (r[14] or "").strip() if r[14] else "",
                    "descripcion": (r[15] or "").strip() if r[15] else "",
                    "estado": (r[16] or "").strip(),
                }
                for r in cur.fetchall()
            ]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar denuncias emitidas: {exc}") from exc


def obtener_denuncia_bd(did):
    """Obtiene una denuncia específica por su ID."""
    did_limpio = (did or "").strip()
    if not did_limpio:
        return None
    consulta = """
        SELECT
            dn.id, dn.fecha, dn.id_actividad, dn.id_categoria, cat.Nombre, cat.Prioridad,
            dn.id_zona, z.Nombre, dn.id_departamento, d.Nombre,
            dn.Nombre_denunciante, dn.Contacto, dn.Latitud, dn.Longitud,
            dn.Referencia, dn.[Descripción], dn.Estado
        FROM dbo.Denuncias AS dn
        INNER JOIN dbo.Categorias AS cat ON cat.id = dn.id_categoria
        INNER JOIN dbo.Zonas AS z ON z.id = dn.id_zona
        INNER JOIN dbo.Departamentos AS d ON d.id = dn.id_departamento
        WHERE dn.id = ?
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta, (did_limpio,))
            r = cur.fetchone()
            if not r:
                return None
            return {
                "id": str(r[0]).strip(),
                "fecha_txt": _formatear_dt_vista(r[1]),
                "id_actividad": str(r[2]).strip(),
                "id_categoria": str(r[3]).strip(),
                "categoria": (r[4] or "").strip(),
                "prioridad": (r[5] or "").strip(),
                "id_zona": str(r[6]).strip(),
                "zona": (r[7] or "").strip(),
                "id_departamento": str(r[8]).strip(),
                "departamento": (r[9] or "").strip(),
                "denunciante": (r[10] or "").strip() if r[10] else "Anónimo",
                "contacto": (r[11] or "").strip() if r[11] else "-",
                "lat": Decimal(str(r[12])).quantize(Decimal("0.000001")),
                "lng": Decimal(str(r[13])).quantize(Decimal("0.000001")),
                "referencia": (r[14] or "").strip() if r[14] else "",
                "descripcion": (r[15] or "").strip() if r[15] else "",
                "estado": (r[16] or "").strip(),
            }
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar denuncia: {exc}") from exc


def listar_rutas_asignadas_bd():
    """Devuelve las rutas registradas en dbo.Asignar_rutas para consulta del administrador."""
    consulta = """
        SELECT
            ar.id,
            ar.tipo_ruta,
            ar.id_inspector,
            LTRIM(RTRIM(CONCAT(ui.Nombre, ' ', ui.Apellido))) AS inspector,
            ar.id_asignado_por,
            LTRIM(RTRIM(CONCAT(ua.Nombre, ' ', ua.Apellido))) AS asignado_por,
            ar.id_denuncia,
            ar.id_zona,
            COALESCE(z.Nombre, '-') AS zona,
            ar.Instrucciones,
            ar.fecha_programada,
            ar.fecha_asignacion,
            ar.Estado
        FROM dbo.Asignar_rutas AS ar
        INNER JOIN dbo.Usuarios AS ui ON ui.id = ar.id_inspector
        INNER JOIN dbo.Usuarios AS ua ON ua.id = ar.id_asignado_por
        LEFT JOIN dbo.Zonas AS z ON z.id = ar.id_zona
        ORDER BY ar.fecha_asignacion DESC, ar.id DESC
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta)
            return [
                {
                    "id": str(r[0]).strip(),
                    "tipo_ruta": (r[1] or "").strip(),
                    "id_inspector": str(r[2]).strip(),
                    "inspector": (r[3] or "").strip(),
                    "id_asignado_por": str(r[4]).strip(),
                    "asignado_por": (r[5] or "").strip(),
                    "id_denuncia": str(r[6]).strip() if r[6] else "",
                    "id_zona": str(r[7]).strip() if r[7] else "",
                    "zona": (r[8] or "-").strip(),
                    "instrucciones": (r[9] or "").strip() if r[9] else "",
                    "fecha_programada_txt": _formatear_dt_vista(r[10]),
                    "fecha_asignacion_txt": _formatear_dt_vista(r[11]),
                    "estado": (r[12] or "").strip(),
                }
                for r in cur.fetchall()
            ]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar rutas asignadas: {exc}") from exc


def asignar_visita_denuncia_bd(id_denuncia, id_inspector, id_asignado_por, instrucciones, fecha_programada_txt):
    """
    Inserta en dbo.Asignar_rutas con tipo_ruta='DENUNCIA' y Estado='Asignada' (ID RUT-2026-000XXX),
    rescatando id_zona, Latitud y Longitud de la denuncia, y actualiza Estado='Asignada'
    en dbo.Denuncias y dbo.Actividad dentro de la misma transacción.
    """
    errores = []
    did = (id_denuncia or "").strip()
    iid = (id_inspector or "").strip()
    aid_admin = (id_asignado_por or "").strip()
    instr_limpia = (instrucciones or "").strip()

    if not instr_limpia:
        errores.append("Las instrucciones no pueden estar vacías.")

    fp_dt, err = _parsear_fecha_hora(fecha_programada_txt, "fecha programada", obligatorio=True)
    if err:
        errores.append(err)
    elif fp_dt < datetime.now().replace(second=0, microsecond=0) - timedelta(minutes=5):
        errores.append("La fecha programada no puede ser una fecha u hora pasada.")

    if errores:
        return None, errores

    ahora = datetime.now()
    try:
        with db.conexion() as conn:
            cur = conn.cursor()

            cur.execute(
                """
                SELECT id, id_actividad, id_zona, Latitud, Longitud, Estado
                FROM dbo.Denuncias
                WHERE id = ?
                """,
                (did,),
            )
            df = cur.fetchone()
            if not df:
                return None, ["La denuncia seleccionada no existe."]
            if (df[5] or "").strip() != "Emitida":
                return None, [f"La denuncia {did} ya no está en estado 'Emitida' (estado actual: {df[5]})."]

            cur.execute("SELECT id, Rol, Nombre, Apellido FROM dbo.Usuarios WHERE id = ?", (iid,))
            uf = cur.fetchone()
            if not uf or mapear_rol_bd(uf[1]) != "inspector":
                return None, ["El usuario seleccionado no es un inspector válido."]

            id_actividad = str(df[1]).strip()
            id_zona = str(df[2]).strip()
            lat = df[3]
            lng = df[4]
            ruta_id = generar_siguiente_id(cur, "Asignar_rutas", "RUT", 2026)

            try:
                cur.execute(
                    """
                    INSERT INTO dbo.Asignar_rutas (
                        id, id_inspector, id_asignado_por, tipo_ruta,
                        id_denuncia, id_zona, Latitud, Longitud,
                        Instrucciones, fecha_programada, fecha_asignacion, Estado
                    )
                    VALUES (?, ?, ?, 'DENUNCIA', ?, ?, ?, ?, ?, ?, ?, 'Asignada')
                    """,
                    (
                        ruta_id, iid, aid_admin,
                        did, id_zona, lat, lng,
                        instr_limpia, fp_dt, ahora,
                    ),
                )
                cur.execute("UPDATE dbo.Denuncias SET Estado = 'Asignada' WHERE id_actividad = ?", (id_actividad,))
                cur.execute("UPDATE dbo.Actividad SET estado = 'Asignada' WHERE id = ?", (id_actividad,))
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise

            inspector_nom = " ".join(p for p in ((uf[2] or "").strip(), (uf[3] or "").strip()) if p)
            return {
                "id": ruta_id,
                "id_denuncia": did,
                "id_actividad": id_actividad,
                "id_inspector": iid,
                "inspector": inspector_nom,
                "estado": "Asignada",
            }, None
    except pyodbc.IntegrityError:
        return None, ["No se pudo registrar la visita por una restricción de la base de datos."]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al asignar visita en BD: {exc}") from exc


def asignar_ruta_protocolo_bd(id_inspector, id_asignado_por, id_zona, fecha_programada_txt, instrucciones=""):
    """
    Inserta en dbo.Asignar_rutas con tipo_ruta='PROTOCOLO' y Estado='Asignada' (ID RUT-2026-000XXX).
    No actualiza Denuncias ni Actividad.
    """
    errores = []
    iid = (id_inspector or "").strip()
    aid_admin = (id_asignado_por or "").strip()
    zid = (id_zona or "").strip()
    instr_limpia = (instrucciones or "").strip() or None

    if not zid:
        errores.append("Seleccione una zona válida de la lista.")

    fp_dt, err = _parsear_fecha_hora(fecha_programada_txt, "fecha programada", obligatorio=True)
    if err:
        errores.append(err)
    elif fp_dt < datetime.now().replace(second=0, microsecond=0) - timedelta(minutes=5):
        errores.append("La fecha programada no puede ser una fecha u hora pasada.")

    if errores:
        return None, errores

    ahora = datetime.now()
    try:
        with db.conexion() as conn:
            cur = conn.cursor()

            cur.execute("SELECT id, Rol, Nombre, Apellido FROM dbo.Usuarios WHERE id = ?", (iid,))
            uf = cur.fetchone()
            if not uf or mapear_rol_bd(uf[1]) != "inspector":
                return None, ["El usuario seleccionado no es un inspector válido."]

            cur.execute("SELECT id, Nombre FROM dbo.Zonas WHERE id = ?", (zid,))
            zf = cur.fetchone()
            if not zf:
                return None, ["La zona seleccionada no existe en la base de datos."]

            ruta_id = generar_siguiente_id(cur, "Asignar_rutas", "RUT", 2026)

            try:
                cur.execute(
                    """
                    INSERT INTO dbo.Asignar_rutas (
                        id, id_inspector, id_asignado_por, tipo_ruta,
                        id_denuncia, id_zona, Latitud, Longitud,
                        Instrucciones, fecha_programada, fecha_asignacion, Estado
                    )
                    VALUES (?, ?, ?, 'PROTOCOLO', NULL, ?, NULL, NULL, ?, ?, ?, 'Asignada')
                    """,
                    (
                        ruta_id, iid, aid_admin,
                        zid, instr_limpia, fp_dt, ahora,
                    ),
                )
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise

            inspector_nom = " ".join(p for p in ((uf[2] or "").strip(), (uf[3] or "").strip()) if p)
            return {
                "id": ruta_id,
                "id_inspector": iid,
                "inspector": inspector_nom,
                "id_zona": zid,
                "zona": (zf[1] or "").strip(),
                "estado": "Asignada",
            }, None
    except pyodbc.IntegrityError:
        return None, ["No se pudo registrar la ruta de protocolo por una restricción de la base de datos."]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al asignar ruta de protocolo en BD: {exc}") from exc


# --- Inspector: Notificaciones, Rutas asignadas, Rutas_completas e Incidencias ---
def listar_notificaciones_inspector_bd(id_inspector):
    """
    Devuelve las rutas ('Asignada') y auditorías ('Pendiente'/'Asignada') pendientes
    del inspector para mostrar en la burbuja de notificaciones del navbar.
    """
    iid = (id_inspector or "").strip()
    if not iid:
        return []
    items = []
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT ar.id, ar.tipo_ruta, COALESCE(z.Nombre, ''), ar.fecha_asignacion
                FROM dbo.Asignar_rutas AS ar
                LEFT JOIN dbo.Zonas AS z ON z.id = ar.id_zona
                WHERE ar.id_inspector = ? AND ar.Estado = 'Asignada'
                ORDER BY ar.fecha_asignacion DESC, ar.id DESC
                """,
                (iid,),
            )
            for r in cur.fetchall():
                rid = str(r[0]).strip()
                items.append({
                    "clase": "ruta",
                    "id": rid,
                    "tipo": (r[1] or "").strip(),
                    "zona": (r[2] or "").strip(),
                    "fecha_txt": _formatear_dt_vista(r[3]),
                    "texto": f"Se asignó la ruta: {rid}",
                })

            cur.execute(
                """
                SELECT au.id, au.id_actividad, au.fecha
                FROM dbo.Auditorias AS au
                WHERE au.id_inspector = ? AND au.Estado IN ('Pendiente', 'Asignada')
                ORDER BY au.fecha DESC, au.id DESC
                """,
                (iid,),
            )
            for r in cur.fetchall():
                auid = str(r[0]).strip()
                items.append({
                    "clase": "auditoria",
                    "id": auid,
                    "id_actividad": str(r[1]).strip(),
                    "tipo": "AUDITORÍA",
                    "zona": "",
                    "fecha_txt": _formatear_dt_vista(r[2]),
                    "texto": f"Se asignó la auditoría: {auid}",
                })

            # Notificación cuando un departamento ya creó una orden de trabajo sobre una incidencia del inspector
            cur.execute(
                """
                SELECT ot.id, i.id, ot.id_actividad, c.Nombre, ot.fecha, ot.Estado
                FROM dbo.Orden_trabajo AS ot
                INNER JOIN dbo.Incidencias AS i ON i.id_actividad = ot.id_actividad
                INNER JOIN dbo.Cuadrillas AS c ON c.id = ot.id_cuadrilla
                WHERE i.id_inspector = ? AND ot.Estado IN ('En proceso', 'Trabajando')
                ORDER BY ot.fecha DESC, ot.id DESC
                """,
                (iid,),
            )
            vistas_act = set()
            for r in cur.fetchall():
                oid = str(r[0]).strip()
                inc_id = str(r[1]).strip()
                aid = str(r[2]).strip()
                if aid in vistas_act:
                    continue
                vistas_act.add(aid)
                cuadrilla = (r[3] or "").strip()
                est_ot = (r[5] or "En proceso").strip()
                items.append({
                    "clase": "seguimiento",
                    "id": oid,
                    "id_actividad": aid,
                    "tipo": est_ot.upper(),
                    "zona": cuadrilla,
                    "fecha_txt": _formatear_dt_vista(r[4]),
                    "texto": f"Ya están trabajando en tu reporte: {inc_id}",
                })
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar notificaciones del inspector: {exc}") from exc
    return items


def listar_notificaciones_empleado_bd(id_departamento):
    """
    Devuelve las incidencias del departamento del empleado que aún no tienen
    una orden de trabajo creada, para mostrarlas en la burbuja de notificaciones.
    """
    dep_id = (id_departamento or "").strip()
    if not dep_id:
        return []
    consulta = """
        SELECT
            i.id,
            i.id_actividad,
            cat.Nombre AS categoria,
            COALESCE(z.Nombre, 'Sin zona') AS zona,
            i.fecha
        FROM dbo.Incidencias AS i
        INNER JOIN dbo.Categorias AS cat ON cat.id = i.id_categoria
        LEFT JOIN dbo.Zonas AS z ON z.id = i.id_zona
        WHERE cat.id_Departamento = ?
          AND NOT EXISTS (
              SELECT 1 FROM dbo.Orden_trabajo AS ot WHERE ot.id_actividad = i.id_actividad
          )
        ORDER BY i.fecha DESC, i.id DESC
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta, (dep_id,))
            items = []
            for r in cur.fetchall():
                inc_id = str(r[0]).strip()
                items.append({
                    "clase": "incidencia",
                    "id": inc_id,
                    "id_actividad": str(r[1]).strip(),
                    "tipo": (r[2] or "").strip(),
                    "zona": (r[3] or "").strip(),
                    "fecha_txt": _formatear_dt_vista(r[4]),
                    "texto": f"Nueva incidencia sin orden: {inc_id}",
                })
            return items
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar notificaciones del empleado: {exc}") from exc


def listar_rutas_inspector_bd(id_inspector, terminadas=False):
    """
    Devuelve las rutas de un inspector desde dbo.Asignar_rutas:
    - terminadas=False: Estado = 'Asignada'
    - terminadas=True:  Estado = 'Completado' junto con su reporte y fotos
    """
    iid = (id_inspector or "").strip()
    if not iid:
        return []
    estado_objetivo = "Completado" if terminadas else "Asignada"
    consulta = """
        SELECT
            ar.id,
            ar.tipo_ruta,
            ar.id_inspector,
            ar.id_denuncia,
            ar.id_zona,
            COALESCE(z.Nombre, '-') AS zona,
            ar.Latitud,
            ar.Longitud,
            ar.Instrucciones,
            ar.fecha_programada,
            ar.fecha_asignacion,
            ar.Estado,
            dn.id_actividad,
            cat.Nombre AS categoria,
            d.Nombre AS departamento,
            dn.[Descripción] AS desc_denuncia
        FROM dbo.Asignar_rutas AS ar
        LEFT JOIN dbo.Zonas AS z ON z.id = ar.id_zona
        LEFT JOIN dbo.Denuncias AS dn ON dn.id = ar.id_denuncia
        LEFT JOIN dbo.Categorias AS cat ON cat.id = dn.id_categoria
        LEFT JOIN dbo.Departamentos AS d ON d.id = dn.id_departamento
        WHERE ar.id_inspector = ? AND ar.Estado = ?
        ORDER BY ar.fecha_programada ASC, ar.id DESC
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta, (iid, estado_objetivo))
            filas = cur.fetchall()

            rutas = []
            for r in filas:
                item = {
                    "id": str(r[0]).strip(),
                    "tipo_ruta": (r[1] or "").strip(),
                    "id_inspector": str(r[2]).strip(),
                    "id_denuncia": str(r[3]).strip() if r[3] else "",
                    "id_zona": str(r[4]).strip() if r[4] else "",
                    "zona": (r[5] or "-").strip(),
                    "lat": float(r[6]) if r[6] is not None else None,
                    "lng": float(r[7]) if r[7] is not None else None,
                    "instrucciones": (r[8] or "").strip() if r[8] else "",
                    "fecha_programada_txt": _formatear_dt_vista(r[9]),
                    "fecha_asignacion_txt": _formatear_dt_vista(r[10]),
                    "estado": (r[11] or "").strip(),
                    "id_actividad": str(r[12]).strip() if r[12] else "",
                    "categoria": (r[13] or "").strip() if r[13] else "",
                    "departamento": (r[14] or "").strip() if r[14] else "",
                    "desc_denuncia": (r[15] or "").strip() if r[15] else "",
                    "reporte_id": "",
                    "resultado": "",
                    "fecha_completado_txt": "",
                    "fotos": [],
                }
                rutas.append(item)

            if terminadas and rutas:
                # Adjuntar detalle de Rutas_completas + fotos (para PROTOCOLO)
                cur.execute(
                    """
                    SELECT rc.id, rc.id_ruta, rc.Latitud, rc.Longitud, rc.[Descripción], rc.fecha_registro
                    FROM dbo.Rutas_completas AS rc
                    WHERE rc.id_inspector = ?
                    """,
                    (iid,),
                )
                rc_por_ruta = {}
                for row in cur.fetchall():
                    rc_por_ruta[str(row[1]).strip()] = {
                        "id": str(row[0]).strip(),
                        "lat": float(row[2]),
                        "lng": float(row[3]),
                        "descripcion": (row[4] or "").strip() if row[4] else "",
                        "fecha_txt": _formatear_dt_vista(row[5]),
                    }

                cur.execute(
                    """
                    SELECT f.id_ruta_completa, f.ruta_archivo
                    FROM dbo.Rutas_completas_fotos AS f
                    INNER JOIN dbo.Rutas_completas AS rc ON rc.id = f.id_ruta_completa
                    WHERE rc.id_inspector = ?
                    ORDER BY f.id
                    """,
                    (iid,),
                )
                fotos_rc = {}
                for rcid, path in cur.fetchall():
                    fotos_rc.setdefault(str(rcid).strip(), []).append((path or "").strip())

                # Adjuntar detalle de Incidencias + fotos (para DENUNCIA)
                cur.execute(
                    """
                    SELECT i.id, i.id_actividad, i.[Descripción], i.fecha
                    FROM dbo.Incidencias AS i
                    WHERE i.id_inspector = ?
                    ORDER BY i.fecha DESC, i.id DESC
                    """,
                    (iid,),
                )
                inc_por_act = {}
                for row in cur.fetchall():
                    aid = str(row[1]).strip()
                    if aid not in inc_por_act:
                        inc_por_act[aid] = {
                            "id": str(row[0]).strip(),
                            "descripcion": (row[2] or "").strip() if row[2] else "",
                            "fecha_txt": _formatear_dt_vista(row[3]),
                        }

                cur.execute(
                    """
                    SELECT f.id_incidencia, f.ruta_archivo
                    FROM dbo.Incidencias_Fotos AS f
                    INNER JOIN dbo.Incidencias AS i ON i.id = f.id_incidencia
                    WHERE i.id_inspector = ?
                    ORDER BY f.id
                    """,
                    (iid,),
                )
                fotos_inc = {}
                for inc_id, path in cur.fetchall():
                    fotos_inc.setdefault(str(inc_id).strip(), []).append((path or "").strip())

                for item in rutas:
                    if item["tipo_ruta"] == "PROTOCOLO" and item["id"] in rc_por_ruta:
                        rc = rc_por_ruta[item["id"]]
                        item["reporte_id"] = rc["id"]
                        item["resultado"] = rc["descripcion"]
                        item["fecha_completado_txt"] = rc["fecha_txt"]
                        item["lat"] = rc["lat"]
                        item["lng"] = rc["lng"]
                        item["fotos"] = fotos_rc.get(rc["id"], [])
                    elif item["tipo_ruta"] == "DENUNCIA" and item["id_actividad"] in inc_por_act:
                        inc = inc_por_act[item["id_actividad"]]
                        item["reporte_id"] = inc["id"]
                        item["resultado"] = inc["descripcion"]
                        item["fecha_completado_txt"] = inc["fecha_txt"]
                        item["fotos"] = fotos_inc.get(inc["id"], [])
            return rutas
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar rutas del inspector: {exc}") from exc


def obtener_ruta_asignada_bd(rid):
    """Obtiene una ruta específica de dbo.Asignar_rutas (con su denuncia si es tipo DENUNCIA)."""
    rid_limpio = (rid or "").strip()
    if not rid_limpio:
        return None
    consulta = """
        SELECT
            ar.id, ar.tipo_ruta, ar.id_inspector, ar.id_asignado_por,
            ar.id_denuncia, ar.id_zona, COALESCE(z.Nombre, '-') AS zona,
            ar.Latitud, ar.Longitud, ar.Instrucciones,
            ar.fecha_programada, ar.fecha_asignacion, ar.Estado
        FROM dbo.Asignar_rutas AS ar
        LEFT JOIN dbo.Zonas AS z ON z.id = ar.id_zona
        WHERE ar.id = ?
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta, (rid_limpio,))
            r = cur.fetchone()
            if not r:
                return None
            ruta = {
                "id": str(r[0]).strip(),
                "tipo_ruta": (r[1] or "").strip(),
                "id_inspector": str(r[2]).strip(),
                "id_asignado_por": str(r[3]).strip(),
                "id_denuncia": str(r[4]).strip() if r[4] else "",
                "id_zona": str(r[5]).strip() if r[5] else "",
                "zona": (r[6] or "-").strip(),
                "lat": float(r[7]) if r[7] is not None else None,
                "lng": float(r[8]) if r[8] is not None else None,
                "instrucciones": (r[9] or "").strip() if r[9] else "",
                "fecha_programada_txt": _formatear_dt_vista(r[10]),
                "fecha_asignacion_txt": _formatear_dt_vista(r[11]),
                "estado": (r[12] or "").strip(),
            }
            return ruta
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar ruta asignada: {exc}") from exc


def completar_ruta_protocolo_bd(id_ruta, id_inspector, lat_txt, lng_txt, descripcion, rutas_fotos):
    """
    Registra el cierre de una ruta tipo PROTOCOLO en dbo.Rutas_completas (RCP-2026-000XXX),
    guarda todas las fotos en dbo.Rutas_completas_fotos (RCF-2026-000XXX) y actualiza
    dbo.Asignar_rutas.Estado = 'Completado' en una transacción atómica.
    """
    errores = []
    rid = (id_ruta or "").strip()
    iid = (id_inspector or "").strip()

    lat_dec, err = _parsear_coordenada(lat_txt, -90, 90, "latitud")
    if err:
        errores.append(err)
    lng_dec, err = _parsear_coordenada(lng_txt, -180, 180, "longitud")
    if err:
        errores.append(err)

    desc_limpia = (descripcion or "").strip()
    if len(desc_limpia) < 5:
        errores.append("Escriba una descripción del recorrido realizado (mínimo 5 caracteres).")

    if errores:
        return None, errores

    ahora = datetime.now()
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT id, id_inspector, tipo_ruta, Estado FROM dbo.Asignar_rutas WHERE id = ?",
                (rid,),
            )
            rf = cur.fetchone()
            if not rf:
                return None, ["La ruta seleccionada no existe."]
            if str(rf[1]).strip() != iid:
                return None, ["No tiene permiso para completar una ruta de otro inspector."]
            if (rf[2] or "").strip().upper() != "PROTOCOLO":
                return None, ["Esta ruta no es de tipo PROTOCOLO."]
            if (rf[3] or "").strip() != "Asignada":
                return None, ["Esta ruta ya fue completada anteriormente."]

            rcp_id = generar_siguiente_id(cur, "Rutas_completas", "RCP", 2026)

            try:
                cur.execute(
                    """
                    INSERT INTO dbo.Rutas_completas
                        (id, id_ruta, id_inspector, Latitud, Longitud, [Descripción], fecha_registro)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (rcp_id, rid, iid, lat_dec, lng_dec, desc_limpia, ahora),
                )

                fotos_ids = []
                for ruta_arch in rutas_fotos or []:
                    rcf_id = generar_siguiente_id(cur, "Rutas_completas_fotos", "RCF", 2026)
                    cur.execute(
                        """
                        INSERT INTO dbo.Rutas_completas_fotos
                            (id, id_ruta_completa, ruta_archivo, fecha_subida)
                        VALUES (?, ?, ?, ?)
                        """,
                        (rcf_id, rcp_id, ruta_arch, ahora),
                    )
                    fotos_ids.append(rcf_id)

                cur.execute("UPDATE dbo.Asignar_rutas SET Estado = 'Completado' WHERE id = ?", (rid,))
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise

            return {
                "id": rcp_id,
                "id_ruta": rid,
                "fotos": fotos_ids,
            }, None
    except pyodbc.IntegrityError:
        return None, ["Esta ruta ya tiene un cierre registrado en Rutas_completas."]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al completar ruta de protocolo: {exc}") from exc


def completar_ruta_denuncia_bd(
    id_ruta,
    id_inspector,
    es_emergencia,
    id_emergencia,
    referencia,
    descripcion,
    rutas_fotos,
):
    """
    Registra una Incidencia (INC-2026-000XXX) heredando los datos de la Denuncia vinculada a la ruta,
    guarda las fotos en dbo.Incidencias_Fotos (IFT-2026-000XXX), marca Asignar_rutas como 'Completado'
    y actualiza Actividad y Denuncias a 'Visitado' en una transacción atómica.
    """
    errores = []
    rid = (id_ruta or "").strip()
    iid = (id_inspector or "").strip()
    es_emr_raw = (es_emergencia or "no").strip().lower()
    if es_emr_raw not in ("si", "no"):
        errores.append("El campo '¿Es emergencia?' solo admite 'Sí' o 'No'.")
    es_emr = es_emr_raw == "si"
    emr_id = (id_emergencia or "").strip() if es_emr else None

    if es_emr and not emr_id:
        errores.append("Seleccionó que es una emergencia: busque y elija el nombre de la emergencia.")

    ref_txt, err = validar_texto_descriptivo(referencia, "La referencia del lugar", min_len=5, max_len=150, obligatorio=False)
    if err:
        errores.append(err)

    desc_txt, err = validar_texto_descriptivo(descripcion, "La descripción de la inspección", min_len=10, max_len=500, obligatorio=False)
    if err:
        errores.append(err)

    if errores:
        return None, errores

    ahora = datetime.now()
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT id, id_inspector, tipo_ruta, id_denuncia, Estado FROM dbo.Asignar_rutas WHERE id = ?",
                (rid,),
            )
            rf = cur.fetchone()
            if not rf:
                return None, ["La ruta seleccionada no existe."]
            if str(rf[1]).strip() != iid:
                return None, ["No tiene permiso para completar una ruta de otro inspector."]
            if (rf[2] or "").strip().upper() != "DENUNCIA" or not rf[3]:
                return None, ["Esta ruta no está vinculada a una denuncia."]
            if (rf[4] or "").strip() != "Asignada":
                return None, ["Esta ruta ya fue completada anteriormente."]

            did = str(rf[3]).strip()
            cur.execute(
                """
                SELECT id_actividad, id_departamento, id_categoria, id_zona,
                       Latitud, Longitud, Referencia, [Descripción]
                FROM dbo.Denuncias
                WHERE id = ?
                """,
                (did,),
            )
            df = cur.fetchone()
            if not df:
                return None, ["La denuncia vinculada a esta ruta no existe."]

            if emr_id:
                cur.execute("SELECT 1 FROM dbo.Emergencias WHERE id = ?", (emr_id,))
                if not cur.fetchone():
                    return None, ["La emergencia seleccionada no existe en la base de datos."]

            id_actividad = str(df[0]).strip()
            id_departamento = str(df[1]).strip()
            id_categoria = str(df[2]).strip()
            id_zona = str(df[3]).strip() if df[3] else None
            lat = df[4]
            lng = df[5]
            ref_final = ref_txt if ref_txt else ((df[6] or "").strip() or None)
            desc_final = desc_txt if desc_txt else ((df[7] or "").strip() or None)

            inc_id = generar_siguiente_id(cur, "Incidencias", "INC", 2026)

            try:
                cur.execute(
                    """
                    INSERT INTO dbo.Incidencias (
                        id, id_inspector, id_emergencia, id_actividad,
                        id_departamento, id_categoria, id_zona,
                        Latitud, Longitud, Referencia, [Descripción], Estado, fecha
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Visitado', ?)
                    """,
                    (
                        inc_id, iid, emr_id, id_actividad,
                        id_departamento, id_categoria, id_zona,
                        lat, lng, ref_final, desc_final, ahora,
                    ),
                )

                fotos_ids = []
                for ruta_arch in rutas_fotos or []:
                    ift_id = generar_siguiente_id(cur, "Incidencias_Fotos", "IFT", 2026)
                    cur.execute(
                        """
                        INSERT INTO dbo.Incidencias_Fotos (id, id_incidencia, ruta_archivo)
                        VALUES (?, ?, ?)
                        """,
                        (ift_id, inc_id, ruta_arch),
                    )
                    fotos_ids.append(ift_id)

                cur.execute("UPDATE dbo.Asignar_rutas SET Estado = 'Completado' WHERE id = ?", (rid,))
                cur.execute("UPDATE dbo.Actividad SET estado = 'Visitado' WHERE id = ?", (id_actividad,))
                cur.execute("UPDATE dbo.Denuncias SET Estado = 'Visitado' WHERE id_actividad = ?", (id_actividad,))
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise

            return {
                "id": inc_id,
                "id_ruta": rid,
                "id_actividad": id_actividad,
                "fotos": fotos_ids,
            }, None
    except pyodbc.IntegrityError:
        return None, ["No se pudo registrar la incidencia por una restricción de la base de datos."]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al registrar incidencia desde ruta: {exc}") from exc


def crear_incidencia_directa_bd(
    id_inspector,
    es_emergencia,
    id_emergencia,
    id_categoria,
    id_zona,
    lat_txt,
    lng_txt,
    referencia,
    descripcion,
    rutas_fotos,
):
    """
    Crea una incidencia directa (sin denuncia previa) en una transacción atómica:
    1) dbo.Actividad (ACT-2026-000XXX, estado='Visitado')
    2) dbo.Incidencias (INC-2026-000XXX, id_departamento resuelto desde Categorias)
    3) dbo.Incidencias_Fotos (IFT-2026-000XXX por cada foto)
    """
    errores = []
    iid = (id_inspector or "").strip()
    es_emr_raw = (es_emergencia or "no").strip().lower()
    if es_emr_raw not in ("si", "no"):
        errores.append("El campo '¿Es emergencia?' solo admite 'Sí' o 'No'.")
    es_emr = es_emr_raw == "si"
    emr_id = (id_emergencia or "").strip() if es_emr else None

    if es_emr and not emr_id:
        errores.append("Seleccionó que es una emergencia: busque y elija el nombre de la emergencia.")

    cat_id = (id_categoria or "").strip()
    if not cat_id:
        errores.append("Seleccione una categoría de la lista.")

    zona_id = (id_zona or "").strip()
    if not zona_id:
        errores.append("Seleccione una zona válida de la lista.")

    lat_dec, lng_dec, errs_coord = validar_coordenadas_municipio(lat_txt, lng_txt)
    errores.extend(errs_coord)

    ref_limpia, err = validar_texto_descriptivo(referencia, "La referencia del lugar", min_len=5, max_len=150, obligatorio=True)
    if err:
        errores.append(err)

    desc_limpia, err = validar_texto_descriptivo(descripcion, "La descripción de la incidencia", min_len=20, max_len=500, obligatorio=True)
    if err:
        errores.append(err)

    if not rutas_fotos:
        errores.append("Debe adjuntar al menos una fotografía de evidencia (.jpg o .png).")

    if errores:
        return None, errores

    ahora = datetime.now()
    estado_inicial = "Visitado"
    try:
        with db.conexion() as conn:
            cur = conn.cursor()

            cur.execute("SELECT id, Nombre, id_Departamento FROM dbo.Categorias WHERE id = ?", (cat_id,))
            cf = cur.fetchone()
            if not cf:
                return None, ["La categoría seleccionada no existe en la base de datos."]
            depto_id = str(cf[2]).strip()

            cur.execute("SELECT id, Nombre FROM dbo.Zonas WHERE id = ?", (zona_id,))
            zf = cur.fetchone()
            if not zf:
                return None, ["La zona seleccionada no existe en la base de datos."]

            if emr_id:
                cur.execute("SELECT 1 FROM dbo.Emergencias WHERE id = ?", (emr_id,))
                if not cur.fetchone():
                    return None, ["La emergencia seleccionada no existe en la base de datos."]

            act_id = generar_siguiente_id(cur, "Actividad", "ACT", 2026)
            inc_id = generar_siguiente_id(cur, "Incidencias", "INC", 2026)

            try:
                cur.execute(
                    "INSERT INTO dbo.Actividad (id, fecha_creacion, estado) VALUES (?, ?, ?)",
                    (act_id, ahora, estado_inicial),
                )
                cur.execute(
                    """
                    INSERT INTO dbo.Incidencias (
                        id, id_inspector, id_emergencia, id_actividad,
                        id_departamento, id_categoria, id_zona,
                        Latitud, Longitud, Referencia, [Descripción], Estado, fecha
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        inc_id, iid, emr_id, act_id,
                        depto_id, cat_id, zona_id,
                        lat_dec, lng_dec, ref_limpia, desc_limpia, estado_inicial, ahora,
                    ),
                )

                fotos_ids = []
                for ruta_arch in rutas_fotos or []:
                    ift_id = generar_siguiente_id(cur, "Incidencias_Fotos", "IFT", 2026)
                    cur.execute(
                        "INSERT INTO dbo.Incidencias_Fotos (id, id_incidencia, ruta_archivo) VALUES (?, ?, ?)",
                        (ift_id, inc_id, ruta_arch),
                    )
                    fotos_ids.append(ift_id)

                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise

            return {
                "id": inc_id,
                "id_actividad": act_id,
                "id_departamento": depto_id,
                "categoria": (cf[1] or "").strip(),
                "zona": (zf[1] or "").strip(),
                "fotos": fotos_ids,
            }, None
    except pyodbc.IntegrityError:
        return None, ["No se pudo guardar la incidencia por una restricción de la base de datos."]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al crear incidencia directa en BD: {exc}") from exc


# --- Empleados: Inventario, Órdenes de trabajo y Materiales usados ---------
def listar_inventario_bd():
    """Devuelve todos los materiales de dbo.Inventario con su presentación y unidad."""
    consulta = """
        SELECT id, Nombre, Presentacion_cantidad, Unidad_medida
        FROM dbo.Inventario
        ORDER BY Nombre
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta)
            return [
                {
                    "id": str(r[0]).strip(),
                    "nombre": (r[1] or "").strip(),
                    "presentacion": float(r[2]),
                    "unidad": (r[3] or "").strip(),
                }
                for r in cur.fetchall()
            ]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar inventario: {exc}") from exc


def crear_orden_trabajo_bd(
    id_actividad,
    id_encargado,
    id_depto_empleado,
    id_cuadrilla,
    instrucciones,
    descripcion,
    materiales_lista,
):
    """
    Crea una orden de trabajo (ODT-2026-000XXX) SOLO para actividades del departamento del empleado,
    inserta los materiales usados (MUS-2026-000XXX, opcional) y cambia Estado a 'En proceso'
    en Orden_trabajo, Incidencias, Denuncias y Actividad en una transacción atómica.
    """
    errores = []
    act_id = (id_actividad or "").strip()
    enc_id = (id_encargado or "").strip()
    dep_emp = (id_depto_empleado or "").strip()
    cua_id = (id_cuadrilla or "").strip()
    instr_limpia = (instrucciones or "").strip()
    desc_limpia = (descripcion or "").strip()

    if not cua_id:
        errores.append("Seleccione una cuadrilla válida de la lista.")
    instr_limpia, err = validar_texto_descriptivo(
        instrucciones, "Las instrucciones técnicas de la orden de trabajo", min_len=10, max_len=1000, obligatorio=True
    )
    if err:
        errores.append(err)
    desc_limpia, err = validar_texto_descriptivo(
        descripcion, "La descripción del trabajo", min_len=5, max_len=1000, obligatorio=True
    )
    if err:
        errores.append(err)

    # Validar lista opcional de materiales [(id_inventario, cantidad_int), ...]
    materiales_validados = []
    vistos = set()
    for inv_id_raw, cant_raw in (materiales_lista or []):
        inv_id = str(inv_id_raw or "").strip()
        cant_txt = str(cant_raw or "").strip()
        if not inv_id and not cant_txt:
            continue
        if not inv_id:
            errores.append("Hay un material en la lista sin producto seleccionado.")
            continue
        if inv_id in vistos:
            errores.append("No repita el mismo material en la lista; sume su cantidad en una sola fila.")
            continue
        try:
            cant_int = int(cant_txt)
            if cant_int <= 0 or cant_int > 10000:
                raise ValueError
        except ValueError:
            errores.append("La cantidad de cada material debe ser un número entero entre 1 y 10,000.")
            continue
        vistos.add(inv_id)
        materiales_validados.append((inv_id, cant_int))

    if errores:
        return None, errores

    ahora = datetime.now()
    estado_proceso = "En proceso"
    try:
        with db.conexion() as conn:
            cur = conn.cursor()

            # Verificar que la actividad exista y pertenezca al departamento del empleado
            cur.execute(
                """
                SELECT a.id, COALESCE(ci.id_Departamento, cd.id_Departamento) AS depto_act
                FROM dbo.Actividad AS a
                OUTER APPLY (
                    SELECT TOP 1 c.id_Departamento
                    FROM dbo.Incidencias i
                    INNER JOIN dbo.Categorias c ON c.id = i.id_categoria
                    WHERE i.id_actividad = a.id
                    ORDER BY i.fecha DESC, i.id DESC
                ) AS ci
                OUTER APPLY (
                    SELECT TOP 1 c.id_Departamento
                    FROM dbo.Denuncias d
                    INNER JOIN dbo.Categorias c ON c.id = d.id_categoria
                    WHERE d.id_actividad = a.id
                    ORDER BY d.fecha DESC, d.id DESC
                ) AS cd
                WHERE a.id = ?
                """,
                (act_id,),
            )
            af = cur.fetchone()
            if not af:
                return None, ["La actividad seleccionada no existe."]
            if dep_emp and str(af[1] or "").strip() != dep_emp:
                return None, ["Solo puede crear órdenes de trabajo para actividades de su departamento."]

            cur.execute("SELECT id, Nombre FROM dbo.Cuadrillas WHERE id = ?", (cua_id,))
            cf = cur.fetchone()
            if not cf:
                return None, ["La cuadrilla seleccionada no existe en la base de datos."]

            for inv_id, _ in materiales_validados:
                cur.execute("SELECT 1 FROM dbo.Inventario WHERE id = ?", (inv_id,))
                if not cur.fetchone():
                    return None, [f"El material '{inv_id}' no existe en el inventario."]

            odt_id = generar_siguiente_id(cur, "Orden_trabajo", "ODT", 2026)

            try:
                cur.execute(
                    """
                    INSERT INTO dbo.Orden_trabajo (
                        id, id_actividad, fecha, id_encargado, id_cuadrilla,
                        Instrucciones, [Descripción], Estado
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (odt_id, act_id, ahora, enc_id, cua_id, instr_limpia, desc_limpia, estado_proceso),
                )

                mat_ids = []
                for inv_id, cant_int in materiales_validados:
                    mus_id = generar_siguiente_id(cur, "Materiales_Usados", "MUS", 2026)
                    cur.execute(
                        """
                        INSERT INTO dbo.Materiales_Usados (id, id_orden, id_inventario, cantidad)
                        VALUES (?, ?, ?, ?)
                        """,
                        (mus_id, odt_id, inv_id, Decimal(cant_int)),
                    )
                    mat_ids.append(mus_id)

                # Propagar 'En proceso' a Actividad, Incidencias y Denuncias del mismo id_actividad
                cur.execute("UPDATE dbo.Actividad SET estado = ? WHERE id = ?", (estado_proceso, act_id))
                cur.execute("UPDATE dbo.Incidencias SET Estado = ? WHERE id_actividad = ?", (estado_proceso, act_id))
                cur.execute("UPDATE dbo.Denuncias SET Estado = ? WHERE id_actividad = ?", (estado_proceso, act_id))
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise

            return {
                "id": odt_id,
                "id_actividad": act_id,
                "cuadrilla": (cf[1] or "").strip(),
                "materiales": mat_ids,
                "estado": estado_proceso,
            }, None
    except pyodbc.IntegrityError:
        return None, ["No se pudo registrar la orden de trabajo por una restricción de la base de datos."]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al crear orden de trabajo en BD: {exc}") from exc


def listar_ordenes_depto_bd(id_departamento):
    """Lista las órdenes de trabajo del departamento del empleado junto con sus materiales."""
    dep_id = (id_departamento or "").strip()
    if not dep_id:
        return []
    consulta = """
        SELECT DISTINCT
            ot.id,
            ot.id_actividad,
            ot.fecha,
            LTRIM(RTRIM(CONCAT(u.Nombre, ' ', u.Apellido))) AS encargado,
            c.Nombre AS cuadrilla,
            ot.Instrucciones,
            ot.[Descripción],
            ot.Estado
        FROM dbo.Orden_trabajo AS ot
        INNER JOIN dbo.Usuarios AS u ON u.id = ot.id_encargado
        INNER JOIN dbo.Cuadrillas AS c ON c.id = ot.id_cuadrilla
        WHERE EXISTS (
            SELECT 1 FROM dbo.Incidencias i
            INNER JOIN dbo.Categorias cat ON cat.id = i.id_categoria
            WHERE i.id_actividad = ot.id_actividad AND cat.id_Departamento = ?
        )
        OR EXISTS (
            SELECT 1 FROM dbo.Denuncias d
            INNER JOIN dbo.Categorias cat ON cat.id = d.id_categoria
            WHERE d.id_actividad = ot.id_actividad AND cat.id_Departamento = ?
        )
        ORDER BY ot.fecha DESC, ot.id DESC
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta, (dep_id, dep_id))
            ordenes = [
                {
                    "id": str(r[0]).strip(),
                    "id_actividad": str(r[1]).strip(),
                    "fecha_txt": _formatear_dt_vista(r[2]),
                    "encargado": (r[3] or "").strip(),
                    "cuadrilla": (r[4] or "").strip(),
                    "instrucciones": (r[5] or "").strip() if r[5] else "-",
                    "descripcion": (r[6] or "").strip() if r[6] else "-",
                    "estado": (r[7] or "").strip(),
                    "materiales": [],
                }
                for r in cur.fetchall()
            ]
            if ordenes:
                ids = [o["id"] for o in ordenes]
                placeholders = ",".join("?" for _ in ids)
                cur.execute(
                    f"""
                    SELECT mu.id_orden, inv.Nombre, inv.Presentacion_cantidad, inv.Unidad_medida, mu.cantidad
                    FROM dbo.Materiales_Usados AS mu
                    INNER JOIN dbo.Inventario AS inv ON inv.id = mu.id_inventario
                    WHERE mu.id_orden IN ({placeholders})
                    ORDER BY mu.id
                    """,
                    tuple(ids),
                )
                por_orden = {}
                for mr in cur.fetchall():
                    pres = Decimal(str(mr[2]))
                    cant = Decimal(str(mr[4]))
                    total = (pres * cant).quantize(Decimal("0.01"))
                    por_orden.setdefault(str(mr[0]).strip(), []).append({
                        "nombre": (mr[1] or "").strip(),
                        "presentacion": float(pres),
                        "unidad": (mr[3] or "").strip(),
                        "cantidad": int(cant) if cant == int(cant) else float(cant),
                        "total": float(total),
                    })
                for o in ordenes:
                    o["materiales"] = por_orden.get(o["id"], [])
            return ordenes
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar órdenes del departamento: {exc}") from exc


def crear_auditoria_bd(id_actividad, id_inspector, estado, observacion, rutas_fotos=None):
    """
    Registra una auditoría de campo (AUD-2026-000XXX) sobre una actividad que ya tenga
    al menos una orden de trabajo, guarda sus fotos en dbo.Auditorias_Fotos (AFT-2026-000XXX)
    y propaga el estado ('Trabajando' o 'Terminado') a dbo.Actividad, dbo.Denuncias,
    dbo.Incidencias y dbo.Orden_trabajo con el mismo id_actividad.
    Cualquier inspector puede auditar cualquier actividad con orden de trabajo.
    """
    errores = []
    act_id = (id_actividad or "").strip()
    iid = (id_inspector or "").strip()
    est_limpio = (estado or "").strip()
    obs_limpia = (observacion or "").strip()

    if est_limpio not in ESTADOS_AUDITORIA:
        errores.append("Seleccione un estado válido para la auditoría ('Trabajando' o 'Terminado').")
    if len(obs_limpia) < 5:
        errores.append("Ingrese la observación final de la auditoría (mínimo 5 caracteres).")

    if errores:
        return None, errores

    ahora = datetime.now()
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute("SELECT 1 FROM dbo.Actividad WHERE id = ?", (act_id,))
            if not cur.fetchone():
                return None, ["La actividad seleccionada no existe."]

            cur.execute("SELECT COUNT(*) FROM dbo.Orden_trabajo WHERE id_actividad = ?", (act_id,))
            n_ordenes = int((cur.fetchone() or [0])[0] or 0)
            if n_ordenes <= 0:
                return None, ["Solo se puede realizar una auditoría cuando la actividad ya cuenta con al menos una orden de trabajo."]

            aud_id = generar_siguiente_id(cur, "Auditorias", "AUD", 2026)

            try:
                cur.execute(
                    """
                    INSERT INTO dbo.Auditorias (id, fecha, id_actividad, id_inspector, Estado, [Observación])
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (aud_id, ahora, act_id, iid, est_limpio, obs_limpia),
                )

                fotos_ids = []
                for ruta_arch in rutas_fotos or []:
                    aft_id = generar_siguiente_id(cur, "Auditorias_Fotos", "AFT", 2026)
                    cur.execute(
                        """
                        INSERT INTO dbo.Auditorias_Fotos (id, id_auditoria, ruta_archivo)
                        VALUES (?, ?, ?)
                        """,
                        (aft_id, aud_id, ruta_arch),
                    )
                    fotos_ids.append(aft_id)

                # Propagar estado ('Trabajando' o 'Terminado') a todas las tablas con el mismo id_actividad
                cur.execute("UPDATE dbo.Actividad SET estado = ? WHERE id = ?", (est_limpio, act_id))
                cur.execute("UPDATE dbo.Denuncias SET Estado = ? WHERE id_actividad = ?", (est_limpio, act_id))
                cur.execute("UPDATE dbo.Incidencias SET Estado = ? WHERE id_actividad = ?", (est_limpio, act_id))
                cur.execute("UPDATE dbo.Orden_trabajo SET Estado = ? WHERE id_actividad = ?", (est_limpio, act_id))
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise

            return {
                "id": aud_id,
                "id_actividad": act_id,
                "estado": est_limpio,
                "fotos": fotos_ids,
            }, None
    except pyodbc.IntegrityError:
        return None, ["No se pudo registrar la auditoría por una restricción de la base de datos."]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al crear auditoría en BD: {exc}") from exc


def obtener_emergencia_rio_ulua_bd():
    """Obtiene los datos de la emergencia fija EMR-2026-000001 para el monitoreo del Río Ulúa."""
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT id, tipo, nombre_evento FROM dbo.Emergencias WHERE id = ?",
                (EMERGENCIA_RIO_ULUA_ID,),
            )
            r = cur.fetchone()
            if not r:
                return None
            return {
                "id": str(r[0]).strip(),
                "tipo": (r[1] or "").strip(),
                "nombre_evento": (r[2] or "").strip(),
            }
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar emergencia Río Ulúa: {exc}") from exc


def listar_registros_rio_ulua_bd():
    """Lista los registros históricos de dbo.Registro_Rio_Ulua ordenados del más reciente al más antiguo."""
    consulta = """
        SELECT
            ru.id,
            ru.id_emergencia,
            e.nombre_evento,
            ru.id_inspector,
            LTRIM(RTRIM(CONCAT(u.Nombre, ' ', u.Apellido))) AS inspector,
            ru.fecha_registro,
            ru.cota_max_m,
            ru.nivel_alerta_m
        FROM dbo.Registro_Rio_Ulua AS ru
        INNER JOIN dbo.Emergencias AS e ON e.id = ru.id_emergencia
        INNER JOIN dbo.Usuarios AS u ON u.id = ru.id_inspector
        ORDER BY ru.fecha_registro DESC, ru.id DESC
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta)
            registros = []
            for r in cur.fetchall():
                cota = Decimal(str(r[6]))
                alerta = Decimal(str(r[7]))
                registros.append({
                    "id": str(r[0]).strip(),
                    "id_emergencia": str(r[1]).strip(),
                    "nombre_evento": (r[2] or "").strip(),
                    "id_inspector": str(r[3]).strip(),
                    "inspector": (r[4] or "").strip(),
                    "fecha_txt": _formatear_dt_vista(r[5]),
                    "cota_max_m": float(cota),
                    "nivel_alerta_m": float(alerta),
                    "en_alerta": cota >= alerta,
                })
            return registros
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar registros del Río Ulúa: {exc}") from exc


def crear_registro_rio_ulua_bd(id_inspector, cota_max_raw):
    """
    Inserta una medición trimestral en dbo.Registro_Rio_Ulua (RUA-2026-000XXX)
    siempre vinculada a EMR-2026-000001 y con nivel_alerta_m fijo en 10.00.
    """
    errores = []
    iid = (id_inspector or "").strip()
    cota_txt = str(cota_max_raw or "").strip().replace(",", ".")

    cota_dec = None
    if not cota_txt:
        errores.append("Ingrese la cota máxima en metros (cota_max_m).")
    else:
        try:
            cota_dec = Decimal(cota_txt).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if cota_dec <= Decimal("0.00") or cota_dec > Decimal("9999.99"):
                errores.append("La cota máxima debe estar entre 0.01 y 9999.99 metros (DECIMAL(6,2)).")
        except (InvalidOperation, ValueError):
            errores.append("La cota máxima debe ser un número decimal válido (ej. 8.75).")

    if errores:
        return None, errores

    ahora = datetime.now()
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT id, tipo, nombre_evento FROM dbo.Emergencias WHERE id = ?",
                (EMERGENCIA_RIO_ULUA_ID,),
            )
            ef = cur.fetchone()
            if not ef:
                return None, [f"No se encontró la emergencia base {EMERGENCIA_RIO_ULUA_ID} en la base de datos."]

            rua_id = generar_siguiente_id(cur, "Registro_Rio_Ulua", "RUA", 2026)

            try:
                cur.execute(
                    """
                    INSERT INTO dbo.Registro_Rio_Ulua (
                        id, id_emergencia, id_inspector, fecha_registro, cota_max_m, nivel_alerta_m
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (rua_id, EMERGENCIA_RIO_ULUA_ID, iid, ahora, cota_dec, NIVEL_ALERTA_RIO_ULUA_M),
                )
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise

            return {
                "id": rua_id,
                "id_emergencia": EMERGENCIA_RIO_ULUA_ID,
                "nombre_evento": (ef[2] or "").strip(),
                "id_inspector": iid,
                "cota_max_m": float(cota_dec),
                "nivel_alerta_m": float(NIVEL_ALERTA_RIO_ULUA_M),
            }, None
    except pyodbc.IntegrityError:
        return None, ["No se pudo registrar la medición del Río Ulúa por una restricción de la base de datos."]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al crear registro del Río Ulúa en BD: {exc}") from exc


UNIDADES_MEDIDA_CATALOGO = (
    "BOLSA", "CAJA", "GAL", "KG", "L", "LB", "M", "M2", "M3", "PZA", "ROLLO", "SAC", "TON", "UND",
)
UNIDADES_MEDIDA_SUGERIDAS = list(UNIDADES_MEDIDA_CATALOGO)


def obtener_articulo_inventario_bd(inv_id):
    """Obtiene un artículo específico de dbo.Inventario por su ID."""
    codigo = (inv_id or "").strip()
    if not codigo:
        return None
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT id, Nombre, Presentacion_cantidad, Unidad_medida FROM dbo.Inventario WHERE id = ?",
                (codigo,),
            )
            r = cur.fetchone()
            if not r:
                return None
            return {
                "id": str(r[0]).strip(),
                "nombre": (r[1] or "").strip(),
                "presentacion": float(Decimal(str(r[2]))),
                "unidad": (r[3] or "").strip(),
            }
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar artículo de inventario: {exc}") from exc


def _validar_articulo_inventario(nombre, presentacion_raw, unidad_raw):
    errores = []
    nom = " ".join((nombre or "").strip().split())
    uni = (unidad_raw or "").strip().upper()
    pres_txt = str(presentacion_raw or "").strip().replace(",", ".")

    if len(nom) < 2 or len(nom) > 150 or sum(c.isalpha() for c in nom) < 2:
        errores.append("El nombre del artículo es obligatorio (entre 2 y 150 caracteres y debe contener letras).")

    pres_dec = None
    if not pres_txt:
        errores.append("Ingrese la cantidad de presentación (Presentacion_cantidad).")
    else:
        try:
            pres_dec = Decimal(pres_txt).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if pres_dec <= Decimal("0.00") or pres_dec > Decimal("99999999.99"):
                errores.append("La presentación debe ser mayor que 0 y hasta 99,999,999.99 (DECIMAL(10,2)).")
        except (InvalidOperation, ValueError):
            errores.append("La cantidad de presentación debe ser un número decimal válido (ej. 50.00).")

    if uni not in UNIDADES_MEDIDA_CATALOGO:
        errores.append(
            "Seleccione una unidad de medida válida del catálogo cerrado "
            f"({', '.join(UNIDADES_MEDIDA_CATALOGO)})."
        )

    return nom, pres_dec, uni, errores


def crear_articulo_inventario_bd(nombre, presentacion_raw, unidad_raw):
    """Inserta un nuevo artículo en dbo.Inventario con ID secuencial INV-2026-000XXX."""
    nom, pres_dec, uni, errores = _validar_articulo_inventario(nombre, presentacion_raw, unidad_raw)
    if errores:
        return None, errores

    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute("SELECT 1 FROM dbo.Inventario WHERE LOWER(Nombre) = ?", (nom.lower(),))
            if cur.fetchone():
                return None, [f"Ya existe un artículo llamado '{nom}' en el inventario."]

            inv_id = generar_siguiente_id(cur, "Inventario", "INV", 2026)
            try:
                cur.execute(
                    """
                    INSERT INTO dbo.Inventario (id, Nombre, Presentacion_cantidad, Unidad_medida)
                    VALUES (?, ?, ?, ?)
                    """,
                    (inv_id, nom, pres_dec, uni),
                )
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise

            return {
                "id": inv_id,
                "nombre": nom,
                "presentacion": float(pres_dec),
                "unidad": uni,
            }, None
    except pyodbc.IntegrityError:
        return None, ["No se pudo registrar el artículo en inventario por una restricción de la base de datos."]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al crear artículo en inventario: {exc}") from exc


def actualizar_articulo_inventario_bd(inv_id, nombre, presentacion_raw, unidad_raw):
    """Actualiza los datos de un artículo existente en dbo.Inventario."""
    codigo = (inv_id or "").strip()
    nom, pres_dec, uni, errores = _validar_articulo_inventario(nombre, presentacion_raw, unidad_raw)
    if errores:
        return None, errores

    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute("SELECT id FROM dbo.Inventario WHERE id = ?", (codigo,))
            if not cur.fetchone():
                return None, ["El artículo seleccionado no existe en el inventario."]

            cur.execute(
                "SELECT 1 FROM dbo.Inventario WHERE LOWER(Nombre) = ? AND id <> ?",
                (nom.lower(), codigo),
            )
            if cur.fetchone():
                return None, [f"Ya existe otro artículo llamado '{nom}' en el inventario."]

            try:
                cur.execute(
                    """
                    UPDATE dbo.Inventario
                    SET Nombre = ?, Presentacion_cantidad = ?, Unidad_medida = ?
                    WHERE id = ?
                    """,
                    (nom, pres_dec, uni, codigo),
                )
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise

            return {
                "id": codigo,
                "nombre": nom,
                "presentacion": float(pres_dec),
                "unidad": uni,
            }, None
    except pyodbc.IntegrityError:
        return None, ["No se pudo actualizar el artículo por una restricción de la base de datos."]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al actualizar artículo en inventario: {exc}") from exc


def listar_tiempos_respuesta_bd():
    """
    Devuelve los registros de dbo.Respuesta_Viejo con el nombre del departamento
    y el promedio actual en SIIMU (calculado desde inicio de actividad hasta la
    fecha de auditoría con estado 'Terminado').
    """
    consulta_base = """
        SELECT rv.id, rv.id_departamento, d.Nombre, d.Codigod_de_color, rv.tiempo_respuesta_horas
        FROM dbo.Respuesta_Viejo AS rv
        INNER JOIN dbo.Departamentos AS d ON d.id = rv.id_departamento
        ORDER BY rv.id
    """
    consulta_siimu = """
        SELECT
            COALESCE(ci.id_Departamento, cd.id_Departamento) AS depto_id,
            AVG(CAST(DATEDIFF(MINUTE, a.fecha_creacion, au.fecha_fin) AS FLOAT) / 60.0) AS promedio_horas,
            COUNT(*) AS terminadas
        FROM dbo.Actividad AS a
        INNER JOIN (
            SELECT id_actividad, MAX(fecha) AS fecha_fin
            FROM dbo.Auditorias
            WHERE LOWER(Estado) = 'terminado'
            GROUP BY id_actividad
        ) AS au ON au.id_actividad = a.id
        OUTER APPLY (
            SELECT TOP 1 c.id_Departamento
            FROM dbo.Incidencias i
            INNER JOIN dbo.Categorias c ON c.id = i.id_categoria
            WHERE i.id_actividad = a.id
            ORDER BY i.fecha DESC, i.id DESC
        ) AS ci
        OUTER APPLY (
            SELECT TOP 1 c.id_Departamento
            FROM dbo.Denuncias d
            INNER JOIN dbo.Categorias c ON c.id = d.id_categoria
            WHERE d.id_actividad = a.id
            ORDER BY d.fecha DESC, d.id DESC
        ) AS cd
        WHERE LOWER(a.estado) = 'terminado'
        GROUP BY COALESCE(ci.id_Departamento, cd.id_Departamento)
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta_base)
            filas_base = cur.fetchall()
            cur.execute(consulta_siimu)
            siimu_por_depto = {}
            for r in cur.fetchall():
                if r[0]:
                    siimu_por_depto[str(r[0]).strip()] = (
                        round(float(r[1]), 2) if r[1] is not None else None,
                        int(r[2] or 0),
                    )
            resultado = []
            for r in filas_base:
                dep_id = str(r[1]).strip()
                prom_siimu, n_term = siimu_por_depto.get(dep_id, (None, 0))
                resultado.append({
                    "id": str(r[0]).strip(),
                    "id_departamento": dep_id,
                    "departamento": (r[2] or "").strip(),
                    "color": (r[3] or "#FF8C32").strip(),
                    "tiempo_respuesta_horas": float(Decimal(str(r[4]))),
                    "promedio_siimu_horas": prom_siimu,
                    "actividades_terminadas": n_term,
                })
            return resultado
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar tiempos de respuesta: {exc}") from exc


def actualizar_tiempos_respuesta_bd(tiempos_por_id):
    """
    Actualiza únicamente tiempo_respuesta_horas en dbo.Respuesta_Viejo
    para los registros recibidos en tiempos_por_id ({rpv_id: valor_horas}).
    """
    if not tiempos_por_id:
        return None, ["No se recibieron valores de tiempo de respuesta para actualizar."]

    errores = []
    validados = []
    for rpv_id_raw, horas_raw in tiempos_por_id.items():
        rpv_id = str(rpv_id_raw or "").strip()
        horas_txt = str(horas_raw or "").strip().replace(",", ".")
        if not horas_txt:
            errores.append(f"Ingrese el tiempo de respuesta en horas para {rpv_id}.")
            continue
        try:
            horas_dec = Decimal(horas_txt).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if horas_dec <= Decimal("0.00") or horas_dec > Decimal("99999999.99"):
                errores.append(f"El tiempo de respuesta de {rpv_id} debe ser mayor que 0 y hasta 99,999,999.99 horas.")
                continue
        except (InvalidOperation, ValueError):
            errores.append(f"El tiempo de respuesta de {rpv_id} debe ser un número decimal válido.")
            continue
        validados.append((rpv_id, horas_dec))

    if errores:
        return None, errores

    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            for rpv_id, _ in validados:
                cur.execute("SELECT 1 FROM dbo.Respuesta_Viejo WHERE id = ?", (rpv_id,))
                if not cur.fetchone():
                    return None, [f"El registro {rpv_id} no existe en dbo.Respuesta_Viejo."]

            try:
                for rpv_id, horas_dec in validados:
                    cur.execute(
                        "UPDATE dbo.Respuesta_Viejo SET tiempo_respuesta_horas = ? WHERE id = ?",
                        (horas_dec, rpv_id),
                    )
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise

            return len(validados), None
    except pyodbc.IntegrityError:
        return None, ["No se pudieron actualizar los tiempos de respuesta por una restricción de la base de datos."]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al actualizar tiempos de respuesta en BD: {exc}") from exc


def listar_reporte1_incidencias_bd():
    """
    Devuelve todos los registros de dbo.Incidencias con sus joins a Usuarios,
    Categorias, Departamentos, Zonas, Emergencias y fotos de dbo.Incidencias_Fotos
    para el Reporte #1 (Bitácora Individual de Inspección de Campo).
    """
    consulta = """
        SELECT
            i.id,
            i.id_actividad,
            i.fecha,
            LTRIM(RTRIM(CONCAT(u.Nombre, ' ', u.Apellido))) AS inspector,
            cat.Nombre AS categoria,
            cat.Prioridad AS prioridad,
            d.Nombre AS departamento,
            d.Codigod_de_color AS color,
            COALESCE(z.Nombre, 'Sin zona') AS zona,
            em.nombre_evento AS emergencia,
            i.Latitud,
            i.Longitud,
            i.Referencia,
            i.[Descripción],
            i.Estado
        FROM dbo.Incidencias AS i
        INNER JOIN dbo.Usuarios AS u ON u.id = i.id_inspector
        INNER JOIN dbo.Categorias AS cat ON cat.id = i.id_categoria
        INNER JOIN dbo.Departamentos AS d ON d.id = cat.id_Departamento
        LEFT JOIN dbo.Zonas AS z ON z.id = i.id_zona
        LEFT JOIN dbo.Emergencias AS em ON em.id = i.id_emergencia
        ORDER BY i.fecha DESC, i.id DESC
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta)
            filas = cur.fetchall()

            fotos_por_inc = {}
            if filas:
                cur.execute(
                    """
                    SELECT id_incidencia, ruta_archivo
                    FROM dbo.Incidencias_Fotos
                    ORDER BY id
                    """
                )
                for fid_inc, ruta_arch in cur.fetchall():
                    key = str(fid_inc).strip()
                    ruta_limpia = (ruta_arch or "").strip().lstrip("/")
                    if ruta_limpia:
                        fotos_por_inc.setdefault(key, []).append(f"/static/{ruta_limpia}")

            resultado = []
            for r in filas:
                inc_id = str(r[0]).strip()
                f_val = r[2]
                fecha_iso = (
                    f_val.strftime("%Y-%m-%dT%H:%M:%S")
                    if isinstance(f_val, datetime)
                    else str(f_val or "")[:19]
                )
                fotos = fotos_por_inc.get(inc_id, [])
                resultado.append({
                    "id": inc_id,
                    "id_actividad": str(r[1]).strip(),
                    "fecha": fecha_iso,
                    "fecha_txt": _formatear_dt_vista(f_val),
                    "inspector": (r[3] or "").strip() or "Sin asignar",
                    "categoria": (r[4] or "").strip(),
                    "prioridad": (r[5] or "").strip(),
                    "departamento": (r[6] or "").strip(),
                    "color": (r[7] or "#F88331").strip(),
                    "zona": (r[8] or "Sin zona").strip(),
                    "emergencia": (r[9] or "").strip() if r[9] else "",
                    "lat": float(r[10]) if r[10] is not None else None,
                    "lng": float(r[11]) if r[11] is not None else None,
                    "referencia": (r[12] or "").strip() if r[12] else "",
                    "descripcion": (r[13] or "").strip() if r[13] else "",
                    "estado": (r[14] or "").strip(),
                    "foto": fotos[0] if fotos else "",
                    "fotos": fotos,
                })
            return resultado
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar incidencias para Reporte 1: {exc}") from exc


def listar_reporte2_ordenes_bd():
    """
    Devuelve todas las órdenes de trabajo (dbo.Orden_trabajo) con sus joins
    relacionales a Usuarios (jefe/encargado), Cuadrillas, Incidencias/Denuncias,
    Categorias, Departamentos, Zonas y materiales de dbo.Materiales_Usados + Inventario
    para el Reporte #2 (Orden de Trabajo y Asignación de Cuadrilla).
    """
    consulta = """
        SELECT
            ot.id,
            ot.id_actividad,
            ot.fecha,
            LTRIM(RTRIM(CONCAT(u.Nombre, ' ', u.Apellido))) AS jefe,
            c.Nombre AS cuadrilla,
            ot.Instrucciones,
            ot.[Descripción] AS descripcion_orden,
            ot.Estado,
            inc.id AS id_incidencia,
            cat.Nombre AS categoria,
            cat.Prioridad AS prioridad,
            d.Nombre AS departamento,
            d.Codigod_de_color AS color,
            COALESCE(z.Nombre, 'Sin zona') AS zona,
            COALESCE(inc.Latitud, den.Latitud) AS lat,
            COALESCE(inc.Longitud, den.Longitud) AS lng,
            COALESCE(inc.Referencia, den.Referencia, '') AS referencia,
            COALESCE(inc.[Descripción], den.[Descripción], '') AS problema_incidencia
        FROM dbo.Orden_trabajo AS ot
        INNER JOIN dbo.Usuarios AS u ON u.id = ot.id_encargado
        INNER JOIN dbo.Cuadrillas AS c ON c.id = ot.id_cuadrilla
        OUTER APPLY (
            SELECT TOP 1 * FROM dbo.Incidencias i WHERE i.id_actividad = ot.id_actividad ORDER BY i.fecha DESC, i.id DESC
        ) AS inc
        OUTER APPLY (
            SELECT TOP 1 * FROM dbo.Denuncias dn WHERE dn.id_actividad = ot.id_actividad ORDER BY dn.fecha DESC, dn.id DESC
        ) AS den
        LEFT JOIN dbo.Categorias AS cat ON cat.id = COALESCE(inc.id_categoria, den.id_categoria)
        LEFT JOIN dbo.Departamentos AS d ON d.id = COALESCE(cat.id_Departamento, u.id_Departamento)
        LEFT JOIN dbo.Zonas AS z ON z.id = COALESCE(inc.id_zona, den.id_zona)
        ORDER BY ot.fecha DESC, ot.id DESC
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta)
            filas = cur.fetchall()

            mats_por_orden = {}
            if filas:
                cur.execute(
                    """
                    SELECT mu.id_orden, inv.Nombre, inv.Presentacion_cantidad, inv.Unidad_medida, mu.cantidad
                    FROM dbo.Materiales_Usados AS mu
                    INNER JOIN dbo.Inventario AS inv ON inv.id = mu.id_inventario
                    ORDER BY mu.id
                    """
                )
                for mr in cur.fetchall():
                    oid = str(mr[0]).strip()
                    pres = Decimal(str(mr[2]))
                    cant = Decimal(str(mr[4]))
                    total = (pres * cant).quantize(Decimal("0.01"))
                    mats_por_orden.setdefault(oid, []).append({
                        "nombre": (mr[1] or "").strip(),
                        "presentacion": float(pres),
                        "unidad": (mr[3] or "").strip(),
                        "cantidad": int(cant) if cant == int(cant) else float(cant),
                        "total": float(total),
                    })

            resultado = []
            for r in filas:
                oid = str(r[0]).strip()
                f_val = r[2]
                fecha_iso = (
                    f_val.strftime("%Y-%m-%dT%H:%M:%S")
                    if isinstance(f_val, datetime)
                    else str(f_val or "")[:19]
                )
                resultado.append({
                    "id": oid,
                    "id_actividad": str(r[1]).strip(),
                    "fecha": fecha_iso,
                    "fecha_txt": _formatear_dt_vista(f_val),
                    "jefe": (r[3] or "").strip() or "Sin asignar",
                    "cuadrilla": (r[4] or "").strip(),
                    "instrucciones": (r[5] or "").strip() if r[5] else "",
                    "descripcion": (r[6] or "").strip() if r[6] else "",
                    "estado": (r[7] or "").strip(),
                    "id_incidencia": str(r[8]).strip() if r[8] else "",
                    "categoria": (r[9] or "").strip() if r[9] else "Sin categoría",
                    "prioridad": (r[10] or "").strip() if r[10] else "-",
                    "departamento": (r[11] or "Sin departamento").strip(),
                    "color": (r[12] or "#F88331").strip(),
                    "zona": (r[13] or "Sin zona").strip(),
                    "lat": float(r[14]) if r[14] is not None else None,
                    "lng": float(r[15]) if r[15] is not None else None,
                    "referencia": (r[16] or "").strip() if r[16] else "",
                    "problema": (r[17] or "").strip() if r[17] else "",
                    "materiales": mats_por_orden.get(oid, []),
                })
            return resultado
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar órdenes para Reporte 2: {exc}") from exc


def listar_reporte3_auditorias_bd():
    """
    Devuelve todas las auditorías (dbo.Auditorias) con joins relacionales a
    Actividad (fecha de inicio), Usuarios (inspector verificador), Incidencias,
    Orden_trabajo, Cuadrillas, Categorias, Departamentos y las primeras fotos de
    Incidencias_Fotos (antes) y Auditorias_Fotos (después) para el Reporte #3.
    """
    consulta = """
        SELECT
            au.id,
            au.fecha AS fecha_final,
            au.id_actividad,
            a.fecha_creacion AS fecha_inicio,
            LTRIM(RTRIM(CONCAT(u.Nombre, ' ', u.Apellido))) AS auditor,
            au.Estado,
            au.[Observación] AS observacion,
            inc.id AS id_incidencia,
            inc.fecha AS fecha_incidencia,
            ot.id AS id_orden,
            c.Nombre AS cuadrilla,
            COALESCE(ot.Instrucciones, ot.[Descripción], '') AS trabajo,
            d.Nombre AS departamento,
            d.Codigod_de_color AS color
        FROM dbo.Auditorias AS au
        INNER JOIN dbo.Actividad AS a ON a.id = au.id_actividad
        INNER JOIN dbo.Usuarios AS u ON u.id = au.id_inspector
        OUTER APPLY (
            SELECT TOP 1 * FROM dbo.Incidencias i WHERE i.id_actividad = au.id_actividad ORDER BY i.fecha DESC, i.id DESC
        ) AS inc
        OUTER APPLY (
            SELECT TOP 1 * FROM dbo.Denuncias dn WHERE dn.id_actividad = au.id_actividad ORDER BY dn.fecha DESC, dn.id DESC
        ) AS den
        OUTER APPLY (
            SELECT TOP 1 * FROM dbo.Orden_trabajo o WHERE o.id_actividad = au.id_actividad ORDER BY o.fecha DESC, o.id DESC
        ) AS ot
        LEFT JOIN dbo.Cuadrillas AS c ON c.id = ot.id_cuadrilla
        LEFT JOIN dbo.Categorias AS cat ON cat.id = COALESCE(inc.id_categoria, den.id_categoria)
        LEFT JOIN dbo.Departamentos AS d ON d.id = cat.id_Departamento
        ORDER BY au.fecha DESC, au.id DESC
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta)
            filas = cur.fetchall()

            fotos_antes_por_act = {}
            fotos_despues_por_aud = {}
            if filas:
                cur.execute(
                    """
                    SELECT i.id_actividad, f.ruta_archivo
                    FROM dbo.Incidencias_Fotos AS f
                    INNER JOIN dbo.Incidencias AS i ON i.id = f.id_incidencia
                    ORDER BY f.id
                    """
                )
                for aid_f, ruta_arch in cur.fetchall():
                    key = str(aid_f).strip()
                    ruta_limpia = (ruta_arch or "").strip().lstrip("/")
                    if ruta_limpia and key not in fotos_antes_por_act:
                        fotos_antes_por_act[key] = f"/static/{ruta_limpia}"

                cur.execute(
                    """
                    SELECT id_auditoria, ruta_archivo
                    FROM dbo.Auditorias_Fotos
                    ORDER BY id
                    """
                )
                for auid_f, ruta_arch in cur.fetchall():
                    key = str(auid_f).strip()
                    ruta_limpia = (ruta_arch or "").strip().lstrip("/")
                    if ruta_limpia and key not in fotos_despues_por_aud:
                        fotos_despues_por_aud[key] = f"/static/{ruta_limpia}"

            resultado = []
            for r in filas:
                auid = str(r[0]).strip()
                aid = str(r[2]).strip()
                f_fin = r[1]
                f_ini = r[3]
                f_inc = r[8]
                fecha_fin_iso = (
                    f_fin.strftime("%Y-%m-%dT%H:%M:%S")
                    if isinstance(f_fin, datetime)
                    else str(f_fin or "")[:19]
                )
                resultado.append({
                    "id": auid,
                    "fecha": fecha_fin_iso,
                    "fecha_final_txt": _formatear_dt_vista(f_fin),
                    "id_actividad": aid,
                    "fecha_inicio_txt": _formatear_dt_vista(f_ini),
                    "auditor": (r[4] or "").strip() or "--",
                    "estado": (r[5] or "").strip() or "--",
                    "observacion": (r[6] or "").strip() if r[6] else "--",
                    "id_incidencia": str(r[7]).strip() if r[7] else "--",
                    "fecha_incidencia_txt": _formatear_dt_vista(f_inc) if f_inc else _formatear_dt_vista(f_ini),
                    "id_orden": str(r[9]).strip() if r[9] else "--",
                    "cuadrilla": (r[10] or "").strip() if r[10] else "--",
                    "trabajo": (r[11] or "").strip() if r[11] else "--",
                    "departamento": (r[12] or "Sin departamento").strip(),
                    "color": (r[13] or "#F88331").strip(),
                    "foto_antes": fotos_antes_por_act.get(aid, ""),
                    "foto_despues": fotos_despues_por_aud.get(auid, ""),
                })
            return resultado
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar auditorías para Reporte 3: {exc}") from exc


def listar_reporte4_denuncias_bd():
    """
    Devuelve todas las denuncias (dbo.Denuncias) con joins relacionales a
    Categorias, Departamentos, Zonas, Asignar_rutas (fecha asignación / inspector),
    Incidencias y Auditorias para el Reporte #4.
    Regla de nulos: ciudadano NULL -> 'Anónimo'; cualquier otro dato NULL -> '--'.
    """
    consulta = """
        SELECT
            dn.id,
            dn.fecha,
            dn.id_actividad,
            dn.Nombre_denunciante,
            dn.Contacto,
            cat.Nombre AS categoria,
            cat.Prioridad AS prioridad,
            d.Nombre AS departamento,
            d.Codigod_de_color AS color,
            z.Nombre AS zona,
            dn.Latitud,
            dn.Longitud,
            dn.Referencia,
            dn.[Descripción],
            dn.Estado,
            rt.fecha_asignacion,
            LTRIM(RTRIM(CONCAT(COALESCE(ui.Nombre, ''), ' ', COALESCE(ui.Apellido, '')))) AS inspector_ruta,
            inc.fecha AS fecha_inspeccion,
            au.fecha AS fecha_cierre
        FROM dbo.Denuncias AS dn
        INNER JOIN dbo.Categorias AS cat ON cat.id = dn.id_categoria
        INNER JOIN dbo.Departamentos AS d ON d.id = dn.id_departamento
        LEFT JOIN dbo.Zonas AS z ON z.id = dn.id_zona
        OUTER APPLY (
            SELECT TOP 1 r.fecha_asignacion, r.id_inspector
            FROM dbo.Asignar_rutas AS r
            WHERE r.id_denuncia = dn.id
            ORDER BY r.fecha_asignacion DESC, r.id DESC
        ) AS rt
        LEFT JOIN dbo.Usuarios AS ui ON ui.id = rt.id_inspector
        OUTER APPLY (
            SELECT TOP 1 i.fecha
            FROM dbo.Incidencias AS i
            WHERE i.id_actividad = dn.id_actividad
            ORDER BY i.fecha DESC, i.id DESC
        ) AS inc
        OUTER APPLY (
            SELECT TOP 1 a.fecha
            FROM dbo.Auditorias AS a
            WHERE a.id_actividad = dn.id_actividad AND LOWER(a.Estado) = 'terminado'
            ORDER BY a.fecha DESC, a.id DESC
        ) AS au
        ORDER BY dn.fecha DESC, dn.id DESC
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta)
            resultado = []
            for r in cur.fetchall():
                f_rec = r[1]
                f_asig = r[15]
                f_insp = r[17]
                f_cierre = r[18]
                fecha_iso = (
                    f_rec.strftime("%Y-%m-%dT%H:%M:%S")
                    if isinstance(f_rec, datetime)
                    else str(f_rec or "")[:19]
                )
                fecha_cierre_iso = (
                    f_cierre.strftime("%Y-%m-%dT%H:%M:%S")
                    if isinstance(f_cierre, datetime)
                    else ""
                )
                ciudadano = (r[3] or "").strip() if r[3] else "Anónimo"
                contacto = (r[4] or "").strip() if r[4] else "--"
                referencia = (r[12] or "").strip() if r[12] else "--"
                descripcion = (r[13] or "").strip() if r[13] else "--"
                zona = (r[9] or "").strip() if r[9] else "--"
                insp_ruta = (r[16] or "").strip() if r[16] else "--"
                resultado.append({
                    "id": str(r[0]).strip(),
                    "fecha": fecha_iso,
                    "fecha_txt": _formatear_dt_vista(f_rec) if f_rec else "--",
                    "id_actividad": str(r[2]).strip() if r[2] else "--",
                    "ciudadano": ciudadano,
                    "contacto": contacto,
                    "categoria": (r[5] or "").strip() if r[5] else "--",
                    "prioridad": (r[6] or "").strip() if r[6] else "--",
                    "departamento": (r[7] or "").strip() if r[7] else "--",
                    "color": (r[8] or "#F88331").strip(),
                    "zona": zona,
                    "lat": float(r[10]) if r[10] is not None else None,
                    "lng": float(r[11]) if r[11] is not None else None,
                    "referencia": referencia,
                    "descripcion": descripcion,
                    "estado": (r[14] or "").strip() if r[14] else "--",
                    "fecha_asignacion_txt": _formatear_dt_vista(f_asig) if f_asig else "--",
                    "inspector": insp_ruta,
                    "fecha_inspeccion_txt": _formatear_dt_vista(f_insp) if f_insp else "--",
                    "fecha_cierre": fecha_cierre_iso,
                    "fecha_cierre_txt": _formatear_dt_vista(f_cierre) if f_cierre else "--",
                })
            return resultado
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar denuncias para Reporte 4: {exc}") from exc


def listar_reporte5_actividades_bd():
    """
    Devuelve todas las actividades (dbo.Actividad) con su fecha de creación,
    estado y departamento (resuelto relacionalmente vía Incidencias/Denuncias
    -> Categorias -> Departamentos) más el catálogo de departamentos operativos
    para el Reporte #5 (Resumen Ejecutivo de Incidencias por Código de Color).
    """
    consulta_act = """
        SELECT
            a.id,
            a.fecha_creacion,
            a.estado,
            d.id AS depto_id,
            d.Nombre AS departamento,
            d.Codigod_de_color AS color
        FROM dbo.Actividad AS a
        OUTER APPLY (
            SELECT TOP 1 i.id_categoria
            FROM dbo.Incidencias AS i
            WHERE i.id_actividad = a.id
            ORDER BY i.fecha DESC, i.id DESC
        ) AS inc
        OUTER APPLY (
            SELECT TOP 1 dn.id_categoria
            FROM dbo.Denuncias AS dn
            WHERE dn.id_actividad = a.id
            ORDER BY dn.fecha DESC, dn.id DESC
        ) AS den
        INNER JOIN dbo.Categorias AS cat ON cat.id = COALESCE(inc.id_categoria, den.id_categoria)
        INNER JOIN dbo.Departamentos AS d ON d.id = cat.id_Departamento
        ORDER BY a.fecha_creacion DESC, a.id DESC
    """
    consulta_deptos = """
        SELECT id, Nombre, Codigod_de_color
        FROM dbo.Departamentos
        ORDER BY id
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta_act)
            actividades = []
            for r in cur.fetchall():
                fc = r[1]
                fecha_iso = (
                    fc.strftime("%Y-%m-%dT%H:%M:%S")
                    if isinstance(fc, datetime)
                    else str(fc or "")[:19]
                )
                actividades.append({
                    "id": str(r[0]).strip(),
                    "fecha": fecha_iso,
                    "estado": (r[2] or "").strip(),
                    "depto_id": str(r[3]).strip(),
                    "departamento": (r[4] or "").strip(),
                    "color": (r[5] or "#F88331").strip(),
                })

            cur.execute(consulta_deptos)
            deptos_operativos = []
            excluidos = {"administracion", "inspectores"}
            for dr in cur.fetchall():
                nom = (dr[1] or "").strip()
                if _normalizar_texto(nom) in excluidos:
                    continue
                deptos_operativos.append({
                    "id": str(dr[0]).strip(),
                    "nombre": nom,
                    "color": (dr[2] or "#F88331").strip(),
                })
            return actividades, deptos_operativos
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar actividades para Reporte 5: {exc}") from exc


def listar_reporte6_tiempos_bd():
    """
    Devuelve la línea base histórica (dbo.Respuesta_Viejo) por departamento y el
    detalle de actividades terminadas (con auditoría en estado 'Terminado') con
    su duración real en horas para el Reporte #6 (Indicador de Tiempos de Respuesta).
    """
    consulta_base = """
        SELECT rv.id, rv.id_departamento, d.Nombre, d.Codigod_de_color, rv.tiempo_respuesta_horas
        FROM dbo.Respuesta_Viejo AS rv
        INNER JOIN dbo.Departamentos AS d ON d.id = rv.id_departamento
        ORDER BY rv.id
    """
    consulta_terminadas = """
        SELECT
            a.id,
            a.fecha_creacion,
            au.fecha_fin,
            COALESCE(ci.id_Departamento, cd.id_Departamento) AS depto_id,
            d.Nombre AS departamento,
            d.Codigod_de_color AS color
        FROM dbo.Actividad AS a
        INNER JOIN (
            SELECT id_actividad, MAX(fecha) AS fecha_fin
            FROM dbo.Auditorias
            WHERE LOWER(Estado) = 'terminado'
            GROUP BY id_actividad
        ) AS au ON au.id_actividad = a.id
        OUTER APPLY (
            SELECT TOP 1 c.id_Departamento
            FROM dbo.Incidencias AS i
            INNER JOIN dbo.Categorias AS c ON c.id = i.id_categoria
            WHERE i.id_actividad = a.id
            ORDER BY i.fecha DESC, i.id DESC
        ) AS ci
        OUTER APPLY (
            SELECT TOP 1 c.id_Departamento
            FROM dbo.Denuncias AS dn
            INNER JOIN dbo.Categorias AS c ON c.id = dn.id_categoria
            WHERE dn.id_actividad = a.id
            ORDER BY dn.fecha DESC, dn.id DESC
        ) AS cd
        LEFT JOIN dbo.Departamentos AS d ON d.id = COALESCE(ci.id_Departamento, cd.id_Departamento)
        WHERE LOWER(a.estado) = 'terminado'
        ORDER BY a.fecha_creacion DESC, a.id DESC
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta_base)
            lineas_base = []
            for r in cur.fetchall():
                lineas_base.append({
                    "id": str(r[0]).strip(),
                    "depto_id": str(r[1]).strip(),
                    "departamento": (r[2] or "").strip(),
                    "color": (r[3] or "#F88331").strip(),
                    "tiempo_viejo_horas": round(float(r[4] or 0), 2),
                })

            cur.execute(consulta_terminadas)
            actividades = []
            for r in cur.fetchall():
                f_ini = r[1]
                f_fin = r[2]
                if isinstance(f_ini, datetime) and isinstance(f_fin, datetime):
                    horas = max(0.0, (f_fin - f_ini).total_seconds() / 3600.0)
                else:
                    horas = 0.0
                fecha_iso = (
                    f_ini.strftime("%Y-%m-%dT%H:%M:%S")
                    if isinstance(f_ini, datetime)
                    else str(f_ini or "")[:19]
                )
                fecha_fin_iso = (
                    f_fin.strftime("%Y-%m-%dT%H:%M:%S")
                    if isinstance(f_fin, datetime)
                    else str(f_fin or "")[:19]
                )
                actividades.append({
                    "id": str(r[0]).strip(),
                    "fecha": fecha_iso,
                    "fecha_fin": fecha_fin_iso,
                    "depto_id": str(r[3]).strip() if r[3] else "",
                    "departamento": (r[4] or "").strip() if r[4] else "Sin asignar",
                    "color": (r[5] or "#F88331").strip(),
                    "horas": round(horas, 2),
                })
            return lineas_base, actividades
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar tiempos de respuesta para Reporte 6: {exc}") from exc


# --- Procesos administrativos y Reporte #7: Ahorros por reprocesos ----------
def listar_ahorros_reprocesos_bd():
    """
    Devuelve la configuración base (dbo.Ahorro_Reprocesos_Config) y los
    movimientos registrados (dbo.Ahorro_Reprocesos_Movimientos) para el
    apartado 'Adjuntar valor de gasto final' y el Reporte #7.
    """
    consulta_cfg = """
        SELECT
            id,
            anio,
            gasto_cuadrillas_base,
            perdida_reproceso_base,
            porcentaje_reduccion_obj,
            costo_sistema_anual,
            fecha_actualizacion
        FROM dbo.Ahorro_Reprocesos_Config
        ORDER BY anio DESC, id DESC
    """
    consulta_mov = """
        SELECT
            m.id,
            m.id_config,
            c.anio,
            m.concepto,
            m.gasto_cuadrillas_ahora,
            m.perdida_reproceso_ahora,
            m.fecha_registro
        FROM dbo.Ahorro_Reprocesos_Movimientos AS m
        INNER JOIN dbo.Ahorro_Reprocesos_Config AS c ON c.id = m.id_config
        ORDER BY m.fecha_registro DESC, m.id DESC
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta_cfg)
            configs = []
            for r in cur.fetchall():
                f_act = r[6]
                configs.append({
                    "id": str(r[0]).strip(),
                    "anio": int(r[1]),
                    "gasto_cuadrillas_base": round(float(r[2] or 0), 2),
                    "perdida_reproceso_base": round(float(r[3] or 0), 2),
                    "porcentaje_reduccion_obj": round(float(r[4] or 0), 2),
                    "costo_sistema_anual": round(float(r[5] or 0), 2),
                    "fecha_txt": _formatear_dt_vista(f_act) if f_act else "--",
                })

            cur.execute(consulta_mov)
            movimientos = []
            for r in cur.fetchall():
                f_reg = r[6]
                fecha_iso = (
                    f_reg.strftime("%Y-%m-%dT%H:%M:%S")
                    if isinstance(f_reg, datetime)
                    else str(f_reg or "")[:19]
                )
                movimientos.append({
                    "id": str(r[0]).strip(),
                    "id_config": str(r[1]).strip(),
                    "anio": int(r[2]),
                    "concepto": (r[3] or "").strip(),
                    "gasto_cuadrillas_ahora": round(float(r[4] or 0), 2),
                    "perdida_reproceso_ahora": round(float(r[5] or 0), 2),
                    "fecha": fecha_iso,
                    "fecha_txt": _formatear_dt_vista(f_reg) if f_reg else "--",
                })
            return configs, movimientos
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar ahorros por reprocesos: {exc}") from exc


def obtener_movimiento_ahorro_bd(mid):
    """Obtiene un movimiento específico de dbo.Ahorro_Reprocesos_Movimientos."""
    mid_limpio = (mid or "").strip()
    if not mid_limpio:
        return None
    consulta = """
        SELECT
            m.id,
            m.id_config,
            c.anio,
            m.concepto,
            m.gasto_cuadrillas_ahora,
            m.perdida_reproceso_ahora,
            m.fecha_registro
        FROM dbo.Ahorro_Reprocesos_Movimientos AS m
        INNER JOIN dbo.Ahorro_Reprocesos_Config AS c ON c.id = m.id_config
        WHERE m.id = ?
    """
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(consulta, (mid_limpio,))
            r = cur.fetchone()
            if not r:
                return None
            return {
                "id": str(r[0]).strip(),
                "id_config": str(r[1]).strip(),
                "anio": int(r[2]),
                "concepto": (r[3] or "").strip(),
                "gasto_cuadrillas_ahora": round(float(r[4] or 0), 2),
                "perdida_reproceso_ahora": round(float(r[5] or 0), 2),
                "fecha_txt": _formatear_dt_vista(r[6]) if r[6] else "--",
            }
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar movimiento de ahorro: {exc}") from exc


def _validar_movimiento_ahorro(id_config, concepto, gasto_txt, perdida_txt):
    errores = []
    cfg_id = (id_config or "").strip()
    conc = (concepto or "").strip()
    if not cfg_id:
        errores.append("Seleccione una configuración anual válida.")
    if len(conc) < 3:
        errores.append("Ingrese un concepto descriptivo de al menos 3 caracteres.")
    elif len(conc) > 150:
        errores.append("El concepto no puede exceder los 150 caracteres.")

    def _parse_dec(txt, etiqueta):
        s = (str(txt) if txt is not None else "").strip().replace(",", "")
        if s == "":
            return Decimal("0.00")
        try:
            val = Decimal(s).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        except (InvalidOperation, ValueError):
            errores.append(f"{etiqueta} debe ser un valor numérico válido (ej. 15400.00 o -5000.00).")
            return None
        if abs(val) > Decimal("9999999999.99"):
            errores.append(f"{etiqueta} excede el límite permitido (DECIMAL(12,2)).")
            return None
        return val

    gasto = _parse_dec(gasto_txt, "Ajuste de gasto en cuadrillas")
    perdida = _parse_dec(perdida_txt, "Ajuste de pérdida por reprocesos")
    if gasto is not None and perdida is not None and gasto == 0 and perdida == 0:
        errores.append("Debe ingresar un monto distinto de 0 en gasto en cuadrillas o en pérdida por reprocesos.")
    return cfg_id, conc, gasto, perdida, errores


def crear_movimiento_ahorro_bd(id_config, concepto, gasto_txt, perdida_txt):
    """Inserta un nuevo movimiento en dbo.Ahorro_Reprocesos_Movimientos (ARM-YYYY-XXXXXX)."""
    cfg_id, conc, gasto, perdida, errores = _validar_movimiento_ahorro(
        id_config, concepto, gasto_txt, perdida_txt
    )
    if errores:
        return None, errores
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute("SELECT 1 FROM dbo.Ahorro_Reprocesos_Config WHERE id = ?", (cfg_id,))
            if not cur.fetchone():
                return None, ["La configuración anual seleccionada no existe."]

            nuevo_id = generar_siguiente_id(cur, "Ahorro_Reprocesos_Movimientos", "ARM", 2026)
            ahora = datetime.now()
            cur.execute(
                """
                INSERT INTO dbo.Ahorro_Reprocesos_Movimientos (
                    id, id_config, concepto, gasto_cuadrillas_ahora, perdida_reproceso_ahora, fecha_registro
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (nuevo_id, cfg_id, conc, gasto, perdida, ahora),
            )
            conn.commit()
            return {
                "id": nuevo_id,
                "id_config": cfg_id,
                "concepto": conc,
                "gasto_cuadrillas_ahora": float(gasto),
                "perdida_reproceso_ahora": float(perdida),
                "fecha_txt": _formatear_dt_vista(ahora),
            }, []
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al registrar movimiento de ahorro: {exc}") from exc


def actualizar_movimiento_ahorro_bd(mid, id_config, concepto, gasto_txt, perdida_txt):
    """Actualiza un movimiento existente en dbo.Ahorro_Reprocesos_Movimientos."""
    mid_limpio = (mid or "").strip()
    cfg_id, conc, gasto, perdida, errores = _validar_movimiento_ahorro(
        id_config, concepto, gasto_txt, perdida_txt
    )
    if errores:
        return None, errores
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute("SELECT 1 FROM dbo.Ahorro_Reprocesos_Movimientos WHERE id = ?", (mid_limpio,))
            if not cur.fetchone():
                return None, [f"El movimiento {mid_limpio} no existe."]
            cur.execute("SELECT 1 FROM dbo.Ahorro_Reprocesos_Config WHERE id = ?", (cfg_id,))
            if not cur.fetchone():
                return None, ["La configuración anual seleccionada no existe."]

            cur.execute(
                """
                UPDATE dbo.Ahorro_Reprocesos_Movimientos
                SET id_config = ?, concepto = ?, gasto_cuadrillas_ahora = ?, perdida_reproceso_ahora = ?
                WHERE id = ?
                """,
                (cfg_id, conc, gasto, perdida, mid_limpio),
            )
            conn.commit()
            return {
                "id": mid_limpio,
                "id_config": cfg_id,
                "concepto": conc,
                "gasto_cuadrillas_ahora": float(gasto),
                "perdida_reproceso_ahora": float(perdida),
            }, []
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al actualizar movimiento de ahorro: {exc}") from exc


def eliminar_movimiento_ahorro_bd(mid):
    """Elimina un movimiento de dbo.Ahorro_Reprocesos_Movimientos."""
    mid_limpio = (mid or "").strip()
    if not mid_limpio:
        return False
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM dbo.Ahorro_Reprocesos_Movimientos WHERE id = ?", (mid_limpio,))
            borradas = cur.rowcount
            conn.commit()
            return borradas > 0
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al eliminar movimiento de ahorro: {exc}") from exc


def listar_reporte8_emergencias_bd():
    """
    Devuelve los datos consolidados para el Reporte #8 (Ad Hoc de Emergencias):
      - reportes: lista unificada de incidencias vinculadas a emergencias (COMUN y MAQUINARIA)
        y registros del Río Ulúa (RIO_ULUA) con joins relacionales a Emergencias,
        Departamentos, Categorias, Zonas, Usuarios e Incidencias_Fotos.
      - maquinarias_por_em: dict {id_emergencia: [{modelo, unidades}]}
      - rio_por_em: dict {id_emergencia: {umbral, puntos: [{id, label, fecha_txt, v, inspector}]}}
    """
    consulta_inc = """
        SELECT
            i.id,
            i.fecha,
            i.id_actividad,
            i.id_emergencia,
            e.tipo AS tipo_emergencia,
            e.nombre_evento,
            e.zona_vulnerable_afectada,
            COALESCE(z.Nombre, e.zona_vulnerable_afectada) AS zona,
            cat.Nombre AS categoria,
            d.Nombre AS departamento,
            d.Codigod_de_color AS color,
            LTRIM(RTRIM(CONCAT(COALESCE(u.Nombre, ''), ' ', COALESCE(u.Apellido, '')))) AS inspector,
            i.Estado,
            i.Referencia,
            i.Latitud,
            i.Longitud,
            i.[Descripción],
            ft.ruta_archivo
        FROM dbo.Incidencias AS i
        INNER JOIN dbo.Emergencias AS e ON e.id = i.id_emergencia
        INNER JOIN dbo.Categorias AS cat ON cat.id = i.id_categoria
        INNER JOIN dbo.Departamentos AS d ON d.id = i.id_departamento
        LEFT JOIN dbo.Zonas AS z ON z.id = i.id_zona
        LEFT JOIN dbo.Usuarios AS u ON u.id = i.id_inspector
        OUTER APPLY (
            SELECT TOP 1 f.ruta_archivo
            FROM dbo.Incidencias_Fotos AS f
            WHERE f.id_incidencia = i.id
            ORDER BY f.id ASC
        ) AS ft
        WHERE i.id_emergencia IS NOT NULL
        ORDER BY i.fecha DESC, i.id DESC
    """
    consulta_rio = """
        SELECT
            r.id,
            r.id_emergencia,
            e.tipo AS tipo_emergencia,
            e.nombre_evento,
            e.zona_vulnerable_afectada,
            LTRIM(RTRIM(CONCAT(COALESCE(u.Nombre, ''), ' ', COALESCE(u.Apellido, '')))) AS inspector,
            r.fecha_registro,
            r.cota_max_m,
            r.nivel_alerta_m
        FROM dbo.Registro_Rio_Ulua AS r
        INNER JOIN dbo.Emergencias AS e ON e.id = r.id_emergencia
        LEFT JOIN dbo.Usuarios AS u ON u.id = r.id_inspector
        ORDER BY r.fecha_registro ASC, r.id ASC
    """
    consulta_maq = """
        SELECT
            md.id_emergencia,
            m.modelo,
            md.unidades_desplegadas
        FROM dbo.Maquinarias_desplegadas AS md
        INNER JOIN dbo.Maquinarias AS m ON m.id = md.id_maquinaria
        ORDER BY md.id_emergencia, m.modelo
    """
    meses_cortos = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
    try:
        with db.conexion() as conn:
            cur = conn.cursor()

            reportes = []
            cur.execute(consulta_inc)
            for r in cur.fetchall():
                f_dt = r[1]
                fecha_iso = (
                    f_dt.strftime("%Y-%m-%dT%H:%M:%S")
                    if isinstance(f_dt, datetime)
                    else str(f_dt or "")[:19]
                )
                lat = float(r[14]) if r[14] is not None else None
                lng = float(r[15]) if r[15] is not None else None
                gps = f"{lat:.6f}° N, {abs(lng):.6f}° O" if (lat is not None and lng is not None) else "--"
                ruta = (r[17] or "").strip().lstrip("/") if r[17] else ""
                foto_url = f"/static/{ruta}" if ruta else ""
                reportes.append({
                    "origen": "INCIDENCIA",
                    "cod_reporte": str(r[0]).strip(),
                    "id_actividad": str(r[2]).strip() if r[2] else "",
                    "id_emergencia": str(r[3]).strip(),
                    "tipo_emergencia": (r[4] or "COMUN").strip().upper(),
                    "nombre_emergencia": (r[5] or "").strip(),
                    "zona": (r[7] or "--").strip(),
                    "categoria": (r[8] or "--").strip(),
                    "departamento": (r[9] or "Unidad Ambiental").strip(),
                    "color": (r[10] or "#2E9E4B").strip(),
                    "inspector": (r[11] or "--").strip() or "--",
                    "estado": (r[12] or "--").strip(),
                    "referencia": (r[13] or "--").strip() or "--",
                    "gps": gps,
                    "descripcion": (r[16] or "--").strip() or "--",
                    "foto": foto_url,
                    "fecha": fecha_iso,
                    "fecha_txt": _formatear_dt_vista(f_dt) if f_dt else "--",
                    "cota_max_m": None,
                    "nivel_alerta_m": None,
                })

            rio_por_em = {}
            cur.execute(consulta_rio)
            for r in cur.fetchall():
                rid = str(r[0]).strip()
                em_id = str(r[1]).strip()
                tipo_em = (r[2] or "RIO_ULUA").strip().upper()
                nom_em = (r[3] or "Crecida histórica del Río Ulúa").strip()
                zona_em = (r[4] or "Monterrey").strip()
                insp = (r[5] or "--").strip() or "--"
                f_dt = r[6]
                cota = round(float(r[7] or 0), 2)
                umbral = round(float(r[8] or 10.0), 2)
                fecha_iso = (
                    f_dt.strftime("%Y-%m-%dT%H:%M:%S")
                    if isinstance(f_dt, datetime)
                    else str(f_dt or "")[:19]
                )
                fecha_txt = _formatear_dt_vista(f_dt) if f_dt else "--"
                if isinstance(f_dt, datetime):
                    etiqueta = f"{meses_cortos[f_dt.month - 1]} {str(f_dt.year)[-2:]}"
                else:
                    etiqueta = fecha_iso[:7]
                estado_rio = "En alerta" if cota > umbral else "Registrada"

                bucket = rio_por_em.setdefault(em_id, {"umbral": umbral, "puntos": []})
                bucket["umbral"] = umbral
                bucket["puntos"].append({
                    "id": rid,
                    "label": etiqueta,
                    "fecha_txt": fecha_txt,
                    "v": cota,
                    "inspector": insp,
                })

                reportes.append({
                    "origen": "RIO_ULUA",
                    "cod_reporte": rid,
                    "id_actividad": "",
                    "id_emergencia": em_id,
                    "tipo_emergencia": tipo_em,
                    "nombre_emergencia": nom_em,
                    "zona": zona_em,
                    "categoria": "Monitoreo Río Ulúa",
                    "departamento": "Unidad Ambiental",
                    "color": "#2E9E4B",
                    "inspector": insp,
                    "estado": estado_rio,
                    "referencia": f"Estación hidrométrica Río Ulúa · {zona_em}",
                    "gps": "--",
                    "descripcion": "",
                    "foto": "",
                    "fecha": fecha_iso,
                    "fecha_txt": fecha_txt,
                    "cota_max_m": cota,
                    "nivel_alerta_m": umbral,
                })

            maquinarias_por_em = {}
            cur.execute(consulta_maq)
            for r in cur.fetchall():
                em_id = str(r[0]).strip()
                maquinarias_por_em.setdefault(em_id, []).append({
                    "modelo": (r[1] or "").strip(),
                    "unidades": int(r[2] or 0),
                })

            reportes.sort(key=lambda x: (x["fecha"], x["cod_reporte"]), reverse=True)
            return reportes, maquinarias_por_em, rio_por_em
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al consultar emergencias para Reporte 8: {exc}") from exc


def obtener_inspector_asignado_denuncia_bd(id_denuncia):
    """
    Consulta dbo.Asignar_rutas y devuelve el id_inspector al que fue asignada
    la denuncia, o None si aún no ha sido asignada a ningún inspector.
    """
    did = (id_denuncia or "").strip()
    if not did:
        return None
    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT TOP 1 id_inspector
                FROM dbo.Asignar_rutas
                WHERE id_denuncia = ?
                ORDER BY fecha_asignacion DESC, id DESC
                """,
                (did,),
            )
            r = cur.fetchone()
            return str(r[0]).strip() if r and r[0] else None
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al verificar asignación de denuncia: {exc}") from exc


def actualizar_denuncia_inspector_bd(
    id_denuncia,
    id_inspector_actual,
    id_categoria,
    id_zona,
    nombre_denunciante,
    contacto,
    lat_txt,
    lng_txt,
    referencia,
    descripcion,
):
    """
    Permite a un inspector editar una denuncia en dbo.Denuncias siempre que no haya
    sido asignada en dbo.Asignar_rutas a OTRO inspector. No modifica fecha ni estado.
    """
    errores = []
    did = (id_denuncia or "").strip()
    iid_actual = (id_inspector_actual or "").strip()

    cat_id = (id_categoria or "").strip()
    if not cat_id:
        errores.append("Seleccione una categoría válida de la lista.")

    zona_id = (id_zona or "").strip()
    if not zona_id:
        errores.append("Seleccione una zona válida de la lista.")

    nombre_raw = (nombre_denunciante or "").strip()
    if nombre_raw:
        nombre_limpio, err = validar_nombre_persona(nombre_raw, "Nombre del denunciante")
        if err:
            errores.append(err)
    else:
        nombre_limpio = None

    contacto_limpio, err = validar_telefono_hn(contacto, obligatorio=False)
    if err:
        errores.append(err)

    lat_dec, lng_dec, errs_coord = validar_coordenadas_municipio(lat_txt, lng_txt)
    errores.extend(errs_coord)

    ref_limpia, err = validar_texto_descriptivo(referencia, "La referencia del lugar", min_len=5, max_len=150, obligatorio=False)
    if err:
        errores.append(err)

    desc_limpia, err = validar_texto_descriptivo(descripcion, "La descripción de la queja", min_len=10, max_len=500, obligatorio=True)
    if err:
        errores.append(err)

    if errores:
        return None, errores

    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute("SELECT id, id_actividad FROM dbo.Denuncias WHERE id = ?", (did,))
            df_den = cur.fetchone()
            if not df_den:
                return None, ["La denuncia seleccionada no existe."]
            act_id = str(df_den[1]).strip()

            cur.execute(
                """
                SELECT TOP 1 id_inspector
                FROM dbo.Asignar_rutas
                WHERE id_denuncia = ?
                ORDER BY fecha_asignacion DESC, id DESC
                """,
                (did,),
            )
            rf_asig = cur.fetchone()
            asignado_id = str(rf_asig[0]).strip() if rf_asig and rf_asig[0] else None
            if asignado_id and asignado_id != iid_actual:
                return None, [f"Denuncia asignada a inspector codigo: {asignado_id}"]

            cur.execute("SELECT id, Nombre, id_Departamento FROM dbo.Categorias WHERE id = ?", (cat_id,))
            cf = cur.fetchone()
            if not cf:
                return None, ["La categoría seleccionada no existe en la base de datos."]
            depto_id = str(cf[2]).strip()

            cur.execute("SELECT id, Nombre FROM dbo.Zonas WHERE id = ?", (zona_id,))
            zf = cur.fetchone()
            if not zf:
                return None, ["La zona seleccionada no existe en la base de datos."]

            try:
                cur.execute(
                    """
                    UPDATE dbo.Denuncias
                    SET id_categoria = ?, id_zona = ?, id_departamento = ?,
                        Nombre_denunciante = ?, Contacto = ?, Latitud = ?, Longitud = ?,
                        Referencia = ?, [Descripción] = ?
                    WHERE id = ?
                    """,
                    (
                        cat_id, zona_id, depto_id,
                        nombre_limpio, contacto_limpio, lat_dec, lng_dec,
                        ref_limpia, desc_limpia, did,
                    ),
                )
                cur.execute(
                    """
                    UPDATE dbo.Asignar_rutas
                    SET id_zona = ?, Latitud = ?, Longitud = ?
                    WHERE id_denuncia = ? AND Estado = 'Asignada'
                    """,
                    (zona_id, lat_dec, lng_dec, did),
                )
                conn.commit()
            except pyodbc.Error:
                conn.rollback()
                raise

            return {
                "id": did,
                "id_actividad": act_id,
                "id_categoria": cat_id,
                "id_zona": zona_id,
                "id_departamento": depto_id,
            }, None
    except pyodbc.IntegrityError:
        return None, ["No se pudo actualizar la denuncia por una restricción de la base de datos."]
    except pyodbc.Error as exc:
        raise db.ErrorConexionBD(f"Error al actualizar denuncia en BD: {exc}") from exc


def tiene_ruta_pendiente(iid):
    return any(r["inspector_id"] == iid and r["estado"] == "Pendiente" for r in RUTAS)


# --- Incidencias -----------------------------------------------------------
def listar_incidencias(depto=None):
    """Todas las incidencias, o solo las de un departamento."""
    return [i for i in INCIDENCIAS if not depto or i["depto"] == depto]


def obtener_incidencia(iid):
    return next((i for i in INCIDENCIAS if i["id"] == iid), None)


def actualizar_incidencia(iid, campos):
    inc = obtener_incidencia(iid)
    inc.update(campos)
    if "tipo" in campos:
        inc["depto"] = tipo_a_depto(campos["tipo"]) or inc["depto"]


def informes_de(iid):
    return [x for x in INFORMES if x["incidencia"] == iid]


def eliminar_incidencia(iid, motivo, quien):
    inc = obtener_incidencia(iid)
    INCIDENCIAS.remove(inc)
    HISTORIAL.append({"tipo": "Incidencia", "id": iid, "resumen": f'{inc["tipo"]} - {inc["zona"]}',
                      "motivo": motivo, "quien": quien, "fecha": hoy()})


def crear_incidencia(campos, autor):
    """Incidencia nueva reportada por un inspector (queda 'Visitado')."""
    inc = {"id": _siguiente("", INCIDENCIAS), "estado": "Visitado", "inspector": autor, "cierre": None,
           "foto": None, "por_auditar": False}
    inc.update(campos)
    INCIDENCIAS.append(inc)
    agregar_informe(inc["id"], "Inspección", autor, inc["detalles"], inc["foto"], inc["fecha"])
    return inc


def agregar_informe(iid, tipo, autor, texto, foto=None, fecha=None):
    INFORMES.append({"incidencia": iid, "tipo": tipo, "autor": autor, "fecha": fecha or hoy(),
                     "texto": texto, "foto": foto})


# --- Departamentos: actividades y contrarreportes ---------------------------
def crear_actividad(iid, personal, fecha, instrucciones, autor):
    inc = obtener_incidencia(iid)
    act = {"id": _siguiente("A", ACTIVIDADES), "incidencia": iid, "depto": inc["depto"], "personal": personal,
           "fecha": fecha, "instrucciones": instrucciones, "autor": autor}
    ACTIVIDADES.append(act)
    if inc["estado"] != "Terminado":
        inc["estado"] = "Trabajando"
    return act


def registrar_contrarreporte(iid, autor, texto, foto=None):
    agregar_informe(iid, "Contrarreporte", autor, texto, foto)
    obtener_incidencia(iid)["por_auditar"] = True


def actividades_de_depto(depto):
    return [a for a in ACTIVIDADES if a["depto"] == depto]


def contrarreportes_de_depto(depto):
    ids = {i["id"] for i in INCIDENCIAS if i["depto"] == depto}
    return [x for x in INFORMES if x["tipo"] == "Contrarreporte" and x["incidencia"] in ids]


# --- Rutas -----------------------------------------------------------------
def listar_rutas(inspector_id, estado="Pendiente"):
    return [r for r in RUTAS if r["inspector_id"] == inspector_id and r["estado"] == estado]


def obtener_ruta(rid):
    return next((r for r in RUTAS if r["id"] == rid), None)


def crear_ruta(campos):
    ruta = {"id": _siguiente("R", RUTAS), "estado": "Pendiente", "incidencia": None, "notas": ""}
    ruta.update(campos)
    RUTAS.append(ruta)
    return ruta


def actualizar_ruta(rid, campos):
    obtener_ruta(rid).update(campos)


def completar_ruta(rid, resultado, autor, foto=None, trabajo_completo=None):
    """El inspector registra la evidencia de su visita. Una auditoria puede cerrar la incidencia."""
    ruta = obtener_ruta(rid)
    ruta.update(estado="Terminada", resultado=resultado, foto=foto, realizada=hoy())
    if ruta["tipo"] == "Auditoría" and ruta["incidencia"] and obtener_incidencia(ruta["incidencia"]):
        inc = obtener_incidencia(ruta["incidencia"])
        agregar_informe(inc["id"], "Auditoría", autor, resultado, foto)
        inc["por_auditar"] = False
        if trabajo_completo:
            inc["estado"], inc["cierre"] = "Terminado", hoy()


# --- Peticiones ------------------------------------------------------------
def listar_peticiones(asignadas=False):
    lista = [p for p in PETICIONES if (p["inspector_id"] is not None) == asignadas]
    return sorted(lista, key=lambda p: (PRIORIDADES.index(p["prioridad"]), p["zona"].lower()))


def obtener_peticion(pid):
    return next((p for p in PETICIONES if p["id"] == pid), None)


def crear_peticion(campos):
    p = {"id": _siguiente("P", PETICIONES), "fecha": hoy(), "inspector_id": None, "ruta": None}
    p.update(campos)
    PETICIONES.append(p)
    return p


def asignar_peticion(pid, inspector_id, fecha, notas):
    p = obtener_peticion(pid)
    ruta = crear_ruta({"inspector_id": inspector_id, "tipo": "Visita", "zona": p["zona"], "fecha": fecha,
                       "lat": p["lat"], "lng": p["lng"], "notas": notas or p["detalles"]})
    p["inspector_id"], p["ruta"] = inspector_id, ruta["id"]


def eliminar_peticion(pid, motivo, quien):
    p = obtener_peticion(pid)
    PETICIONES.remove(p)
    HISTORIAL.append({"tipo": "Petición", "id": pid, "resumen": f'{p["detalles"]} - {p["zona"]}',
                      "motivo": motivo, "quien": quien, "fecha": hoy()})
