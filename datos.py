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
from datetime import date, datetime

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
}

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
