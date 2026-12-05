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
        "color": "#5B7CFA",  # Azul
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
    "Orden_trabajo": "OT",
    "Auditorias": "AUD",
    "Asignar_rutas": "RUT",
}

ESTADOS_ACTIVIDAD = ["Emitida", "Asignada", "Visitado", "En proceso", "Trabajando", "Terminado"]

TIPOS_EMERGENCIA = ["COMUN", "MAQUINARIA", "RIO_ULUA"]

_RE_NOMBRE = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ][A-Za-zÁÉÍÓÚÜÑáéíóúüñ\s'\-\.]{1,119}$")
_RE_CORREO_COM = re.compile(r"^[a-z0-9][a-z0-9._%+\-]{0,63}@[a-z0-9](?:[a-z0-9\-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9\-]*[a-z0-9])?)*\.com$")
_RE_USUARIO = re.compile(r"^[a-z0-9][a-z0-9._\-]{2,119}$")


def validar_nombre_persona(texto, etiqueta="Nombre"):
    """Valida que nombre o apellido sea un VARCHAR coherente (solo letras y separadores válidos)."""
    limpio = " ".join((texto or "").strip().split())
    if len(limpio) < 2:
        return None, f"{etiqueta} debe tener al menos 2 caracteres."
    if len(limpio) > 120:
        return None, f"{etiqueta} no puede exceder 120 caracteres."
    if not _RE_NOMBRE.fullmatch(limpio) or sum(c.isalpha() for c in limpio) < 2:
        return None, f"{etiqueta} solo puede contener letras y espacios (sin números ni símbolos inválidos)."
    if any(seq in limpio for seq in ("--", "''", "..")):
        return None, f"{etiqueta} contiene signos repetidos no válidos."
    return limpio, None


def validar_correo_com(texto):
    """Valida formato de correo electrónico y exige que termine en .com."""
    limpio = (texto or "").strip().lower()
    if not limpio:
        return None, "Ingrese el correo electrónico."
    if len(limpio) > 180:
        return None, "El correo electrónico no puede exceder 180 caracteres."
    if ".." in limpio or not _RE_CORREO_COM.fullmatch(limpio):
        return None, "Ingrese un correo válido que termine en .com (ej. nombre@ejemplo.com)."
    return limpio, None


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

    depto_id_limpio = (id_departamento or "").strip()
    if not depto_id_limpio:
        errores.append("Seleccione un departamento.")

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

            cur.execute("SELECT id, Nombre FROM dbo.Departamentos WHERE id = ?", (depto_id_limpio,))
            depto_fila = cur.fetchone()
            if not depto_fila:
                return None, ["El departamento seleccionado no existe en la base de datos."]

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


def _validar_datos_emergencia(tipo, nombre_evento, fecha_inicio, fecha_fin, zona):
    errores = []
    tipo_limpio = (tipo or "").strip().upper()
    if tipo_limpio not in TIPOS_EMERGENCIA:
        errores.append("El tipo solo puede ser COMUN, MAQUINARIA o RIO_ULUA.")

    nombre_ok, err = _validar_texto_catalogo(nombre_evento, "Nombre del evento")
    if err:
        errores.append(err)

    fi_dt, err = _parsear_fecha_hora(fecha_inicio, "fecha de inicio", obligatorio=True)
    if err:
        errores.append(err)

    ff_dt, err = _parsear_fecha_hora(fecha_fin, "fecha de fin", obligatorio=False)
    if err:
        errores.append(err)

    if fi_dt and ff_dt and ff_dt < fi_dt:
        errores.append("La fecha de fin no puede ser anterior a la fecha de inicio.")

    zona_limpia = (zona or "").strip() or None
    return (tipo_limpio, nombre_ok, fi_dt, ff_dt, zona_limpia), errores


def crear_emergencia_bd(tipo, nombre_evento, fecha_inicio, fecha_fin, zona):
    """Valida e inserta una emergencia en dbo.Emergencias con ID EMR-2026-000XXX."""
    (tipo_ok, nombre_ok, fi_dt, ff_dt, zona_ok), errores = _validar_datos_emergencia(
        tipo, nombre_evento, fecha_inicio, fecha_fin, zona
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
    """Actualiza una emergencia existente (permite completar fecha_fin o corregir datos)."""
    eid_limpio = (eid or "").strip()
    (tipo_ok, nombre_ok, fi_dt, ff_dt, zona_ok), errores = _validar_datos_emergencia(
        tipo, nombre_evento, fecha_inicio, fecha_fin, zona
    )
    if errores:
        return None, errores

    try:
        with db.conexion() as conn:
            cur = conn.cursor()
            cur.execute("SELECT 1 FROM dbo.Emergencias WHERE id = ?", (eid_limpio,))
            if not cur.fetchone():
                return None, ["La emergencia seleccionada no existe en la base de datos."]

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
    1) dbo.Actividad (ACT-2026-000XXX, fecha_creacion=fecha, estado='Emitida')
    2) dbo.Denuncias (DEN-2026-000XXX, id_actividad=ACT-..., Estado='Emitida')
    """
    errores = []

    fecha_dt, err = _parsear_fecha_hora(fecha_txt, "fecha", obligatorio=True)
    if err:
        errores.append(err)
    elif fecha_dt < datetime.now().replace(second=0, microsecond=0) - timedelta(minutes=5):
        errores.append("La fecha de la denuncia no puede ser una fecha u hora pasada.")

    cat_id = (id_categoria or "").strip()
    if not cat_id:
        errores.append("Seleccione una categoría válida de la lista.")

    zona_id = (id_zona or "").strip()
    if not zona_id:
        errores.append("Seleccione una zona válida de la lista.")

    depto_id = (id_departamento or "").strip()

    nombre_limpio = " ".join((nombre_denunciante or "").strip().split()) or None
    if nombre_limpio and len(nombre_limpio) > 150:
        errores.append("El nombre del denunciante no puede exceder 150 caracteres.")

    contacto_limpio = " ".join((contacto or "").strip().split()) or None
    if contacto_limpio and len(contacto_limpio) > 150:
        errores.append("El contacto no puede exceder 150 caracteres.")

    lat_dec, err = _parsear_coordenada(lat_txt, -90, 90, "latitud")
    if err:
        errores.append(err)
    lng_dec, err = _parsear_coordenada(lng_txt, -180, 180, "longitud")
    if err:
        errores.append(err)

    ref_limpia = (referencia or "").strip() or None
    if ref_limpia and len(ref_limpia) > 255:
        errores.append("La referencia no puede exceder 255 caracteres.")

    desc_limpia = (descripcion or "").strip()
    if len(desc_limpia) < 5:
        errores.append("Describa los detalles de la queja (mínimo 5 caracteres).")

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

            # Si no llegó id_departamento desde el formulario, se autocompleta desde la categoría
            depto_id = depto_id or str(cf[2]).strip()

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
                }
                for r in cur.fetchall()
            ]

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
                }
                for r in cur.fetchall()
            ]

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
                }
                for r in cur.fetchall()
            ]

            primero = incidencias[0] if incidencias else (denuncias[0] if denuncias else None)
            return {
                "id": str(af[0]).strip(),
                "fecha_txt": _formatear_dt_vista(af[1]),
                "estado": (af[2] or "").strip(),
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
