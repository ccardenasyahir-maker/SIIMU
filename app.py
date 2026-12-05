"""
SIIMU - Sistema de Inspeccion de Incidencias y Mantenimiento Urbano
Para correr:  python app.py   y abrir  http://127.0.0.1:5000
"""

from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, abort, flash, send_from_directory

import os
from uuid import uuid4

import datos
import db

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "cambiar-esto-en-produccion")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # fotos de hasta 16 MB
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=8)
EXTENSIONES_FOTO = {".jpg", ".jpeg", ".png", ".webp"}

ROLES = {
    "admin": "Administrador",
    "inspector": "Inspector",
    "empleado": "Empleado",
    "ciudadano": "Ciudadano",
}


# ---------------------------------------------------------------------------
# Utilidades y control de acceso por rol
# ---------------------------------------------------------------------------
def _es_ruta_api():
    return request.path.startswith("/api/")


@app.before_request
def validar_sesion_activa():
    """Revalida la sesión contra SQL Server para roles autenticados."""
    if request.endpoint in (None, "static", "inicio", "login", "salir"):
        return None

    rol = session.get("rol")
    if not rol:
        return None

    if rol not in ROLES:
        session.clear()
        return None

    if rol == "ciudadano":
        if not session.get("nombre"):
            session.clear()
        return None

    uid = session.get("uid")
    uid_valido = str(uid).strip() if isinstance(uid, (str, int)) and not isinstance(uid, bool) else ""
    if not uid_valido:
        session.clear()
        if _es_ruta_api():
            return jsonify({"error": "Sesión inválida. Inicie sesión nuevamente."}), 401
        flash("Su sesión no es válida. Inicie sesión nuevamente.", "error")
        return redirect(url_for("inicio"))

    usuario_bd = datos.obtener_usuario_por_id(uid_valido)
    if (
        not usuario_bd
        or usuario_bd["rol"] != rol
        or (rol == "empleado" and not usuario_bd["depto"])
    ):
        session.clear()
        if _es_ruta_api():
            return jsonify({"error": "Sesión revocada o permisos actualizados."}), 401
        flash("Su sesión ya no es válida o sus permisos cambiaron. Inicie sesión nuevamente.", "error")
        return redirect(url_for("inicio"))

    session["nombre"] = usuario_bd["nombre"]
    session["usuario"] = usuario_bd["usuario"]
    session["rol_db"] = usuario_bd["rol_db"]
    session["depto"] = usuario_bd["depto"]
    session["depto_id"] = usuario_bd["depto_id"]
    return None


def rol_requerido(*roles):
    """Protege una pantalla o API: exige sesión válida y uno de los roles permitidos."""
    def decorador(f):
        @wraps(f)
        def envoltura(*args, **kwargs):
            rol_actual = session.get("rol")
            if not rol_actual:
                if _es_ruta_api():
                    return jsonify({"error": "Debe iniciar sesión para acceder."}), 401
                flash("Inicie sesión para continuar.", "error")
                return redirect(url_for("inicio"))
            if rol_actual not in roles:
                if _es_ruta_api():
                    return jsonify({"error": "No tiene permisos para acceder a este recurso."}), 403
                abort(403)
            return f(*args, **kwargs)
        return envoltura
    return decorador


def _resumen_rol_sesion():
    rol = session.get("rol")
    if rol == "admin":
        return "Gestión operativa municipal, asignación de rutas, reportes y procesos administrativos."
    if rol == "inspector":
        return "Registro de incidencias en campo, seguimiento de rutas asignadas y auditorías."
    if rol == "empleado":
        depto = session.get("depto") or "su departamento"
        return f"Atención de incidencias de {depto}, asignación de personal y contrarreportes."
    return ""


@app.context_processor
def variables_globales():
    return {"sesion": session, "ROLES": ROLES, "nav_resumen": _resumen_rol_sesion()}


app.add_template_filter(datos.fcorta, "fcorta")
solo_admin = rol_requerido("admin")
solo_inspector = rol_requerido("inspector")
solo_empleado = rol_requerido("empleado")


def _guardar_foto(archivo):
    """Guarda la foto en static/uploads. Devuelve (nombre_archivo, error)."""
    if not archivo or not archivo.filename:
        return None, None
    ext = os.path.splitext(archivo.filename)[1].lower()
    if ext not in EXTENSIONES_FOTO:
        return None, "La foto debe ser JPG, PNG o WEBP."
    nombre = uuid4().hex + ext
    archivo.save(os.path.join(app.static_folder, "uploads", nombre))
    return nombre, None


@app.errorhandler(403)
def acceso_denegado(_):
    if _es_ruta_api():
        return jsonify({"error": "No tiene permisos para acceder a este recurso."}), 403
    return render_template("403.html"), 403


@app.errorhandler(db.ErrorConexionBD)
def error_base_datos(err):
    app.logger.error("Error de base de datos: %s", err)
    if _es_ruta_api():
        return jsonify({"error": "No se pudo conectar con la base de datos."}), 503
    return render_template("error_bd.html"), 503


@app.errorhandler(413)
def foto_muy_pesada(_):
    return "La foto pesa más de 16 MB. Reduzca el tamaño e intente de nuevo.", 413


def _coordenadas(form):
    """Lee latitud y longitud del formulario; devuelve (lat, lng) o None."""
    try:
        return float(form["lat"]), float(form["lng"])
    except (KeyError, ValueError):
        return None


# ---------------------------------------------------------------------------
# Inicio y login
# ---------------------------------------------------------------------------
@app.route("/")
def inicio():
    return render_template("inicio.html")


@app.route("/login/<rol>", methods=["GET", "POST"])
def login(rol):
    if rol not in ROLES:
        abort(404)

    if rol == "ciudadano":
        # Ciudadano: acceso directo y restringido al mapa sin formulario ni credenciales en BD.
        session.clear()
        session.permanent = True
        session.update(
            rol="ciudadano",
            rol_db="Ciudadano",
            usuario=None,
            nombre="Ciudadano",
            depto=None,
            depto_id=None,
            uid=None,
        )
        return redirect(url_for("mapa"))

    error = None
    usuario_previo = ""
    if request.method == "POST":
        usuario_previo = request.form.get("usuario", "").strip()
        clave = request.form.get("clave", "")
        try:
            usuario, error = datos.autenticar_portal(usuario_previo, clave, rol)
        except db.ErrorConexionBD as exc:
            app.logger.error("Error de conexión en login: %s", exc)
            usuario = None
            error = "No se pudo conectar con la base de datos. Verifique la configuración de conexión."

        if usuario:
            session.clear()
            session.permanent = True
            session.update(
                rol=usuario["rol"],
                rol_db=usuario["rol_db"],
                usuario=usuario["usuario"],
                nombre=usuario["nombre"],
                depto=usuario["depto"],
                depto_id=usuario["depto_id"],
                uid=usuario["id"],
            )
            return redirect(url_for("panel"))

    return render_template("login.html", rol=rol, error=error, usuario_previo=usuario_previo)


@app.route("/salir")
def salir():
    session.clear()
    return redirect(url_for("inicio"))


# ---------------------------------------------------------------------------
# Panel principal por rol
# ---------------------------------------------------------------------------
@app.route("/panel")
@rol_requerido("admin", "inspector", "empleado", "ciudadano")
def panel():
    if session["rol"] == "admin":
        return render_template("menu_admin.html")
    # Los demas roles entran directo a su mapa
    return redirect(url_for("mapa"))


@app.route("/mapa")
@rol_requerido("admin", "inspector", "empleado", "ciudadano")
def mapa():
    volver = url_for("panel") if session["rol"] == "admin" else None
    lista_inspectores = datos.inspectores() if session["rol"] == "admin" else []
    deptos_mapa = {
        d["nombre"]: {"color": d["color"]}
        for d in datos.listar_departamentos_bd()
        if datos._normalizar_texto(d["nombre"]) not in ("administracion", "inspectores")
    } or datos.DEPARTAMENTOS
    return render_template("mapa.html", volver=volver, departamentos=deptos_mapa,
                           contacto=datos.CONTACTO_ALCALDIA, inspectores=lista_inspectores,
                           estados=datos.ESTADOS_ACTIVIDAD)


# ---------------------------------------------------------------------------
# API de actividades / pins del mapa (conectada a SQL Server)
# ---------------------------------------------------------------------------
@app.route("/api/incidencias")
@rol_requerido("admin", "inspector", "empleado", "ciudadano")
def api_incidencias():
    rol = session["rol"]
    lista = datos.listar_actividades_mapa_bd(session["depto"] if rol == "empleado" else None)

    resultado = []
    for i in lista:
        item = {
            "id": i["id"], "depto": i["depto"], "tipo": i["tipo"], "zona": i["zona"],
            "fecha": i["fecha_txt"], "fecha_iso": i["fecha"], "estado": i["estado"],
            "detalles": i["detalles"], "referencia": i["referencia"],
            "lat": i["lat"], "lng": i["lng"],
            "color": i["color"],
            "foto": None,
        }
        if rol != "ciudadano":  # el ciudadano ve solo la información pública del pin
            item["prioridad"] = i["prioridad"]
            item["inspector"] = i["inspector"]
            item["conteos"] = i["conteos"]
        if rol == "admin":
            item["por_auditar"] = i["por_auditar"]
        resultado.append(item)
    return jsonify(resultado)


@app.route("/actividad/<aid>")
@rol_requerido("admin", "inspector", "empleado")
def actividad_detalle(aid):
    act = datos.obtener_actividad_completa_bd(aid) or abort(404)
    if session["rol"] == "empleado" and datos._normalizar_texto(act["depto"]) != datos._normalizar_texto(session.get("depto")):
        abort(403)
    return render_template("actividad_detalle.html", a=act, estados=datos.ESTADOS_ACTIVIDAD)


@app.route("/actividad/<aid>/estado", methods=["POST"])
@solo_admin
def actividad_actualizar_estado(aid):
    nuevo_estado = request.form.get("estado", "").strip()
    ok, err = datos.actualizar_estado_actividad_bd(aid, nuevo_estado)
    if ok:
        flash(f"Estado de la actividad {aid} actualizado a '{nuevo_estado}' en todos sus reportes.", "ok")
    else:
        flash(err or "No se pudo actualizar el estado.", "error")
    return redirect(url_for("actividad_detalle", aid=aid))


# ===========================================================================
# ADMINISTRADOR
# ===========================================================================
# --- Ficha de incidencia ---------------------------------------------------
def _incidencia_o_404(iid):
    inc = datos.obtener_incidencia(iid)
    if not inc:
        abort(404)
    return inc


@app.route("/incidencia/<iid>", methods=["GET", "POST"])
@solo_admin
def ficha(iid):
    inc = _incidencia_o_404(iid)
    if request.method == "POST":
        coords = _coordenadas(request.form)
        if not coords:
            flash("Las coordenadas no son válidas. Toque el mapa o escriba números.", "error")
        else:
            datos.actualizar_incidencia(iid, {
                "prioridad": request.form.get("prioridad", inc["prioridad"]),
                "tipo": request.form.get("tipo", inc["tipo"]),
                "zona": request.form.get("zona", "").strip() or inc["zona"],
                "fecha": request.form.get("fecha") or inc["fecha"],
                "detalles": request.form.get("detalles", "").strip(),
                "lat": coords[0], "lng": coords[1],
            })
            flash("Cambios guardados.", "ok")
        return redirect(url_for("ficha", iid=iid))
    return render_template("ficha.html", i=datos.obtener_incidencia(iid), color=datos.color_depto(inc["depto"]),
                           departamentos=datos.DEPARTAMENTOS, prioridades=datos.PRIORIDADES)


@app.route("/incidencia/<iid>/auditar", methods=["GET", "POST"])
@solo_admin
def auditar(iid):
    inc = _incidencia_o_404(iid)
    if request.method == "POST":
        insp = datos.obtener_inspector(request.form.get("inspector", "").strip())
        if not insp or not request.form.get("fecha"):
            flash("Elija un inspector y una fecha.", "error")
        else:
            datos.crear_ruta({"inspector_id": insp["id"], "tipo": "Auditoría", "incidencia": iid,
                              "zona": inc["zona"], "fecha": request.form["fecha"],
                              "lat": inc["lat"], "lng": inc["lng"], "notas": request.form.get("notas", "").strip()})
            flash(f"Auditoría asignada a {insp['nombre']}.", "ok")
            return redirect(url_for("ficha", iid=iid))
    return render_template("asignar.html", titulo="Auditar incidencia", inspectores=datos.inspectores(),
                           resumen=f'{inc["tipo"]} - {inc["zona"]} (incidencia {iid})',
                           volver=url_for("ficha", iid=iid), boton="Asignar auditoría", hoy=datos.hoy())


@app.route("/incidencia/<iid>/informes")
@solo_admin
def informes(iid):
    inc = _incidencia_o_404(iid)
    return render_template("informes.html", i=inc, informes=datos.informes_de(iid))


@app.route("/incidencia/<iid>/eliminar", methods=["GET", "POST"])
@solo_admin
def eliminar_incidencia(iid):
    inc = _incidencia_o_404(iid)
    if request.method == "POST":
        motivo = request.form.get("motivo", "").strip()
        if len(motivo) < 5:
            flash("Escriba el motivo de la eliminación (mínimo 5 letras).", "error")
        else:
            datos.eliminar_incidencia(iid, motivo, session["nombre"])
            flash("Incidencia eliminada. Quedó guardada en el historial.", "ok")
            return redirect(url_for("mapa"))
    return render_template("motivo.html", titulo="Eliminar incidencia", volver=url_for("ficha", iid=iid),
                           resumen=f'{inc["tipo"]} - {inc["zona"]} (incidencia {iid})')


@app.route("/historial")
@solo_admin
def historial():
    return render_template("historial.html", registros=reversed(datos.HISTORIAL))


# --- Asignar rutas (dbo.Asignar_rutas: Visitas por Denuncia y Protocolo) ---
@app.route("/rutas")
@solo_admin
def rutas():
    emitidas = datos.listar_denuncias_emitidas_bd()
    rutas_bd = datos.listar_rutas_asignadas_bd()
    return render_template("rutas_hub.html", pendientes=len(emitidas), rutas=rutas_bd)


@app.route("/rutas/visitas")
@solo_admin
def rutas_visitas():
    return render_template(
        "rutas_visitas.html",
        denuncias=datos.listar_denuncias_emitidas_bd(),
        departamentos=datos.listar_departamentos_bd(),
        zonas=datos.listar_zonas_bd(),
    )


@app.route("/rutas/visitas/<did>/inspectores")
@solo_admin
def rutas_visita_inspectores(did):
    denuncia = datos.obtener_denuncia_bd(did) or abort(404)
    if denuncia["estado"] != "Emitida":
        flash(f"La denuncia {did} ya no está en estado 'Emitida' (estado actual: {denuncia['estado']}).", "error")
        return redirect(url_for("rutas_visitas"))
    return render_template(
        "rutas_elegir_inspector.html",
        denuncia=denuncia,
        inspectores=datos.inspectores(),
    )


@app.route("/rutas/visitas/<did>/asignar/<iid>", methods=["GET", "POST"])
@solo_admin
def rutas_visita_asignar(did, iid):
    denuncia = datos.obtener_denuncia_bd(did) or abort(404)
    if denuncia["estado"] != "Emitida":
        flash(f"La denuncia {did} ya fue asignada o cambió de estado ({denuncia['estado']}).", "error")
        return redirect(url_for("rutas_visitas"))
    insp = datos.obtener_inspector(iid) or abort(404)

    errores = []
    ahora = datetime.now().strftime("%Y-%m-%dT%H:%M")
    valores = {"instrucciones": "", "fecha_programada": ahora}
    if request.method == "POST":
        valores = {
            "instrucciones": request.form.get("instrucciones", "").strip(),
            "fecha_programada": request.form.get("fecha_programada", "").strip(),
        }
        creada, errores = datos.asignar_visita_denuncia_bd(
            did,
            iid,
            session["uid"],
            valores["instrucciones"],
            valores["fecha_programada"],
        )
        if creada:
            flash(
                f"Visita {creada['id']} asignada a {creada['inspector']}. "
                f"La denuncia {creada['id_denuncia']} y la actividad {creada['id_actividad']} pasaron a estado 'Asignada'.",
                "ok",
            )
            return redirect(url_for("rutas_visitas"))

    return render_template(
        "rutas_asignar_visita.html",
        denuncia=denuncia,
        insp=insp,
        ahora_min=ahora,
        valores=valores,
        errores=errores,
    )


@app.route("/rutas/protocolo")
@solo_admin
def rutas_protocolo():
    return render_template(
        "rutas_elegir_inspector.html",
        denuncia=None,
        inspectores=datos.inspectores(),
    )


@app.route("/rutas/protocolo/asignar/<iid>", methods=["GET", "POST"])
@solo_admin
def rutas_protocolo_asignar(iid):
    insp = datos.obtener_inspector(iid) or abort(404)
    errores = []
    ahora = datetime.now().strftime("%Y-%m-%dT%H:%M")
    valores = {"id_zona": "", "zona_nombre": "", "fecha_programada": ahora, "instrucciones": ""}
    if request.method == "POST":
        valores = {
            "id_zona": request.form.get("id_zona", "").strip(),
            "zona_nombre": request.form.get("zona_nombre", "").strip(),
            "fecha_programada": request.form.get("fecha_programada", "").strip(),
            "instrucciones": request.form.get("instrucciones", "").strip(),
        }
        creada, errores = datos.asignar_ruta_protocolo_bd(
            iid,
            session["uid"],
            valores["id_zona"],
            valores["fecha_programada"],
            valores["instrucciones"],
        )
        if creada:
            flash(
                f"Ruta de protocolo {creada['id']} asignada a {creada['inspector']} en zona {creada['zona']}.",
                "ok",
            )
            return redirect(url_for("rutas"))

    return render_template(
        "rutas_asignar_protocolo.html",
        insp=insp,
        zonas=datos.listar_zonas_bd(),
        ahora_min=ahora,
        valores=valores,
        errores=errores,
    )


@app.route("/rutas/<iid>")
@app.route("/rutas/<iid>/<modo>")
@solo_admin
def rutas_inspector(iid, modo="activas"):
    if modo not in ("activas", "registros"):
        abort(404)
    insp = datos.obtener_inspector(iid) or abort(404)
    terminadas = modo == "registros"
    lista = datos.listar_rutas(iid, "Terminada" if terminadas else "Pendiente")
    return render_template("rutas_inspector.html", insp=insp, lista=lista, terminadas=terminadas)


def _ruta_form(insp, ruta=None):
    """Crea (ruta=None) o edita una ruta. Comparten el mismo formulario."""
    if request.method == "POST":
        coords = _coordenadas(request.form)
        zona, fecha = request.form.get("zona", "").strip(), request.form.get("fecha")
        if not (coords and zona and fecha):
            flash("Complete zona, fecha y toque el mapa para marcar el punto.", "error")
        else:
            campos = {"tipo": request.form.get("tipo", "Visita"), "zona": zona, "fecha": fecha,
                      "lat": coords[0], "lng": coords[1], "notas": request.form.get("notas", "").strip()}
            if ruta:
                datos.actualizar_ruta(ruta["id"], campos)
                flash("Ruta actualizada.", "ok")
            else:
                datos.crear_ruta({"inspector_id": insp["id"], **campos})
                flash("Ruta asignada.", "ok")
            return redirect(url_for("rutas_inspector", iid=insp["id"]))
    return render_template("ruta_form.html", insp=insp, ruta=ruta, hoy=datos.hoy())


@app.route("/rutas/<iid>/nueva", methods=["GET", "POST"])
@solo_admin
def ruta_nueva(iid):
    return _ruta_form(datos.obtener_inspector(iid) or abort(404))


@app.route("/rutas/editar/<rid>", methods=["GET", "POST"])
@solo_admin
def ruta_editar(rid):
    ruta = datos.obtener_ruta(rid) or abort(404)
    return _ruta_form(datos.obtener_inspector(ruta["inspector_id"]), ruta)


# --- Peticiones ciudadanas (dbo.Denuncias + dbo.Actividad) -----------------
@app.route("/peticiones")
@solo_admin
def peticiones():
    return render_template("peticiones.html")


@app.route("/peticiones/nueva", methods=["GET", "POST"])
@solo_admin
def peticion_nueva():
    errores = []
    ahora = datetime.now().strftime("%Y-%m-%dT%H:%M")
    valores = {
        "fecha": ahora,
        "id_categoria": "",
        "categoria_nombre": "",
        "id_zona": "",
        "zona_nombre": "",
        "id_departamento": "",
        "nombre_denunciante": "",
        "contacto": "",
        "lat": "",
        "lng": "",
        "referencia": "",
        "descripcion": "",
    }
    if request.method == "POST":
        f = request.form
        valores = {
            "fecha": f.get("fecha", "").strip(),
            "id_categoria": f.get("id_categoria", "").strip(),
            "categoria_nombre": f.get("categoria_nombre", "").strip(),
            "id_zona": f.get("id_zona", "").strip(),
            "zona_nombre": f.get("zona_nombre", "").strip(),
            "id_departamento": f.get("id_departamento", "").strip(),
            "nombre_denunciante": f.get("nombre_denunciante", "").strip(),
            "contacto": f.get("contacto", "").strip(),
            "lat": f.get("lat", "").strip(),
            "lng": f.get("lng", "").strip(),
            "referencia": f.get("referencia", "").strip(),
            "descripcion": f.get("descripcion", "").strip(),
        }
        creada, errores = datos.crear_denuncia_bd(
            valores["fecha"],
            valores["id_categoria"],
            valores["id_zona"],
            valores["id_departamento"],
            valores["nombre_denunciante"],
            valores["contacto"],
            valores["lat"],
            valores["lng"],
            valores["referencia"],
            valores["descripcion"],
        )
        if creada:
            flash(
                f"Denuncia {creada['id']} registrada (Actividad {creada['id_actividad']} · Estado: {creada['estado']}). Ya aparece en el mapa.",
                "ok",
            )
            return redirect(url_for("peticiones"))

    return render_template(
        "peticion_form.html",
        ahora_min=ahora,
        categorias=datos.listar_categorias_bd(),
        zonas=datos.listar_zonas_bd(),
        departamentos=datos.listar_departamentos_bd(),
        valores=valores,
        errores=errores,
    )


@app.route("/peticiones/<pid>/asignar", methods=["GET", "POST"])
@solo_admin
def peticion_asignar(pid):
    p = datos.obtener_peticion(pid) or abort(404)
    if request.method == "POST":
        insp = datos.obtener_inspector(request.form.get("inspector", "").strip())
        if not insp or not request.form.get("fecha"):
            flash("Elija un inspector y una fecha.", "error")
        else:
            datos.asignar_peticion(pid, insp["id"], request.form["fecha"], request.form.get("notas", "").strip())
            flash(f"Ticket {pid} asignado a {insp['nombre']}.", "ok")
            return redirect(url_for("peticiones"))
    return render_template("asignar.html", titulo="Asignar ticket", inspectores=datos.inspectores(),
                           resumen=f'{p["detalles"]} - {p["zona"]} (ticket {pid})',
                           volver=url_for("peticiones"), boton="Asignar ticket", hoy=datos.hoy())


@app.route("/peticiones/<pid>/eliminar", methods=["GET", "POST"])
@solo_admin
def peticion_eliminar(pid):
    p = datos.obtener_peticion(pid) or abort(404)
    if request.method == "POST":
        motivo = request.form.get("motivo", "").strip()
        if len(motivo) < 5:
            flash("Escriba el motivo de la eliminación (mínimo 5 letras).", "error")
        else:
            datos.eliminar_peticion(pid, motivo, session["nombre"])
            flash("Ticket eliminado. Quedó guardado en el historial.", "ok")
            return redirect(url_for("peticiones"))
    return render_template("motivo.html", titulo="Eliminar ticket", volver=url_for("peticiones"),
                           resumen=f'{p["detalles"]} - {p["zona"]} (ticket {pid})')


# --- Reportes (apartado "Dashboards" del admin) -----------------------------
# Cada reporte es una pagina HTML independiente que vive en la carpeta /reportes.
# Hoy usan datos de ejemplo propios; con la base de datos se reemplaza su arreglo DATOS.
REPORTES = [
    {"n": 1, "archivo": "reporte1_bitacora_inspeccion.html", "titulo": "Bitácora de inspección de campo",
     "texto": "Detalle de cada incidencia registrada por los inspectores, con ubicación y evidencia.",
     "resp": "Inspectores de Campo", "frecuencia": "Por cada inspección"},
    {"n": 2, "archivo": "reporte2_orden_trabajo.html", "titulo": "Orden de trabajo y cuadrilla",
     "texto": "Actividades, recursos y personal asignados para atender una incidencia.",
     "resp": "Obras Públicas / Aseo Urbano", "frecuencia": "Por cada incidencia asignada"},
    {"n": 3, "archivo": "reporte3_contrainspeccion.html", "titulo": "Contra-inspección y auditoría",
     "texto": "Verificación del cumplimiento y la calidad de los trabajos realizados.",
     "resp": "Auditoría Interna", "frecuencia": "Semanal"},
    {"n": 4, "archivo": "reporte4_denuncias.html", "titulo": "Peticiones y denuncias ciudadanas",
     "texto": "Quejas y solicitudes de los ciudadanos, con su seguimiento.",
     "resp": "Atención al Ciudadano", "frecuencia": "Diaria"},
    {"n": 5, "archivo": "reporte5_resumen_ejecutivo.html", "titulo": "Resumen ejecutivo por departamento",
     "texto": "Distribución de las incidencias por departamento y estado.",
     "resp": "Alcaldía / Gerencia General", "frecuencia": "Semanal o mensual"},
    {"n": 6, "archivo": "reporte6_tiempos_respuesta.html", "titulo": "Tiempos de respuesta y rendimiento",
     "texto": "Indicadores de tiempo de atención y rendimiento operativo.",
     "resp": "Planificación Urbana", "frecuencia": ""},
    {"n": 7, "archivo": "reporte7_ahorros.html", "titulo": "Ahorros por reducción de reprocesos",
     "texto": "Reporte consolidado de los ahorros logrados.",
     "resp": "Administración y Finanzas", "frecuencia": ""},
    {"n": 8, "archivo": "reporte8_analisis_lluvias.html", "titulo": "Análisis de lluvias y huracanes",
     "texto": "Daños y respuesta durante la temporada de lluvias y emergencias.",
     "resp": "Gestión de Riesgos (UMGR)", "frecuencia": "Extraordinario"},
]


@app.route("/dashboards")
@solo_admin
def dashboards():
    return render_template("dashboard.html", reportes=REPORTES)


@app.route("/reportes/<int:numero>")
@solo_admin
def reporte(numero):
    r = next((x for x in REPORTES if x["n"] == numero), None) or abort(404)
    return send_from_directory(os.path.join(app.root_path, "reportes"), r["archivo"])


# --- Procesos administrativos (catálogos y parámetros exclusivos del admin) -
PROCESOS_ADMIN_GRUPOS = [
    {
        "titulo": "Personal y catálogo de incidencias",
        "subtitulo": "2 módulos",
        "clase_grid": "proc-grid-2",
        "acento": "naranja",
        "opciones": [
            {
                "slug": "usuarios",
                "icono": "usuarios",
                "etiqueta": "01 · Personal",
                "titulo": "Agregar nuevos usuarios",
                "descripcion": "Registre administradores, jefes de departamento e inspectores junto con sus credenciales de acceso.",
                "tabla": "Usuarios · Credenciales",
                "acciones": "Crear y gestionar usuarios",
            },
            {
                "slug": "categorias",
                "icono": "categorias",
                "etiqueta": "02 · Catálogo",
                "titulo": "Crear nueva categoría",
                "descripcion": "Defina nuevos tipos de incidencia, su prioridad base y el departamento municipal responsable.",
                "tabla": "Categorias",
                "acciones": "Crear categorías",
            },
        ],
    },
    {
        "titulo": "Emergencias y recursos de campo",
        "subtitulo": "4 módulos",
        "clase_grid": "proc-grid-2",
        "acento": "dorado",
        "opciones": [
            {
                "slug": "emergencias",
                "icono": "emergencias",
                "etiqueta": "03 · Eventos",
                "titulo": "Gestionar emergencias",
                "descripcion": "Cree o edite eventos de emergencia, sus fechas de inicio y cierre, y la zona vulnerable afectada.",
                "tabla": "Emergencias",
                "acciones": "Crear y editar",
            },
            {
                "slug": "maquinarias-desplegadas",
                "icono": "despliegue",
                "etiqueta": "04 · Despliegue",
                "titulo": "Maquinarias desplegadas",
                "descripcion": "Asigne unidades de maquinaria para cubrir emergencias de tipo MAQUINARIA (límite menor a 10 unidades).",
                "tabla": "Maquinarias_desplegadas",
                "acciones": "Crear y editar",
            },
            {
                "slug": "cuadrillas",
                "icono": "cuadrillas",
                "etiqueta": "05 · Equipos",
                "titulo": "Agregar cuadrillas",
                "descripcion": "Registre y actualice las cuadrillas operativas disponibles para atender órdenes de trabajo.",
                "tabla": "Cuadrillas",
                "acciones": "Crear y editar",
            },
            {
                "slug": "maquinaria",
                "icono": "maquinaria",
                "etiqueta": "06 · Flota",
                "titulo": "Agregar maquinaria",
                "descripcion": "Agregue o edite los modelos de maquinaria municipal disponibles para despliegues y emergencias.",
                "tabla": "Maquinarias",
                "acciones": "Crear y editar",
            },
        ],
    },
    {
        "titulo": "Finanzas e indicadores de referencia",
        "subtitulo": "2 módulos",
        "clase_grid": "proc-grid-2",
        "acento": "naranja",
        "opciones": [
            {
                "slug": "ahorros",
                "icono": "ahorros",
                "etiqueta": "07 · Finanzas",
                "titulo": "Adjuntar valor de gasto final",
                "descripcion": "Registre movimientos para sumar o restar valores reales en el cálculo de ahorros por reprocesos.",
                "tabla": "Ahorro_Reprocesos_Movimientos",
                "acciones": "Sumar / restar ahorros",
            },
            {
                "slug": "tiempos-respuesta",
                "icono": "tiempos",
                "etiqueta": "08 · Referencia",
                "titulo": "Ajustar tiempos de respuesta",
                "descripcion": "Configure los tiempos históricos de respuesta por departamento usados para comparar el rendimiento.",
                "tabla": "Respuesta_Viejo",
                "acciones": "Editar tiempos base",
            },
        ],
    },
]

PROCESOS_ADMIN_POR_SLUG = {
    item["slug"]: item
    for grupo in PROCESOS_ADMIN_GRUPOS
    for item in grupo["opciones"]
}


@app.route("/admin/procesos")
@solo_admin
def admin_procesos():
    return render_template("admin_procesos.html", grupos=PROCESOS_ADMIN_GRUPOS)


@app.route("/admin/procesos/usuarios", methods=["GET", "POST"])
@solo_admin
def admin_usuarios():
    errores = []
    valores = {
        "rol": "",
        "nombre": "",
        "apellido": "",
        "correo": "",
        "id_departamento": "",
        "usuario": "",
    }
    if request.method == "POST":
        valores = {
            "rol": request.form.get("rol", "").strip(),
            "nombre": request.form.get("nombre", "").strip(),
            "apellido": request.form.get("apellido", "").strip(),
            "correo": request.form.get("correo", "").strip(),
            "id_departamento": request.form.get("id_departamento", "").strip(),
            "usuario": request.form.get("usuario", "").strip(),
        }
        clave = request.form.get("clave", "")
        creado, errores = datos.crear_usuario_con_credenciales(
            valores["rol"],
            valores["nombre"],
            valores["apellido"],
            valores["correo"],
            valores["id_departamento"],
            valores["usuario"],
            clave,
        )
        if creado:
            flash(
                f"Usuario {creado['nombre']} creado correctamente ({creado['id']} · {creado['credencial_id']}).",
                "ok",
            )
            return redirect(url_for("admin_usuarios"))

    return render_template(
        "admin_usuarios.html",
        roles=datos.ROLES_USUARIO_OPCIONES,
        departamentos=datos.listar_departamentos_bd(),
        usuarios=datos.listar_usuarios_bd(),
        valores=valores,
        errores=errores,
    )


@app.route("/admin/procesos/categorias", methods=["GET", "POST"])
@solo_admin
def admin_categorias():
    errores = []
    valores = {"nombre": "", "prioridad": "", "id_departamento": ""}
    if request.method == "POST":
        valores = {
            "nombre": request.form.get("nombre", "").strip(),
            "prioridad": request.form.get("prioridad", "").strip(),
            "id_departamento": request.form.get("id_departamento", "").strip(),
        }
        creada, errores = datos.crear_categoria_bd(
            valores["nombre"],
            valores["prioridad"],
            valores["id_departamento"],
        )
        if creada:
            flash(
                f"Categoría '{creada['nombre']}' creada correctamente ({creada['id']}).",
                "ok",
            )
            return redirect(url_for("admin_categorias"))

    return render_template(
        "admin_categorias.html",
        prioridades=datos.PRIORIDADES,
        departamentos=datos.listar_departamentos_bd(),
        categorias=datos.listar_categorias_bd(),
        valores=valores,
        errores=errores,
    )


@app.route("/admin/procesos/maquinaria", methods=["GET", "POST"])
@solo_admin
def admin_maquinaria():
    errores = []
    valores = {"modelo": ""}
    if request.method == "POST":
        valores = {"modelo": request.form.get("modelo", "").strip()}
        creada, errores = datos.crear_maquinaria_bd(valores["modelo"])
        if creada:
            flash(f"Maquinaria '{creada['modelo']}' registrada correctamente ({creada['id']}).", "ok")
            return redirect(url_for("admin_maquinaria"))
    return render_template(
        "admin_maquinaria.html",
        maquinarias=datos.listar_maquinarias_bd(),
        valores=valores,
        errores=errores,
        editando=None,
    )


@app.route("/admin/procesos/maquinaria/<mid>/editar", methods=["GET", "POST"])
@solo_admin
def admin_maquinaria_editar(mid):
    editando = datos.obtener_maquinaria_bd(mid) or abort(404)
    errores = []
    valores = {"modelo": editando["modelo"]}
    if request.method == "POST":
        valores = {"modelo": request.form.get("modelo", "").strip()}
        actualizada, errores = datos.actualizar_maquinaria_bd(mid, valores["modelo"])
        if actualizada:
            flash(f"Maquinaria {actualizada['id']} actualizada a '{actualizada['modelo']}'.", "ok")
            return redirect(url_for("admin_maquinaria"))
    return render_template(
        "admin_maquinaria.html",
        maquinarias=datos.listar_maquinarias_bd(),
        valores=valores,
        errores=errores,
        editando=editando,
    )


@app.route("/admin/procesos/cuadrillas", methods=["GET", "POST"])
@solo_admin
def admin_cuadrillas():
    errores = []
    valores = {"nombre": ""}
    if request.method == "POST":
        valores = {"nombre": request.form.get("nombre", "").strip()}
        creada, errores = datos.crear_cuadrilla_bd(valores["nombre"])
        if creada:
            flash(f"Cuadrilla '{creada['nombre']}' registrada correctamente ({creada['id']}).", "ok")
            return redirect(url_for("admin_cuadrillas"))
    return render_template(
        "admin_cuadrillas.html",
        cuadrillas=datos.listar_cuadrillas_bd(),
        valores=valores,
        errores=errores,
        editando=None,
    )


@app.route("/admin/procesos/cuadrillas/<cid>/editar", methods=["GET", "POST"])
@solo_admin
def admin_cuadrillas_editar(cid):
    editando = datos.obtener_cuadrilla_bd(cid) or abort(404)
    errores = []
    valores = {"nombre": editando["nombre"]}
    if request.method == "POST":
        valores = {"nombre": request.form.get("nombre", "").strip()}
        actualizada, errores = datos.actualizar_cuadrilla_bd(cid, valores["nombre"])
        if actualizada:
            flash(f"Cuadrilla {actualizada['id']} actualizada a '{actualizada['nombre']}'.", "ok")
            return redirect(url_for("admin_cuadrillas"))
    return render_template(
        "admin_cuadrillas.html",
        cuadrillas=datos.listar_cuadrillas_bd(),
        valores=valores,
        errores=errores,
        editando=editando,
    )


@app.route("/admin/procesos/emergencias", methods=["GET", "POST"])
@solo_admin
def admin_emergencias():
    errores = []
    valores = {
        "tipo": "",
        "nombre_evento": "",
        "fecha_inicio": datetime.now().strftime("%Y-%m-%dT%H:%M"),
        "fecha_fin": "",
        "zona_vulnerable_afectada": "",
    }
    if request.method == "POST":
        valores = {
            "tipo": request.form.get("tipo", "").strip(),
            "nombre_evento": request.form.get("nombre_evento", "").strip(),
            "fecha_inicio": request.form.get("fecha_inicio", "").strip(),
            "fecha_fin": request.form.get("fecha_fin", "").strip(),
            "zona_vulnerable_afectada": request.form.get("zona_vulnerable_afectada", "").strip(),
        }
        creada, errores = datos.crear_emergencia_bd(
            valores["tipo"],
            valores["nombre_evento"],
            valores["fecha_inicio"],
            valores["fecha_fin"],
            valores["zona_vulnerable_afectada"],
        )
        if creada:
            flash(f"Emergencia '{creada['nombre_evento']}' registrada correctamente ({creada['id']}).", "ok")
            return redirect(url_for("admin_emergencias"))

    return render_template(
        "admin_emergencias.html",
        tipos=datos.TIPOS_EMERGENCIA,
        zonas=datos.listar_zonas_bd(),
        emergencias=datos.listar_emergencias_bd(),
        valores=valores,
        errores=errores,
        editando=None,
    )


@app.route("/admin/procesos/emergencias/<eid>/editar", methods=["GET", "POST"])
@solo_admin
def admin_emergencias_editar(eid):
    editando = datos.obtener_emergencia_bd(eid) or abort(404)
    errores = []
    valores = {
        "tipo": editando["tipo"],
        "nombre_evento": editando["nombre_evento"],
        "fecha_inicio": editando["fecha_inicio_input"],
        "fecha_fin": editando["fecha_fin_input"],
        "zona_vulnerable_afectada": editando["zona"],
    }
    if request.method == "POST":
        valores = {
            "tipo": request.form.get("tipo", "").strip(),
            "nombre_evento": request.form.get("nombre_evento", "").strip(),
            "fecha_inicio": request.form.get("fecha_inicio", "").strip(),
            "fecha_fin": request.form.get("fecha_fin", "").strip(),
            "zona_vulnerable_afectada": request.form.get("zona_vulnerable_afectada", "").strip(),
        }
        actualizada, errores = datos.actualizar_emergencia_bd(
            eid,
            valores["tipo"],
            valores["nombre_evento"],
            valores["fecha_inicio"],
            valores["fecha_fin"],
            valores["zona_vulnerable_afectada"],
        )
        if actualizada:
            flash(f"Emergencia {actualizada['id']} actualizada correctamente.", "ok")
            return redirect(url_for("admin_emergencias"))

    return render_template(
        "admin_emergencias.html",
        tipos=datos.TIPOS_EMERGENCIA,
        zonas=datos.listar_zonas_bd(),
        emergencias=datos.listar_emergencias_bd(),
        valores=valores,
        errores=errores,
        editando=editando,
    )


@app.route("/admin/procesos/maquinarias-desplegadas", methods=["GET", "POST"])
@solo_admin
def admin_maquinarias_desplegadas():
    errores = []
    valores = {
        "id_emergencia": "",
        "emergencia_nombre": "",
        "id_maquinaria": "",
        "maquinaria_nombre": "",
        "unidades_desplegadas": "",
    }
    if request.method == "POST":
        valores = {
            "id_emergencia": request.form.get("id_emergencia", "").strip(),
            "emergencia_nombre": request.form.get("emergencia_nombre", "").strip(),
            "id_maquinaria": request.form.get("id_maquinaria", "").strip(),
            "maquinaria_nombre": request.form.get("maquinaria_nombre", "").strip(),
            "unidades_desplegadas": request.form.get("unidades_desplegadas", "").strip(),
        }
        creado, errores = datos.crear_maquinaria_desplegada_bd(
            valores["id_emergencia"],
            valores["id_maquinaria"],
            valores["unidades_desplegadas"],
        )
        if creado:
            flash(
                f"Despliegue registrado ({creado['id']}): {creado['unidades']} unidad(es) de {creado['maquinaria']} en {creado['emergencia']}.",
                "ok",
            )
            return redirect(url_for("admin_maquinarias_desplegadas"))

    return render_template(
        "admin_maquinarias_desplegadas.html",
        emergencias=datos.listar_emergencias_maquinaria_bd(),
        maquinarias=datos.listar_maquinarias_bd(),
        despliegues=datos.listar_maquinarias_desplegadas_bd(),
        valores=valores,
        errores=errores,
        editando=None,
    )


@app.route("/admin/procesos/maquinarias-desplegadas/<mdid>/editar", methods=["GET", "POST"])
@solo_admin
def admin_maquinarias_desplegadas_editar(mdid):
    editando = datos.obtener_maquinaria_desplegada_bd(mdid) or abort(404)
    errores = []
    valores = {
        "id_emergencia": editando["id_emergencia"],
        "emergencia_nombre": editando["emergencia"],
        "id_maquinaria": editando["id_maquinaria"],
        "maquinaria_nombre": editando["maquinaria"],
        "unidades_desplegadas": str(editando["unidades"]),
    }
    if request.method == "POST":
        valores = {
            "id_emergencia": request.form.get("id_emergencia", "").strip(),
            "emergencia_nombre": request.form.get("emergencia_nombre", "").strip(),
            "id_maquinaria": request.form.get("id_maquinaria", "").strip(),
            "maquinaria_nombre": request.form.get("maquinaria_nombre", "").strip(),
            "unidades_desplegadas": request.form.get("unidades_desplegadas", "").strip(),
        }
        actualizado, errores = datos.actualizar_maquinaria_desplegada_bd(
            mdid,
            valores["id_emergencia"],
            valores["id_maquinaria"],
            valores["unidades_desplegadas"],
        )
        if actualizado:
            flash(f"Despliegue {actualizado['id']} actualizado correctamente.", "ok")
            return redirect(url_for("admin_maquinarias_desplegadas"))

    return render_template(
        "admin_maquinarias_desplegadas.html",
        emergencias=datos.listar_emergencias_maquinaria_bd(),
        maquinarias=datos.listar_maquinarias_bd(),
        despliegues=datos.listar_maquinarias_desplegadas_bd(),
        valores=valores,
        errores=errores,
        editando=editando,
    )


@app.route("/admin/procesos/<slug>")
@solo_admin
def admin_proceso_detalle(slug):
    proceso = PROCESOS_ADMIN_POR_SLUG.get(slug) or abort(404)
    return render_template("admin_proceso_detalle.html", proceso=proceso)

# ===========================================================================
# INSPECTOR
# ===========================================================================
@app.route("/inspector/nueva", methods=["GET", "POST"])
@solo_inspector
def inspector_nueva():
    if request.method == "POST":
        f = request.form
        coords, tipo = _coordenadas(f), f.get("tipo", "")
        zona, detalles = f.get("zona", "").strip(), f.get("detalles", "").strip()
        foto, error = _guardar_foto(request.files.get("foto"))
        if error:
            flash(error, "error")
        elif not (coords and datos.tipo_a_depto(tipo) and zona and detalles and f.get("fecha")
                  and f.get("prioridad") in datos.PRIORIDADES):
            flash("Complete tipo, prioridad, zona, fecha y detalles, y toque el mapa para marcar el punto.", "error")
        else:
            inc = datos.crear_incidencia({"tipo": tipo, "depto": datos.tipo_a_depto(tipo), "prioridad": f["prioridad"],
                                          "zona": zona, "fecha": f["fecha"], "detalles": detalles, "foto": foto,
                                          "lat": coords[0], "lng": coords[1]}, session["nombre"])
            flash(f"Incidencia {inc['id']} reportada. Ya aparece en el mapa.", "ok")
            return redirect(url_for("mapa"))
    return render_template("inspector_nueva.html", departamentos=datos.DEPARTAMENTOS, prioridades=datos.PRIORIDADES,
                           hoy=datos.hoy(), pre=request.args)


@app.route("/inspector/rutas")
@app.route("/inspector/rutas/<modo>")
@solo_inspector
def inspector_rutas(modo="pendientes"):
    if modo not in ("pendientes", "terminadas"):
        abort(404)
    lista = datos.listar_rutas(session["uid"], "Terminada" if modo == "terminadas" else "Pendiente")
    return render_template("inspector_rutas.html", lista=sorted(lista, key=lambda r: r["fecha"]), modo=modo)


@app.route("/inspector/ruta/<rid>/visita", methods=["GET", "POST"])
@solo_inspector
def inspector_visita(rid):
    ruta = datos.obtener_ruta(rid)
    if not ruta or ruta["estado"] != "Pendiente":
        abort(404)
    if ruta["inspector_id"] != session["uid"]:
        abort(403)
    es_auditoria = ruta["tipo"] == "Auditoría" and ruta["incidencia"]
    if request.method == "POST":
        resultado = request.form.get("resultado", "").strip()
        completo = request.form.get("completo")
        foto, error = _guardar_foto(request.files.get("foto"))
        if error:
            flash(error, "error")
        elif len(resultado) < 5 or (es_auditoria and completo not in ("si", "no")):
            flash("Describa el resultado de la visita" + (" e indique si el trabajo quedó completo." if es_auditoria else "."), "error")
        else:
            datos.completar_ruta(rid, resultado, session["nombre"], foto, completo == "si")
            flash("Visita registrada. Gracias.", "ok")
            return redirect(url_for("inspector_rutas"))
    return render_template("inspector_visita.html", r=ruta, es_auditoria=es_auditoria)


# ===========================================================================
# EMPLEADO (jefe de departamento)
# ===========================================================================
def _inc_de_mi_depto(iid):
    inc = datos.obtener_incidencia(iid)
    if not inc:
        abort(404)
    if inc["depto"] != session["depto"]:
        abort(403)
    return inc


@app.route("/empleado/incidencia/<iid>")
@solo_empleado
def empleado_incidencia(iid):
    inc = _inc_de_mi_depto(iid)
    return render_template("empleado_incidencia.html", i=inc, color=datos.color_depto(inc["depto"]),
                           informes=datos.informes_de(iid),
                           actividades=[a for a in datos.ACTIVIDADES if a["incidencia"] == iid])


@app.route("/empleado/incidencia/<iid>/<accion>", methods=["GET", "POST"])
@solo_empleado
def empleado_formulario(iid, accion):
    """accion = 'asignar' (enviar personal) o 'contrarreporte' (responder al admin)."""
    if accion not in ("asignar", "contrarreporte"):
        abort(404)
    inc = _inc_de_mi_depto(iid)
    if request.method == "POST":
        f = request.form
        if accion == "asignar":
            personal, instr = f.get("personal", "").strip(), f.get("instrucciones", "").strip()
            if inc["estado"] == "Terminado":
                flash("Esta incidencia ya fue terminada y auditada.", "error")
            elif not (personal and f.get("fecha") and instr):
                flash("Indique el personal, la fecha y las instrucciones.", "error")
            else:
                datos.crear_actividad(iid, personal, f["fecha"], instr, session["nombre"])
                flash("Actividad asignada. La incidencia pasó a 'Trabajando'.", "ok")
                return redirect(url_for("empleado_incidencia", iid=iid))
        else:
            acciones, obs = f.get("acciones", "").strip(), f.get("observaciones", "").strip()
            foto, error = _guardar_foto(request.files.get("foto"))
            if error:
                flash(error, "error")
            elif len(acciones) < 5:
                flash("Describa las acciones realizadas (mínimo 5 letras).", "error")
            else:
                datos.registrar_contrarreporte(iid, session["nombre"], acciones + (f"\nObservaciones: {obs}" if obs else ""), foto)
                flash("Contrarreporte enviado al administrador.", "ok")
                return redirect(url_for("empleado_incidencia", iid=iid))
    return render_template("empleado_formulario.html", i=inc, accion=accion, hoy=datos.hoy())


@app.route("/empleado/registros")
@solo_empleado
def empleado_registros():
    return render_template("empleado_registros.html", actividades=datos.actividades_de_depto(session["depto"]),
                           contras=datos.contrarreportes_de_depto(session["depto"]), obtener=datos.obtener_incidencia)


if __name__ == "__main__":
    app.run(debug=True)
