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
from werkzeug.security import check_password_hash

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
        "id": int(uid),
        "usuario": (usuario or "").strip(),
        "rol": rol_app,
        "rol_db": (rol_bd or "").strip(),
        "nombre": nombre_completo,
        "correo": (correo or "").strip(),
        "depto_id": int(depto_id) if depto_id is not None else None,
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

# Rutas / visitas asignadas a inspectores (IDs alineados con los inspectores de Correcciones.sql: 8..12)
RUTAS = [
    {"id": "R001", "inspector_id": 8, "tipo": "Visita", "incidencia": None, "zona": "Bendeck", "fecha": "2026-10-23",
     "lat": 15.4032, "lng": -87.7921, "notas": "", "estado": "Pendiente"},
    {"id": "R002", "inspector_id": 8, "tipo": "Visita", "incidencia": None, "zona": "Inva", "fecha": "2026-10-23",
     "lat": 15.4005, "lng": -87.7985, "notas": "", "estado": "Pendiente"},
    {"id": "R003", "inspector_id": 8, "tipo": "Auditoría", "incidencia": "005", "zona": "Palermo", "fecha": "2026-10-23",
     "lat": 15.4070, "lng": -87.7950, "notas": "Verificar nivel de ruido", "estado": "Pendiente"},
    {"id": "R004", "inspector_id": 10, "tipo": "Auditoría", "incidencia": "003", "zona": "Palermo", "fecha": "2026-10-24",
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
            cur.execute(consulta, (uid,))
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
