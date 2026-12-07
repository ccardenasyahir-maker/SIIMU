"""
SIIMU - Sistema de Inspeccion de Incidencias y Mantenimiento Urbano
Para correr:  python app.py   y abrir  http://127.0.0.1:5000
"""

from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, abort, flash, send_from_directory

import os
import re
from uuid import uuid4

import datos
import db

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "cambiar-esto-en-produccion")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # fotos de hasta 16 MB
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=8)
EXTENSIONES_FOTO = {".jpg", ".jpeg", ".png"}
MAX_BYTES_FOTO = 10 * 1024 * 1024  # máximo 10 MB por archivo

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
    notifs = []
    rol = session.get("rol")
    if request.endpoint not in (None, "static", "inicio", "login", "salir"):
        try:
            if rol == "inspector" and session.get("uid"):
                notifs = datos.listar_notificaciones_inspector_bd(session["uid"])
            elif rol == "empleado" and session.get("depto_id"):
                notifs = datos.listar_notificaciones_empleado_bd(session["depto_id"])
        except db.ErrorConexionBD:
            notifs = []
    return {
        "sesion": session,
        "ROLES": ROLES,
        "nav_resumen": _resumen_rol_sesion(),
        "notificaciones_usuario": notifs,
    }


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


def _guardar_fotos_multiples(archivos):
    """Guarda múltiples fotos en static/uploads validando formato (.jpg/.png) y peso (>0 KB y <=10 MB)."""
    validos = [a for a in (archivos or []) if a and a.filename]
    for a in validos:
        ext = os.path.splitext(a.filename)[1].lower()
        if ext not in EXTENSIONES_FOTO:
            return [], f"El archivo '{a.filename}' no es válido. Solo se permiten imágenes .jpg o .png."
        a.stream.seek(0, os.SEEK_END)
        tam = a.stream.tell()
        a.stream.seek(0)
        if tam <= 0:
            return [], f"El archivo '{a.filename}' está vacío (0 KB). Seleccione una imagen válida."
        if tam > MAX_BYTES_FOTO:
            return [], f"El archivo '{a.filename}' supera el máximo permitido de 10 MB."

    rutas = []
    carpeta = os.path.join(app.static_folder, "uploads")
    os.makedirs(carpeta, exist_ok=True)
    for a in validos:
        ext = os.path.splitext(a.filename)[1].lower()
        nombre = uuid4().hex + ext
        a.save(os.path.join(carpeta, nombre))
        rutas.append(f"uploads/{nombre}")
    return rutas, None


def _limpiar_archivos_guardados(rutas):
    for ruta in rutas or []:
        destino = os.path.join(app.static_folder, ruta)
        try:
            if os.path.isfile(destino):
                os.remove(destino)
        except OSError:
            pass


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
    cats_todas = datos.listar_categorias_bd()
    if session["rol"] == "empleado" and session.get("depto"):
        depto_norm = datos._normalizar_texto(session["depto"])
        cats_mapa = [c for c in cats_todas if datos._normalizar_texto(c["depto"]) == depto_norm]
    else:
        cats_mapa = cats_todas
    cats_mapa = sorted(cats_mapa, key=lambda c: c["nombre"].lower())
    return render_template("mapa.html", volver=volver, departamentos=deptos_mapa,
                           categorias=cats_mapa, zonas=datos.listar_zonas_bd(),
                           contacto=datos.CONTACTO_ALCALDIA,
                           inspectores=lista_inspectores, estados=datos.ESTADOS_ACTIVIDAD)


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
@rol_requerido("admin", "inspector", "empleado", "ciudadano")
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
        prioridades=datos.PRIORIDADES,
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
    ahora_vista = datetime.now().strftime("%d/%m/%Y %H:%M")
    categorias = datos.listar_categorias_bd()
    valores = {
        "id_categoria": "",
        "categoria_nombre": "",
        "id_zona": "",
        "zona_nombre": "",
        "id_departamento": "",
        "depto_nombre": "",
        "nombre_denunciante": "",
        "contacto": "",
        "lat": "",
        "lng": "",
        "referencia": "",
        "descripcion": "",
    }
    if request.method == "POST":
        f = request.form
        cat_id = f.get("id_categoria", "").strip()
        cat_sel = next((c for c in categorias if c["id"] == cat_id), None)
        valores = {
            "id_categoria": cat_id,
            "categoria_nombre": f.get("categoria_nombre", "").strip(),
            "id_zona": f.get("id_zona", "").strip(),
            "zona_nombre": f.get("zona_nombre", "").strip(),
            "id_departamento": cat_sel["depto_id"] if cat_sel else "",
            "depto_nombre": cat_sel["depto"] if cat_sel else "",
            "nombre_denunciante": f.get("nombre_denunciante", "").strip(),
            "contacto": f.get("contacto", "").strip(),
            "lat": f.get("lat", "").strip(),
            "lng": f.get("lng", "").strip(),
            "referencia": f.get("referencia", "").strip(),
            "descripcion": f.get("descripcion", "").strip(),
        }
        creada, errores = datos.crear_denuncia_bd(
            None,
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
        ahora_vista=ahora_vista,
        categorias=categorias,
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


def _alcance_css_reporte(css_texto):
    """
    Aísla el CSS de los archivos HTML en /reportes dentro de `.rep-scope`
    para preservar su diseño sin alterar el navbar global de SIIMU.
    """
    css_limpio = re.sub(r"/\*.*?\*/", "", css_texto or "", flags=re.S)

    def _transformar_selector(sel):
        s = sel.strip()
        if not s:
            return s
        if s in (":root", "html", "body", "html,body"):
            return ".rep-scope"
        if s == "*":
            return ".rep-scope *"
        if s.startswith("body"):
            return ".rep-scope" + s[4:]
        if s.startswith("html"):
            return ".rep-scope" + s[4:]
        if s == "header" or s.startswith("header ") or s.startswith("header."):
            return ".rep-scope .rep-print-only" + s[6:]
        if s == "main" or s.startswith("main ") or s.startswith("main."):
            return ".rep-scope .rep-main" + s[4:]
        if s == "footer" or s.startswith("footer ") or s.startswith("footer."):
            return ".rep-scope .rep-footer" + s[6:]
        return f".rep-scope {s}"

    def _procesar(bloque):
        out = []
        i, n = 0, len(bloque)
        while i < n:
            while i < n and bloque[i].isspace():
                i += 1
            if i >= n:
                break
            ini = i
            while i < n and bloque[i] not in "{;":
                i += 1
            if i >= n:
                break
            if bloque[i] == ";":
                out.append(bloque[ini : i + 1])
                i += 1
                continue
            cabecera = bloque[ini:i].strip()
            prof = 0
            cuerpo_ini = i + 1
            while i < n:
                if bloque[i] == "{":
                    prof += 1
                elif bloque[i] == "}":
                    prof -= 1
                    if prof == 0:
                        break
                i += 1
            cuerpo = bloque[cuerpo_ini:i]
            i += 1
            cab_low = cabecera.lower()
            if cab_low.startswith("@page"):
                out.append(f"{cabecera}{{{cuerpo}}}")
            elif cab_low.startswith("@media"):
                out.append(f"{cabecera}{{{_procesar(cuerpo)}}}")
            elif cab_low.startswith("@"):
                out.append(f"{cabecera}{{{cuerpo}}}")
            else:
                sels = [_transformar_selector(p) for p in cabecera.split(",")]
                out.append(f"{', '.join(sels)}{{{cuerpo}}}")
        return "\n".join(out)

    return _procesar(css_limpio)


def _preparar_reporte_html(ruta_archivo, descripcion=""):
    """Extrae título, CSS aislado, contenido principal, pie y scripts de un reporte HTML."""
    with open(ruta_archivo, encoding="utf-8") as fh:
        html = fh.read()
    m_tit = re.search(r"<title>(.*?)</title>", html, re.S | re.I)
    estilos = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", html, re.S | re.I))
    m_main = re.search(r"<main[^>]*>(.*?)</main>", html, re.S | re.I)
    m_foot = re.search(r"<footer[^>]*>(.*?)</footer>", html, re.S | re.I)
    scripts = "\n".join(re.findall(r"<script[^>]*>.*?</script>", html, re.S | re.I))

    main_html = m_main.group(1) if m_main else ""
    main_html = re.sub(r'<button[^>]*class="reg"[^>]*>.*?</button>', "", main_html, flags=re.S | re.I)
    if descripcion:
        desc_esc = (
            descripcion.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
        main_html = re.sub(
            r"(</h1>)",
            rf'\1<p class="rep-desc">{desc_esc}</p>',
            main_html,
            count=1,
            flags=re.I,
        )
    return {
        "titulo": m_tit.group(1).strip() if m_tit else "Reporte",
        "css": _alcance_css_reporte(estilos),
        "main": main_html,
        "footer": m_foot.group(1) if m_foot else "",
        "scripts": scripts,
    }


@app.route("/reportes/<int:numero>")
@solo_admin
def reporte(numero):
    r = next((x for x in REPORTES if x["n"] == numero), None) or abort(404)
    if numero == 1:
        return render_template(
            "reporte1_bitacora_inspeccion.html",
            incidencias_datos=datos.listar_reporte1_incidencias_bd(),
            departamentos_filtro=datos.listar_departamentos_bd(),
            estados_filtro=datos.ESTADOS_ACTIVIDAD,
            rep_descripcion=r["texto"],
        )
    if numero == 2:
        return render_template(
            "reporte2_orden_trabajo.html",
            ordenes_datos=datos.listar_reporte2_ordenes_bd(),
            departamentos_filtro=datos.listar_departamentos_bd(),
            estados_filtro=datos.ESTADOS_ACTIVIDAD,
            rep_descripcion=r["texto"],
        )
    if numero == 3:
        return render_template(
            "reporte3_contrainspeccion.html",
            auditorias_datos=datos.listar_reporte3_auditorias_bd(),
            departamentos_filtro=datos.listar_departamentos_bd(),
            estados_filtro=datos.ESTADOS_AUDITORIA,
            rep_descripcion=r["texto"],
        )
    if numero == 4:
        return render_template(
            "reporte4_denuncias.html",
            denuncias_datos=datos.listar_reporte4_denuncias_bd(),
            categorias_filtro=datos.listar_categorias_bd(),
            departamentos_filtro=datos.listar_departamentos_bd(),
            estados_filtro=datos.ESTADOS_ACTIVIDAD,
            rep_descripcion=r["texto"],
        )
    if numero == 5:
        actividades_datos, deptos_operativos = datos.listar_reporte5_actividades_bd()
        return render_template(
            "reporte5_resumen_ejecutivo.html",
            actividades_datos=actividades_datos,
            deptos_operativos=deptos_operativos,
            estados_cols=datos.ESTADOS_ACTIVIDAD,
            rep_descripcion=r["texto"],
        )
    if numero == 6:
        lineas_base, actividades_terminadas = datos.listar_reporte6_tiempos_bd()
        return render_template(
            "reporte6_tiempos_respuesta.html",
            lineas_base=lineas_base,
            actividades_terminadas=actividades_terminadas,
            rep_descripcion=r["texto"],
        )
    if numero == 7:
        configs_datos, movimientos_datos = datos.listar_ahorros_reprocesos_bd()
        return render_template(
            "reporte7_ahorros.html",
            configs_datos=configs_datos,
            movimientos_datos=movimientos_datos,
            rep_descripcion=r["texto"],
        )
    if numero == 8:
        reportes_datos, maquinarias_por_em, rio_por_em = datos.listar_reporte8_emergencias_bd()
        return render_template(
            "reporte8_analisis_lluvias.html",
            reportes_datos=reportes_datos,
            maquinarias_por_em=maquinarias_por_em,
            rio_por_em=rio_por_em,
            rep_descripcion=r["texto"],
        )
    ruta_rep = os.path.join(app.root_path, "reportes", r["archivo"])
    partes = _preparar_reporte_html(ruta_rep, descripcion=r["texto"])
    return render_template(
        "reporte_shell.html",
        rep_titulo=partes["titulo"],
        rep_css=partes["css"],
        rep_main=partes["main"],
        rep_footer=partes["footer"],
        rep_scripts=partes["scripts"],
    )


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
        "subtitulo": "5 módulos",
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
            {
                "slug": "inventario",
                "icono": "inventario",
                "etiqueta": "07 · Materiales",
                "titulo": "Agregar artículos al inventario",
                "descripcion": "Agregue o actualice materiales, su cantidad de presentación y unidad de medida para las órdenes de trabajo.",
                "tabla": "Inventario",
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
                "etiqueta": "08 · Finanzas",
                "titulo": "Adjuntar valor de gasto final",
                "descripcion": "Registre movimientos para sumar o restar valores reales en el cálculo de ahorros por reprocesos.",
                "tabla": "Ahorro_Reprocesos_Movimientos",
                "acciones": "Sumar / restar ahorros",
            },
            {
                "slug": "tiempos-respuesta",
                "icono": "tiempos",
                "etiqueta": "09 · Referencia",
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
    ahora = datetime.now()
    ahora_min = ahora.strftime("%Y-%m-%dT%H:%M")
    ahora_vista = ahora.strftime("%d/%m/%Y %H:%M")
    valores = {
        "tipo": "",
        "nombre_evento": "",
        "fecha_fin": "",
        "zona_vulnerable_afectada": "",
    }
    if request.method == "POST":
        valores = {
            "tipo": request.form.get("tipo", "").strip(),
            "nombre_evento": request.form.get("nombre_evento", "").strip(),
            "fecha_fin": request.form.get("fecha_fin", "").strip(),
            "zona_vulnerable_afectada": request.form.get("zona_vulnerable_afectada", "").strip(),
        }
        creada, errores = datos.crear_emergencia_bd(
            valores["tipo"],
            valores["nombre_evento"],
            None,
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
        fecha_inicio_vista=ahora_vista,
        fecha_fin_min=ahora_min,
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
        "fecha_fin": editando["fecha_fin_input"],
        "zona_vulnerable_afectada": editando["zona"],
    }
    if request.method == "POST":
        valores = {
            "tipo": request.form.get("tipo", "").strip(),
            "nombre_evento": request.form.get("nombre_evento", "").strip(),
            "fecha_fin": request.form.get("fecha_fin", "").strip(),
            "zona_vulnerable_afectada": request.form.get("zona_vulnerable_afectada", "").strip(),
        }
        actualizada, errores = datos.actualizar_emergencia_bd(
            eid,
            valores["tipo"],
            valores["nombre_evento"],
            None,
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
        fecha_inicio_vista=editando["fecha_inicio_txt"],
        fecha_fin_min=editando["fecha_inicio_input"],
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


@app.route("/admin/procesos/inventario", methods=["GET", "POST"])
@solo_admin
def admin_inventario():
    errores = []
    valores = {"nombre": "", "presentacion_cantidad": "", "unidad_medida": ""}
    if request.method == "POST":
        valores = {
            "nombre": request.form.get("nombre", "").strip(),
            "presentacion_cantidad": request.form.get("presentacion_cantidad", "").strip(),
            "unidad_medida": request.form.get("unidad_medida", "").strip().upper(),
        }
        creado, errores = datos.crear_articulo_inventario_bd(
            valores["nombre"],
            valores["presentacion_cantidad"],
            valores["unidad_medida"],
        )
        if creado:
            flash(
                f"Artículo '{creado['nombre']}' agregado al inventario ({creado['id']} · {creado['presentacion']:.2f} {creado['unidad']}).",
                "ok",
            )
            return redirect(url_for("admin_inventario"))

    inventario = datos.listar_inventario_bd()
    unidades_existentes = sorted({item["unidad"] for item in inventario if item["unidad"]})
    unidades_catalogo = list(datos.UNIDADES_MEDIDA_CATALOGO)
    return render_template(
        "admin_inventario.html",
        inventario=inventario,
        unidades_existentes=unidades_existentes,
        unidades_catalogo=unidades_catalogo,
        valores=valores,
        errores=errores,
        editando=None,
    )


@app.route("/admin/procesos/inventario/<inv_id>/editar", methods=["GET", "POST"])
@solo_admin
def admin_inventario_editar(inv_id):
    editando = datos.obtener_articulo_inventario_bd(inv_id) or abort(404)
    errores = []
    valores = {
        "nombre": editando["nombre"],
        "presentacion_cantidad": f"{editando['presentacion']:.2f}",
        "unidad_medida": editando["unidad"],
    }
    if request.method == "POST":
        valores = {
            "nombre": request.form.get("nombre", "").strip(),
            "presentacion_cantidad": request.form.get("presentacion_cantidad", "").strip(),
            "unidad_medida": request.form.get("unidad_medida", "").strip().upper(),
        }
        actualizado, errores = datos.actualizar_articulo_inventario_bd(
            inv_id,
            valores["nombre"],
            valores["presentacion_cantidad"],
            valores["unidad_medida"],
        )
        if actualizado:
            flash(f"Artículo {actualizado['id']} actualizado correctamente.", "ok")
            return redirect(url_for("admin_inventario"))

    inventario = datos.listar_inventario_bd()
    unidades_existentes = sorted({item["unidad"] for item in inventario if item["unidad"]})
    unidades_catalogo = list(datos.UNIDADES_MEDIDA_CATALOGO)
    return render_template(
        "admin_inventario.html",
        inventario=inventario,
        unidades_existentes=unidades_existentes,
        unidades_catalogo=unidades_catalogo,
        valores=valores,
        errores=errores,
        editando=editando,
    )


@app.route("/admin/procesos/ahorros", methods=["GET", "POST"])
@solo_admin
def admin_ahorros():
    configs, movimientos = datos.listar_ahorros_reprocesos_bd()
    errores = []
    valores = {
        "id_config": configs[0]["id"] if configs else "",
        "concepto": "",
        "gasto_cuadrillas_ahora": "0.00",
        "perdida_reproceso_ahora": "0.00",
    }
    if request.method == "POST":
        valores = {
            "id_config": request.form.get("id_config", "").strip(),
            "concepto": request.form.get("concepto", "").strip(),
            "gasto_cuadrillas_ahora": request.form.get("gasto_cuadrillas_ahora", "").strip(),
            "perdida_reproceso_ahora": request.form.get("perdida_reproceso_ahora", "").strip(),
        }
        creado, errores = datos.crear_movimiento_ahorro_bd(
            valores["id_config"],
            valores["concepto"],
            valores["gasto_cuadrillas_ahora"],
            valores["perdida_reproceso_ahora"],
        )
        if creado:
            flash(f"Movimiento {creado['id']} registrado correctamente en Ahorro_Reprocesos_Movimientos.", "ok")
            return redirect(url_for("admin_ahorros"))

    total_delta_gasto = sum(m["gasto_cuadrillas_ahora"] for m in movimientos)
    total_delta_perdida = sum(m["perdida_reproceso_ahora"] for m in movimientos)
    return render_template(
        "admin_ahorros.html",
        configs=configs,
        movimientos=movimientos,
        total_delta_gasto=total_delta_gasto,
        total_delta_perdida=total_delta_perdida,
        valores=valores,
        errores=errores,
        editando=None,
    )


@app.route("/admin/procesos/ahorros/<mid>/editar", methods=["GET", "POST"])
@solo_admin
def admin_ahorros_editar(mid):
    editando = datos.obtener_movimiento_ahorro_bd(mid) or abort(404)
    errores = []
    valores = {
        "id_config": editando["id_config"],
        "concepto": editando["concepto"],
        "gasto_cuadrillas_ahora": f"{editando['gasto_cuadrillas_ahora']:.2f}",
        "perdida_reproceso_ahora": f"{editando['perdida_reproceso_ahora']:.2f}",
    }
    if request.method == "POST":
        valores = {
            "id_config": request.form.get("id_config", "").strip(),
            "concepto": request.form.get("concepto", "").strip(),
            "gasto_cuadrillas_ahora": request.form.get("gasto_cuadrillas_ahora", "").strip(),
            "perdida_reproceso_ahora": request.form.get("perdida_reproceso_ahora", "").strip(),
        }
        actualizado, errores = datos.actualizar_movimiento_ahorro_bd(
            mid,
            valores["id_config"],
            valores["concepto"],
            valores["gasto_cuadrillas_ahora"],
            valores["perdida_reproceso_ahora"],
        )
        if actualizado:
            flash(f"Movimiento {actualizado['id']} actualizado correctamente.", "ok")
            return redirect(url_for("admin_ahorros"))

    configs, movimientos = datos.listar_ahorros_reprocesos_bd()
    total_delta_gasto = sum(m["gasto_cuadrillas_ahora"] for m in movimientos)
    total_delta_perdida = sum(m["perdida_reproceso_ahora"] for m in movimientos)
    return render_template(
        "admin_ahorros.html",
        configs=configs,
        movimientos=movimientos,
        total_delta_gasto=total_delta_gasto,
        total_delta_perdida=total_delta_perdida,
        valores=valores,
        errores=errores,
        editando=editando,
    )


@app.route("/admin/procesos/ahorros/<mid>/eliminar", methods=["POST"])
@solo_admin
def admin_ahorros_eliminar(mid):
    if datos.eliminar_movimiento_ahorro_bd(mid):
        flash(f"Movimiento {mid} eliminado correctamente.", "ok")
    else:
        flash(f"No se encontró el movimiento {mid}.", "error")
    return redirect(url_for("admin_ahorros"))


@app.route("/admin/procesos/tiempos-respuesta", methods=["GET", "POST"])
@solo_admin
def admin_tiempos_respuesta():
    registros = datos.listar_tiempos_respuesta_bd()
    errores = []
    valores = {}
    if request.method == "POST":
        for r in registros:
            campo = f"tiempo_{r['id']}"
            valores[r["id"]] = request.form.get(campo, "").strip()
        actualizados, errores = datos.actualizar_tiempos_respuesta_bd(valores)
        if actualizados:
            flash(
                f"Se actualizaron correctamente {actualizados} tiempo(s) de respuesta base en dbo.Respuesta_Viejo.",
                "ok",
            )
            return redirect(url_for("admin_tiempos_respuesta"))

    return render_template(
        "admin_tiempos_respuesta.html",
        registros=registros,
        valores=valores,
        errores=errores,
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
    categorias = sorted(datos.listar_categorias_bd(), key=lambda c: (c["depto"].lower(), c["nombre"].lower()))
    zonas = datos.listar_zonas_bd()
    emergencias = [
        {"id": e["id"], "tipo": e["tipo"], "nombre_evento": e["nombre_evento"]}
        for e in datos.listar_emergencias_bd()
    ]
    errores = []
    valores = {
        "es_emergencia": "no",
        "id_emergencia": "",
        "emergencia_nombre": "",
        "id_categoria": "",
        "id_departamento": "",
        "depto_nombre": "",
        "id_zona": "",
        "zona_nombre": request.args.get("zona", "").strip(),
        "lat": request.args.get("lat", "").strip(),
        "lng": request.args.get("lng", "").strip(),
        "referencia": "",
        "descripcion": "",
    }
    if request.method == "POST":
        f = request.form
        cat_sel = next((c for c in categorias if c["id"] == f.get("id_categoria", "").strip()), None)
        valores = {
            "es_emergencia": f.get("es_emergencia", "no").strip().lower(),
            "id_emergencia": f.get("id_emergencia", "").strip(),
            "emergencia_nombre": f.get("emergencia_nombre", "").strip(),
            "id_categoria": f.get("id_categoria", "").strip(),
            "id_departamento": cat_sel["depto_id"] if cat_sel else "",
            "depto_nombre": cat_sel["depto"] if cat_sel else "",
            "id_zona": f.get("id_zona", "").strip(),
            "zona_nombre": f.get("zona_nombre", "").strip(),
            "lat": f.get("lat", "").strip(),
            "lng": f.get("lng", "").strip(),
            "referencia": f.get("referencia", "").strip(),
            "descripcion": f.get("descripcion", "").strip(),
        }
        rutas_fotos, err_foto = _guardar_fotos_multiples(request.files.getlist("fotos"))
        if err_foto:
            errores = [err_foto]
        else:
            creada, errores = datos.crear_incidencia_directa_bd(
                session["uid"],
                valores["es_emergencia"],
                valores["id_emergencia"],
                valores["id_categoria"],
                valores["id_zona"],
                valores["lat"],
                valores["lng"],
                valores["referencia"],
                valores["descripcion"],
                rutas_fotos,
            )
            if creada:
                flash(
                    f"Incidencia {creada['id']} registrada (Actividad {creada['id_actividad']} · {len(creada['fotos'])} foto(s)). Ya aparece en el mapa.",
                    "ok",
                )
                return redirect(url_for("mapa"))
            _limpiar_archivos_guardados(rutas_fotos)

    return render_template(
        "inspector_nueva.html",
        categorias=categorias,
        zonas=zonas,
        emergencias=emergencias,
        valores=valores,
        errores=errores,
    )


@app.route("/inspector/rutas")
@app.route("/inspector/rutas/<modo>")
@solo_inspector
def inspector_rutas(modo="pendientes"):
    if modo not in ("pendientes", "terminadas"):
        abort(404)
    pendientes = datos.listar_rutas_inspector_bd(session["uid"], terminadas=False)
    terminadas = datos.listar_rutas_inspector_bd(session["uid"], terminadas=True)
    lista = terminadas if modo == "terminadas" else pendientes
    return render_template(
        "inspector_rutas.html",
        lista=lista,
        modo=modo,
        n_pendientes=len(pendientes),
        n_terminadas=len(terminadas),
    )


@app.route("/inspector/ruta/<rid>/visita", methods=["GET", "POST"])
@solo_inspector
def inspector_visita(rid):
    ruta = datos.obtener_ruta_asignada_bd(rid) or abort(404)
    if ruta["id_inspector"] != session["uid"]:
        abort(403)
    if ruta["estado"] != "Asignada":
        abort(404)

    if ruta["tipo_ruta"].upper() == "PROTOCOLO":
        errores = []
        valores = {"lat": "", "lng": "", "descripcion": ""}
        if request.method == "POST":
            valores = {
                "lat": request.form.get("lat", "").strip(),
                "lng": request.form.get("lng", "").strip(),
                "descripcion": request.form.get("descripcion", "").strip(),
            }
            rutas_fotos, err_foto = _guardar_fotos_multiples(request.files.getlist("fotos"))
            if err_foto:
                errores = [err_foto]
            else:
                creada, errores = datos.completar_ruta_protocolo_bd(
                    rid,
                    session["uid"],
                    valores["lat"],
                    valores["lng"],
                    valores["descripcion"],
                    rutas_fotos,
                )
                if creada:
                    flash(
                        f"Ruta {rid} completada ({creada['id']} · {len(creada['fotos'])} foto(s)).",
                        "ok",
                    )
                    return redirect(url_for("inspector_rutas", modo="terminadas"))
                _limpiar_archivos_guardados(rutas_fotos)
        return render_template(
            "inspector_completar_protocolo.html",
            r=ruta,
            valores=valores,
            errores=errores,
        )

    denuncia = datos.obtener_denuncia_bd(ruta["id_denuncia"]) or abort(404)
    emergencias_lista = [
        {"id": e["id"], "tipo": e["tipo"], "nombre_evento": e["nombre_evento"]}
        for e in datos.listar_emergencias_bd()
    ]
    errores = []
    valores = {
        "es_emergencia": "no",
        "id_emergencia": "",
        "emergencia_nombre": "",
        "referencia": "",
        "descripcion": "",
    }
    if request.method == "POST":
        valores = {
            "es_emergencia": request.form.get("es_emergencia", "no").strip().lower(),
            "id_emergencia": request.form.get("id_emergencia", "").strip(),
            "emergencia_nombre": request.form.get("emergencia_nombre", "").strip(),
            "referencia": request.form.get("referencia", "").strip(),
            "descripcion": request.form.get("descripcion", "").strip(),
        }
        rutas_fotos, err_foto = _guardar_fotos_multiples(request.files.getlist("fotos"))
        if err_foto:
            errores = [err_foto]
        else:
            creada, errores = datos.completar_ruta_denuncia_bd(
                rid,
                session["uid"],
                valores["es_emergencia"],
                valores["id_emergencia"],
                valores["referencia"],
                valores["descripcion"],
                rutas_fotos,
            )
            if creada:
                flash(
                    f"Incidencia {creada['id']} registrada ({len(creada['fotos'])} foto(s)). "
                    f"La ruta {rid} pasó a estado 'Completado'.",
                    "ok",
                )
                return redirect(url_for("inspector_rutas", modo="terminadas"))
            _limpiar_archivos_guardados(rutas_fotos)

    return render_template(
        "inspector_completar_denuncia.html",
        r=ruta,
        denuncia=denuncia,
        emergencias=emergencias_lista,
        valores=valores,
        errores=errores,
    )


@app.route("/inspector/actividad/<aid>/auditoria", methods=["GET", "POST"])
@solo_inspector
def inspector_auditoria(aid):
    """
    Permite a cualquier inspector registrar una auditoría (AUD-2026-000XXX)
    y sus fotos (AFT-2026-000XXX) sobre una actividad que ya tenga al menos
    una orden de trabajo.
    """
    act = datos.obtener_actividad_completa_bd(aid) or abort(404)
    if not act["ordenes"]:
        flash("Solo se puede realizar una auditoría cuando la actividad ya tiene una orden de trabajo.", "error")
        return redirect(url_for("actividad_detalle", aid=aid))

    errores = []
    valores = {"estado": "Terminado", "observacion": ""}
    if request.method == "POST":
        valores = {
            "estado": request.form.get("estado", "").strip(),
            "observacion": request.form.get("observacion", "").strip(),
        }
        rutas_fotos, err_foto = _guardar_fotos_multiples(request.files.getlist("fotos"))
        if err_foto:
            errores = [err_foto]
        else:
            creada, errores = datos.crear_auditoria_bd(
                aid,
                session["uid"],
                valores["estado"],
                valores["observacion"],
                rutas_fotos,
            )
            if creada:
                flash(
                    f"Auditoría {creada['id']} registrada ({len(creada['fotos'])} foto(s)). "
                    f"La actividad {aid} y sus reportes pasaron a estado '{creada['estado']}'.",
                    "ok",
                )
                return redirect(url_for("actividad_detalle", aid=aid))
            _limpiar_archivos_guardados(rutas_fotos)

    return render_template(
        "inspector_auditoria.html",
        a=act,
        valores=valores,
        errores=errores,
    )


@app.route("/inspector/denuncia/<did>/editar", methods=["GET", "POST"])
@solo_inspector
def inspector_editar_denuncia(did):
    """
    Permite a cualquier inspector editar una denuncia en dbo.Denuncias siempre que
    no haya sido asignada a otro inspector en dbo.Asignar_rutas.
    """
    denuncia = datos.obtener_denuncia_bd(did) or abort(404)
    asignado_id = datos.obtener_inspector_asignado_denuncia_bd(did)
    if asignado_id and asignado_id != session["uid"]:
        flash(f"Denuncia asignada a inspector codigo: {asignado_id}", "error")
        return redirect(url_for("actividad_detalle", aid=denuncia["id_actividad"]))

    errores = []
    valores = {
        "id_categoria": denuncia["id_categoria"],
        "categoria_nombre": denuncia["categoria"],
        "depto_nombre": denuncia["departamento"],
        "id_zona": denuncia["id_zona"],
        "zona_nombre": denuncia["zona"],
        "nombre_denunciante": "" if denuncia["denunciante"] == "Anónimo" else denuncia["denunciante"],
        "contacto": "" if denuncia["contacto"] == "-" else denuncia["contacto"],
        "lat": f"{denuncia['lat']:.6f}",
        "lng": f"{denuncia['lng']:.6f}",
        "referencia": denuncia["referencia"],
        "descripcion": denuncia["descripcion"],
    }

    if request.method == "POST":
        f = request.form
        valores = {
            "id_categoria": f.get("id_categoria", "").strip(),
            "categoria_nombre": f.get("categoria_nombre", "").strip(),
            "depto_nombre": denuncia["departamento"],
            "id_zona": f.get("id_zona", "").strip(),
            "zona_nombre": f.get("zona_nombre", "").strip(),
            "nombre_denunciante": f.get("nombre_denunciante", "").strip(),
            "contacto": f.get("contacto", "").strip(),
            "lat": f.get("lat", "").strip(),
            "lng": f.get("lng", "").strip(),
            "referencia": f.get("referencia", "").strip(),
            "descripcion": f.get("descripcion", "").strip(),
        }
        actualizada, errores = datos.actualizar_denuncia_inspector_bd(
            did,
            session["uid"],
            valores["id_categoria"],
            valores["id_zona"],
            valores["nombre_denunciante"],
            valores["contacto"],
            valores["lat"],
            valores["lng"],
            valores["referencia"],
            valores["descripcion"],
        )
        if actualizada:
            flash(f"Denuncia {actualizada['id']} actualizada correctamente.", "ok")
            return redirect(url_for("actividad_detalle", aid=actualizada["id_actividad"]))

    return render_template(
        "inspector_editar_denuncia.html",
        d=denuncia,
        categorias=datos.listar_categorias_bd(),
        zonas=datos.listar_zonas_bd(),
        valores=valores,
        errores=errores,
    )


@app.route("/inspector/rio-ulua", methods=["GET", "POST"])
@solo_inspector
def inspector_rio_ulua():
    """
    Entrada periódica (trimestral) para que un inspector registre la cota máxima
    del Río Ulúa en dbo.Registro_Rio_Ulua (RUA-2026-000XXX), siempre ligada a
    EMR-2026-000001 y con nivel_alerta_m fijo en 10.00.
    """
    emergencia = datos.obtener_emergencia_rio_ulua_bd()
    errores = []
    valores = {"cota_max_m": ""}

    if request.method == "POST":
        valores["cota_max_m"] = request.form.get("cota_max_m", "").strip()
        creado, errores = datos.crear_registro_rio_ulua_bd(
            session["uid"],
            valores["cota_max_m"],
        )
        if creado:
            flash(
                f"Registro {creado['id']} guardado ({creado['cota_max_m']:.2f} m · Alerta: {creado['nivel_alerta_m']:.2f} m).",
                "ok",
            )
            return redirect(url_for("inspector_rio_ulua"))

    return render_template(
        "inspector_rio_ulua.html",
        emergencia=emergencia,
        nivel_alerta=float(datos.NIVEL_ALERTA_RIO_ULUA_M),
        registros=datos.listar_registros_rio_ulua_bd(),
        valores=valores,
        errores=errores,
    )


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


@app.route("/empleado/actividad/<aid>/orden-trabajo", methods=["GET", "POST"])
@solo_empleado
def empleado_orden_trabajo(aid):
    act = datos.obtener_actividad_completa_bd(aid) or abort(404)
    if datos._normalizar_texto(act["depto"]) != datos._normalizar_texto(session.get("depto")):
        abort(403)

    errores = []
    valores = {"id_cuadrilla": "", "cuadrilla_nombre": "", "instrucciones": "", "descripcion": ""}
    materiales_previos = []

    if request.method == "POST":
        f = request.form
        valores = {
            "id_cuadrilla": f.get("id_cuadrilla", "").strip(),
            "cuadrilla_nombre": f.get("cuadrilla_nombre", "").strip(),
            "instrucciones": f.get("instrucciones", "").strip(),
            "descripcion": f.get("descripcion", "").strip(),
        }
        mat_ids = f.getlist("material_id")
        mat_cants = f.getlist("material_cantidad")
        pares = list(zip(mat_ids, mat_cants))
        for mid, mcant in pares:
            try:
                c_int = int(mcant)
            except ValueError:
                c_int = 0
            if mid.strip() and c_int > 0:
                materiales_previos.append({"id": mid.strip(), "cantidad": c_int})

        creada, errores = datos.crear_orden_trabajo_bd(
            aid,
            session["uid"],
            session.get("depto_id"),
            valores["id_cuadrilla"],
            valores["instrucciones"],
            valores["descripcion"],
            pares,
        )
        if creada:
            flash(
                f"Orden de trabajo {creada['id']} creada ({len(creada['materiales'])} material(es)). "
                f"La actividad {aid} pasó a estado 'En proceso' y se notificó al inspector.",
                "ok",
            )
            return redirect(url_for("actividad_detalle", aid=aid))

    return render_template(
        "empleado_orden_trabajo.html",
        a=act,
        cuadrillas=datos.listar_cuadrillas_bd(),
        inventario=datos.listar_inventario_bd(),
        valores=valores,
        materiales_previos=materiales_previos,
        errores=errores,
    )


@app.route("/empleado/registros")
@solo_empleado
def empleado_registros():
    return render_template(
        "empleado_registros.html",
        ordenes=datos.listar_ordenes_depto_bd(session.get("depto_id")),
    )


if __name__ == "__main__":
    app.run(debug=True)
