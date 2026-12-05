"""
Pruebas de autenticación contra SQL Server (simulando las filas exactas de Correcciones.sql)
y validación estricta de roles por cada apartado de SIIMU.
"""

from contextlib import contextmanager
from datetime import datetime, timedelta
from decimal import Decimal
import os
import unittest
from unittest.mock import patch

from werkzeug.security import generate_password_hash

import app as siimu_app
import datos
import db


# Datos exactos tomados de Correcciones.sql
DEPARTAMENTOS_SQL = {
    "DEP-2026-000001": "Ordenamiento Territorial",
    "DEP-2026-000002": "Justicia",
    "DEP-2026-000003": "Obras Públicas",
    "DEP-2026-000004": "Aseo Urbano",
    "DEP-2026-000005": "Unidad Ambiental",
    "DEP-2026-000006": "Gerencia de Proyectos",
    "DEP-2026-000007": "Administracion",
    "DEP-2026-000008": "Inspectores",
}

COLORES_DEPTO_SQL = {
    "DEP-2026-000001": "#6477F5",
    "DEP-2026-000002": "#F3C600",
    "DEP-2026-000003": "#E10646",
    "DEP-2026-000004": "#22A7F0",
    "DEP-2026-000005": "#2E9E4B",
    "DEP-2026-000006": "#A855F7",
    "DEP-2026-000007": "#64748B",
    "DEP-2026-000008": "#F97316",
}


def crear_estado_bd_prueba():
    usuarios = [
        ("USR-2026-000001", "Administrador", "Carlos", "Mendoza", "carlos.mendoza@ejemplo.com", "DEP-2026-000007"),
        ("USR-2026-000002", "Jefe Ordenamiento Territorial", "Sofía", "Ramírez", "sofia.ramirez@ejemplo.com", "DEP-2026-000001"),
        ("USR-2026-000003", "Jefe Justicia", "Fernando", "Castillo", "fernando.castillo@ejemplo.com", "DEP-2026-000002"),
        ("USR-2026-000004", "Jefe Obras Públicas", "Valeria", "Herrera", "valeria.herrera@ejemplo.com", "DEP-2026-000003"),
        ("USR-2026-000005", "Jefe Aseo Urbano", "Andrés", " Morales", "andres.morales@ejemplo.com", "DEP-2026-000004"),
        ("USR-2026-000006", "Jefe Unidad Ambiental", "Lucía", "Gómez", "lucia.gomez@ejemplo.com", "DEP-2026-000005"),
        ("USR-2026-000007", "Jefe Gerencia de Proyectos", "Diego", "Navarro", "diego.navarro@ejemplo.com", "DEP-2026-000006"),
        ("USR-2026-000008", "Inspector", "Mateo", "Vargas", "mateo.vargas@ejemplo.com", "DEP-2026-000008"),
        ("USR-2026-000009", "Inspector", "Camila", "Flores", "camila.flores@ejemplo.com", "DEP-2026-000008"),
        ("USR-2026-000010", "Inspector", "Javier", "Reyes", "javier.reyes@ejemplo.com", "DEP-2026-000008"),
        ("USR-2026-000011", "Inspector", "Isabella", "Cruz", "isabella.cruz@ejemplo.com", "DEP-2026-000008"),
        ("USR-2026-000012", "Inspector", "Sebastián", "Ortiz", "sebastian.ortiz@ejemplo.com", "DEP-2026-000008"),
    ]
    credenciales = [
        ("CRD-2026-000001", "USR-2026-000001", "carlos.mendoza", "123456"),
        ("CRD-2026-000002", "USR-2026-000002", "sofia.ramirez", "123456"),
        ("CRD-2026-000003", "USR-2026-000003", "fernando.castillo", "123456"),
        ("CRD-2026-000004", "USR-2026-000004", "valeria.herrera", "123456"),
        ("CRD-2026-000005", "USR-2026-000005", "andres.morales", generate_password_hash("123456")),  # prueba hash Werkzeug
        ("CRD-2026-000006", "USR-2026-000006", "lucia.gomez", "123456"),
        ("CRD-2026-000007", "USR-2026-000007", "diego.navarro", "123456"),
        ("CRD-2026-000008", "USR-2026-000008", "mateo.vargas", "123456"),
        ("CRD-2026-000009", "USR-2026-000009", "camila.flores", "123456"),
        ("CRD-2026-000010", "USR-2026-000010", "javier.reyes", "123456"),
        ("CRD-2026-000011", "USR-2026-000011", "isabella.cruz", "123456"),
        ("CRD-2026-000012", "USR-2026-000012", "sebastian.ortiz", "123456"),
    ]
    categorias = [
        ("CAT-2026-000011", "Bache", "Alta", "DEP-2026-000003"),
        ("CAT-2026-000030", "Solicitud de proyecto", "Baja", "DEP-2026-000006"),
        ("CAT-2026-000031", "Falta de señalización o seguridad en obra municipal", "Alta", "DEP-2026-000006"),
    ]
    maquinarias = []
    cuadrillas = [
        ("CUA-2026-000001", "Cuadrilla de Bacheo #1"),
        ("CUA-2026-000005", "Cuadrilla de Respuesta Rápida Vial"),
    ]
    zonas = [
        ("ZON-2026-000001", "Centro"),
        ("ZON-2026-000002", "Quebrada Seca"),
        ("ZON-2026-000007", "Bendeck"),
    ]
    emergencias = []
    despliegues = []
    actividades = [
        ("ACT-2026-000001", datetime(2026, 12, 4, 10, 0), "Emitida"),
    ]
    denuncias = [
        (
            "DEN-2026-000001", datetime(2026, 12, 4, 10, 0), "ACT-2026-000001",
            "CAT-2026-000011", "ZON-2026-000007", "DEP-2026-000003",
            "María López", "9958-5888", Decimal("15.403200"), Decimal("-87.792100"),
            "Frente al parque", "Bache profundo en calle principal", "Emitida",
        ),
    ]
    return {
        "usuarios": usuarios,
        "credenciales": credenciales,
        "categorias": categorias,
        "maquinarias": maquinarias,
        "cuadrillas": cuadrillas,
        "zonas": zonas,
        "emergencias": emergencias,
        "despliegues": despliegues,
        "actividades": actividades,
        "denuncias": denuncias,
        "incidencias": [],
        "ordenes": [],
        "auditorias": [],
        "rutas_bd": [],
    }


class CursorFalso:
    def __init__(self, estado):
        self.estado = estado
        self._resultados = []

    def execute(self, sql, params=()):
        q = " ".join(sql.split()).lower()
        creds_por_uid = {c[1]: c for c in self.estado["credenciales"]}
        usuarios_por_id = {u[0]: u for u in self.estado["usuarios"]}

        if "where c.usuario = ?" in q:
            usuario_buscado = params[0]
            self._resultados = []
            for _, uid, usr, clave in self.estado["credenciales"]:
                if usr == usuario_buscado and uid in usuarios_por_id:
                    u = usuarios_por_id[uid]
                    self._resultados.append((
                        u[0], u[1], u[2], u[3], u[4], u[5], DEPARTAMENTOS_SQL[u[5]], usr, clave
                    ))
        elif "where u.id = ?" in q:
            uid_buscado = params[0]
            self._resultados = []
            u = usuarios_por_id.get(uid_buscado)
            c = creds_por_uid.get(uid_buscado)
            if u and c:
                self._resultados.append((
                    u[0], u[1], u[2], u[3], u[4], u[5], DEPARTAMENTOS_SQL[u[5]], c[2]
                ))
        elif "from dbo.departamentos order by id" in q:
            self._resultados = [(did, nom, COLORES_DEPTO_SQL[did]) for did, nom in sorted(DEPARTAMENTOS_SQL.items())]
        elif "from dbo.departamentos where id = ?" in q:
            did = params[0]
            self._resultados = [(did, DEPARTAMENTOS_SQL[did])] if did in DEPARTAMENTOS_SQL else []
        elif "from dbo.credenciales where lower(usuario) = ?" in q:
            u_low = params[0]
            self._resultados = [(1,)] if any(c[2].lower() == u_low for c in self.estado["credenciales"]) else []
        elif "select id from dbo.usuarios where id like ?" in q:
            pref = params[0].rstrip("%")
            self._resultados = [(u[0],) for u in self.estado["usuarios"] if u[0].startswith(pref)]
        elif "select id from dbo.credenciales where id like ?" in q:
            pref = params[0].rstrip("%")
            self._resultados = [(c[0],) for c in self.estado["credenciales"] if c[0].startswith(pref)]
        elif "select id from dbo.categorias where id like ?" in q:
            pref = params[0].rstrip("%")
            self._resultados = [(c[0],) for c in self.estado["categorias"] if c[0].startswith(pref)]
        elif "from dbo.categorias where lower(nombre) = ? and id_departamento = ?" in q:
            nom, did = params
            self._resultados = [(1,)] if any(c[1].lower() == nom and c[3] == did for c in self.estado["categorias"]) else []
        elif "insert into dbo.categorias" in q:
            self.estado["categorias"].append(tuple(params))
            self._resultados = []
        elif "from dbo.categorias as c" in q and "order by c.id desc" in q:
            self._resultados = [
                (c[0], c[1], c[2], c[3], DEPARTAMENTOS_SQL[c[3]])
                for c in sorted(self.estado["categorias"], key=lambda x: x[0], reverse=True)
            ]
        elif "from dbo.maquinarias order by id desc" in q:
            self._resultados = sorted(self.estado["maquinarias"], key=lambda x: x[0], reverse=True)
        elif "from dbo.maquinarias where id = ?" in q:
            mid = params[0]
            m = next((x for x in self.estado["maquinarias"] if x[0] == mid), None)
            self._resultados = [m] if m else []
        elif "from dbo.maquinarias where lower(modelo) = ? and id <> ?" in q:
            mod, mid = params
            self._resultados = [(1,)] if any(x[1].lower() == mod and x[0] != mid for x in self.estado["maquinarias"]) else []
        elif "from dbo.maquinarias where lower(modelo) = ?" in q:
            mod = params[0]
            self._resultados = [(1,)] if any(x[1].lower() == mod for x in self.estado["maquinarias"]) else []
        elif "select id from dbo.maquinarias where id like ?" in q:
            pref = params[0].rstrip("%")
            self._resultados = [(x[0],) for x in self.estado["maquinarias"] if x[0].startswith(pref)]
        elif "insert into dbo.maquinarias (" in q:
            self.estado["maquinarias"].append(tuple(params))
            self._resultados = []
        elif "update dbo.maquinarias set modelo = ? where id = ?" in q:
            mod, mid = params
            self.estado["maquinarias"] = [(x[0], mod) if x[0] == mid else x for x in self.estado["maquinarias"]]
            self._resultados = []
        elif "from dbo.cuadrillas order by id desc" in q:
            self._resultados = sorted(self.estado["cuadrillas"], key=lambda x: x[0], reverse=True)
        elif "from dbo.cuadrillas where id = ?" in q:
            cid = params[0]
            c = next((x for x in self.estado["cuadrillas"] if x[0] == cid), None)
            self._resultados = [c] if c else []
        elif "from dbo.cuadrillas where lower(nombre) = ? and id <> ?" in q:
            nom, cid = params
            self._resultados = [(1,)] if any(x[1].lower() == nom and x[0] != cid for x in self.estado["cuadrillas"]) else []
        elif "from dbo.cuadrillas where lower(nombre) = ?" in q:
            nom = params[0]
            self._resultados = [(1,)] if any(x[1].lower() == nom for x in self.estado["cuadrillas"]) else []
        elif "select id from dbo.cuadrillas where id like ?" in q:
            pref = params[0].rstrip("%")
            self._resultados = [(x[0],) for x in self.estado["cuadrillas"] if x[0].startswith(pref)]
        elif "insert into dbo.cuadrillas" in q:
            self.estado["cuadrillas"].append(tuple(params))
            self._resultados = []
        elif "update dbo.cuadrillas set nombre = ? where id = ?" in q:
            nom, cid = params
            self.estado["cuadrillas"] = [(x[0], nom) if x[0] == cid else x for x in self.estado["cuadrillas"]]
            self._resultados = []
        elif "from dbo.zonas order by nombre" in q:
            self._resultados = sorted(self.estado["zonas"], key=lambda x: x[1])
        elif "from dbo.zonas where nombre = ?" in q:
            zn = params[0]
            self._resultados = [(z[1],) for z in self.estado["zonas"] if z[1] == zn]
        elif "select id, nombre from dbo.zonas where id = ?" in q:
            zid = params[0]
            z = next((x for x in self.estado["zonas"] if x[0] == zid), None)
            self._resultados = [z] if z else []
        elif "select id, nombre, id_departamento from dbo.categorias where id = ?" in q:
            cid = params[0]
            c = next((x for x in self.estado["categorias"] if x[0] == cid), None)
            self._resultados = [(c[0], c[1], c[3])] if c else []
        elif "select id from dbo.actividad where id like ?" in q:
            pref = params[0].rstrip("%")
            self._resultados = [(a[0],) for a in self.estado["actividades"] if a[0].startswith(pref)]
        elif "select id from dbo.denuncias where id like ?" in q:
            pref = params[0].rstrip("%")
            self._resultados = [(d[0],) for d in self.estado["denuncias"] if d[0].startswith(pref)]
        elif "insert into dbo.actividad" in q:
            self.estado["actividades"].append(tuple(params))
            self._resultados = []
        elif "insert into dbo.denuncias" in q:
            self.estado["denuncias"].append(tuple(params))
            self._resultados = []
        elif "select 1 from dbo.actividad where id = ?" in q:
            aid = params[0]
            self._resultados = [(1,)] if any(a[0] == aid for a in self.estado["actividades"]) else []
        elif "select id, fecha_creacion, estado from dbo.actividad where id = ?" in q:
            aid = params[0]
            a = next((x for x in self.estado["actividades"] if x[0] == aid), None)
            self._resultados = [a] if a else []
        elif "update dbo.actividad set estado = ? where id = ?" in q:
            est, aid = params
            self.estado["actividades"] = [(a[0], a[1], est) if a[0] == aid else a for a in self.estado["actividades"]]
            self._resultados = []
        elif "update dbo.denuncias set estado = ? where id_actividad = ?" in q:
            est, aid = params
            self.estado["denuncias"] = [d[:-1] + (est,) if d[2] == aid else d for d in self.estado["denuncias"]]
            self._resultados = []
        elif "update dbo.incidencias set estado = ? where id_actividad = ?" in q:
            self._resultados = []
        elif "update dbo.orden_trabajo set estado = ? where id_actividad = ?" in q:
            self._resultados = []
        elif "update dbo.auditorias set estado = ? where id_actividad = ?" in q:
            self._resultados = []
        elif "update dbo.asignar_rutas set estado = ?" in q:
            self._resultados = []
        elif "from dbo.denuncias as dn" in q and "where dn.estado = 'emitida'" in q:
            cats = {c[0]: c for c in self.estado["categorias"]}
            zonas_map = {z[0]: z[1] for z in self.estado["zonas"]}
            self._resultados = []
            for d in self.estado["denuncias"]:
                if d[12] == "Emitida":
                    cat = cats[d[3]]
                    self._resultados.append((
                        d[0], d[1], d[2], d[3], cat[1], cat[2],
                        d[4], zonas_map[d[4]], d[5], DEPARTAMENTOS_SQL[d[5]],
                        d[6], d[7], d[8], d[9], d[10], d[11], d[12],
                    ))
        elif "from dbo.denuncias as dn" in q and "where dn.id = ?" in q:
            did = params[0]
            cats = {c[0]: c for c in self.estado["categorias"]}
            zonas_map = {z[0]: z[1] for z in self.estado["zonas"]}
            d = next((x for x in self.estado["denuncias"] if x[0] == did), None)
            if d:
                cat = cats[d[3]]
                self._resultados = [(
                    d[0], d[1], d[2], d[3], cat[1], cat[2],
                    d[4], zonas_map[d[4]], d[5], DEPARTAMENTOS_SQL[d[5]],
                    d[6], d[7], d[8], d[9], d[10], d[11], d[12],
                )]
            else:
                self._resultados = []
        elif "select id, id_actividad, id_zona, latitud, longitud, estado from dbo.denuncias where id = ?" in q:
            did = params[0]
            d = next((x for x in self.estado["denuncias"] if x[0] == did), None)
            self._resultados = [(d[0], d[2], d[4], d[8], d[9], d[12])] if d else []
        elif "select id, rol, nombre, apellido from dbo.usuarios where id = ?" in q:
            uid = params[0]
            u = usuarios_por_id.get(uid)
            self._resultados = [(u[0], u[1], u[2], u[3])] if u else []
        elif "select id from dbo.asignar_rutas where id like ?" in q:
            pref = params[0].rstrip("%")
            self._resultados = [(r[0],) for r in self.estado["rutas_bd"] if r[0].startswith(pref)]
        elif "insert into dbo.asignar_rutas" in q:
            if "'denuncia'" in q:
                # params: ruta_id, iid, aid_admin, did, id_zona, lat, lng, instr, fp, ahora
                r = (params[0], params[1], params[2], "DENUNCIA", params[3], params[4], params[5], params[6], params[7], params[8], params[9], "Asignada")
            else:
                # params: ruta_id, iid, aid_admin, zid, instr, fp, ahora
                r = (params[0], params[1], params[2], "PROTOCOLO", None, params[3], None, None, params[4], params[5], params[6], "Asignada")
            self.estado["rutas_bd"].append(r)
            self._resultados = []
        elif "update dbo.denuncias set estado = 'asignada' where id_actividad = ?" in q:
            aid = params[0]
            self.estado["denuncias"] = [d[:-1] + ("Asignada",) if d[2] == aid else d for d in self.estado["denuncias"]]
            self._resultados = []
        elif "update dbo.actividad set estado = 'asignada' where id = ?" in q:
            aid = params[0]
            self.estado["actividades"] = [(a[0], a[1], "Asignada") if a[0] == aid else a for a in self.estado["actividades"]]
            self._resultados = []
        elif "from dbo.asignar_rutas as ar" in q:
            zonas_map = {z[0]: z[1] for z in self.estado["zonas"]}
            self._resultados = []
            for r in sorted(self.estado["rutas_bd"], key=lambda x: (x[10], x[0]), reverse=True):
                ui = usuarios_por_id[r[1]]
                ua = usuarios_por_id[r[2]]
                self._resultados.append((
                    r[0], r[3], r[1], f"{ui[2]} {ui[3]}", r[2], f"{ua[2]} {ua[3]}",
                    r[4], r[5], zonas_map.get(r[5], "-"), r[8], r[9], r[10], r[11],
                ))
        elif "from dbo.actividad as a" in q and "outer apply" in q:
            cats = {c[0]: c for c in self.estado["categorias"]}
            zonas_map = {z[0]: z[1] for z in self.estado["zonas"]}
            self._resultados = []
            for a in sorted(self.estado["actividades"], key=lambda x: (x[1], x[0]), reverse=True):
                dens = [d for d in self.estado["denuncias"] if d[2] == a[0]]
                if not dens:
                    continue
                d0 = dens[-1]
                cat = cats[d0[3]]
                dep_id = cat[3]
                self._resultados.append((
                    a[0], a[1], a[2], d0[8], d0[9],
                    cat[0], cat[1], cat[2], dep_id, DEPARTAMENTOS_SQL[dep_id], COLORES_DEPTO_SQL[dep_id],
                    zonas_map.get(d0[4], "Sin zona"), d0[11] or "", d0[10] or "", "",
                    len(dens), 0, 0, 0,
                ))
        elif "from dbo.denuncias as dn" in q and "where dn.id_actividad = ?" in q:
            aid = params[0]
            cats = {c[0]: c for c in self.estado["categorias"]}
            zonas_map = {z[0]: z[1] for z in self.estado["zonas"]}
            self._resultados = []
            for d in self.estado["denuncias"]:
                if d[2] == aid:
                    cat = cats[d[3]]
                    dep_id = cat[3]
                    self._resultados.append((
                        d[0], d[1], cat[1], cat[2], dep_id, DEPARTAMENTOS_SQL[dep_id], COLORES_DEPTO_SQL[dep_id],
                        zonas_map[d[4]], d[6], d[7], d[8], d[9], d[10], d[11], d[12],
                    ))
        elif "from dbo.incidencias as i" in q and "where i.id_actividad = ?" in q:
            self._resultados = []
        elif "from dbo.orden_trabajo as ot" in q and "where ot.id_actividad = ?" in q:
            self._resultados = []
        elif "from dbo.auditorias as au" in q and "where au.id_actividad = ?" in q:
            self._resultados = []
        elif "from dbo.emergencias where tipo = 'maquinaria'" in q:
            self._resultados = [
                (e[0], e[2], e[5], e[3], e[4])
                for e in sorted(self.estado["emergencias"], key=lambda x: x[0], reverse=True)
                if e[1] == "MAQUINARIA"
            ]
        elif "from dbo.emergencias order by id desc" in q:
            self._resultados = sorted(self.estado["emergencias"], key=lambda x: x[0], reverse=True)
        elif "select id, tipo, nombre_evento from dbo.emergencias where id = ?" in q:
            eid = params[0]
            e = next((x for x in self.estado["emergencias"] if x[0] == eid), None)
            self._resultados = [(e[0], e[1], e[2])] if e else []
        elif "from dbo.emergencias where id = ?" in q:
            eid = params[0]
            e = next((x for x in self.estado["emergencias"] if x[0] == eid), None)
            self._resultados = [e] if e else []
        elif "from dbo.maquinarias_desplegadas as md" in q and "where md.id = ?" in q:
            mdid = params[0]
            emrs = {e[0]: e for e in self.estado["emergencias"]}
            maqs = {m[0]: m for m in self.estado["maquinarias"]}
            d = next((x for x in self.estado["despliegues"] if x[0] == mdid), None)
            self._resultados = [(d[0], d[1], emrs[d[1]][2], d[2], maqs[d[2]][1], d[3])] if d else []
        elif "from dbo.maquinarias_desplegadas as md" in q and "order by md.id desc" in q:
            emrs = {e[0]: e for e in self.estado["emergencias"]}
            maqs = {m[0]: m for m in self.estado["maquinarias"]}
            self._resultados = [
                (d[0], d[1], emrs[d[1]][2], d[2], maqs[d[2]][1], d[3])
                for d in sorted(self.estado["despliegues"], key=lambda x: x[0], reverse=True)
            ]
        elif "from dbo.maquinarias_desplegadas where id = ?" in q:
            mdid = params[0]
            self._resultados = [(1,)] if any(d[0] == mdid for d in self.estado["despliegues"]) else []
        elif "sum(unidades_desplegadas)" in q and "and id <> ?" in q:
            eid, mdid = params
            tot = sum(d[3] for d in self.estado["despliegues"] if d[1] == eid and d[0] != mdid)
            self._resultados = [(tot,)]
        elif "sum(unidades_desplegadas)" in q:
            eid = params[0]
            tot = sum(d[3] for d in self.estado["despliegues"] if d[1] == eid)
            self._resultados = [(tot,)]
        elif "select id from dbo.maquinarias_desplegadas where id like ?" in q:
            pref = params[0].rstrip("%")
            self._resultados = [(d[0],) for d in self.estado["despliegues"] if d[0].startswith(pref)]
        elif "insert into dbo.maquinarias_desplegadas" in q:
            self.estado["despliegues"].append(tuple(params))
            self._resultados = []
        elif "update dbo.maquinarias_desplegadas set id_emergencia = ?" in q:
            eid, mid, uni, mdid = params
            self.estado["despliegues"] = [
                (mdid, eid, mid, uni) if d[0] == mdid else d
                for d in self.estado["despliegues"]
            ]
            self._resultados = []
        elif "select id from dbo.emergencias where id like ?" in q:
            pref = params[0].rstrip("%")
            self._resultados = [(x[0],) for x in self.estado["emergencias"] if x[0].startswith(pref)]
        elif "insert into dbo.emergencias" in q:
            self.estado["emergencias"].append(tuple(params))
            self._resultados = []
        elif "update dbo.emergencias set tipo = ?" in q:
            tipo, nom, fi, ff, zona, eid = params
            self.estado["emergencias"] = [
                (eid, tipo, nom, fi, ff, zona) if x[0] == eid else x
                for x in self.estado["emergencias"]
            ]
            self._resultados = []
        elif "insert into dbo.usuarios" in q:
            self.estado["usuarios"].append(tuple(params))
            self._resultados = []
        elif "insert into dbo.credenciales" in q:
            self.estado["credenciales"].append(tuple(params))
            self._resultados = []
        elif "order by u.id desc" in q:
            self._resultados = []
            for u in sorted(self.estado["usuarios"], key=lambda x: x[0], reverse=True):
                c = creds_por_uid.get(u[0])
                self._resultados.append((
                    u[0], u[1], u[2], u[3], u[4], u[5], DEPARTAMENTOS_SQL[u[5]],
                    c[2] if c else None, c[0] if c else None
                ))
        elif "order by u.id" in q:
            self._resultados = []
            for u in sorted(self.estado["usuarios"], key=lambda x: x[0]):
                c = creds_por_uid.get(u[0])
                if c:
                    self._resultados.append((
                        u[0], u[1], u[2], u[3], u[4], u[5], DEPARTAMENTOS_SQL[u[5]], c[2]
                    ))
        else:
            raise AssertionError(f"Consulta inesperada en prueba: {sql}")

    def fetchone(self):
        return self._resultados[0] if self._resultados else None

    def fetchall(self):
        return list(self._resultados)


class ConexionFalsa:
    def __init__(self, estado):
        self.estado = estado

    def cursor(self):
        return CursorFalso(self.estado)

    def commit(self):
        pass

    def rollback(self):
        pass

    def close(self):
        pass


class PruebasLoginYRoles(unittest.TestCase):
    def setUp(self):
        self.estado_bd = crear_estado_bd_prueba()
        siimu_app.app.config["TESTING"] = True
        self.client = siimu_app.app.test_client()

        @contextmanager
        def conexion_mock():
            yield ConexionFalsa(self.estado_bd)

        self.patcher = patch("db.conexion", side_effect=conexion_mock)
        self.patcher.start()

    def tearDown(self):
        self.patcher.stop()

    def _login(self, rol, usuario, clave="123456"):
        return self.client.post(
            f"/login/{rol}",
            data={"usuario": usuario, "clave": clave},
            follow_redirects=False,
        )

    def test_construir_cadena_conexion_monster_asp(self):
        env = {
            "DB_SERVER": "db9999.public.databaseasp.net",
            "DB_PORT": "1433",
            "DB_NAME": "db81302",
            "DB_USER": "db81302",
            "DB_PASSWORD": "secreto",
            "DB_DRIVER": "ODBC Driver 18 for SQL Server",
            "DB_ENCRYPT": "yes",
            "DB_TRUST_CERT": "yes",
            "DB_CONNECTION_STRING": "",
        }
        with patch.dict(os.environ, env, clear=False):
            cadena = db.construir_cadena_conexion()
        self.assertIn("SERVER=db9999.public.databaseasp.net,1433", cadena)
        self.assertIn("DATABASE=db81302", cadena)
        self.assertIn("UID=db81302", cadena)
        self.assertIn("TrustServerCertificate=yes", cadena)

    def test_mapeo_roles_exacto(self):
        self.assertEqual(datos.mapear_rol_bd("Administrador"), "admin")
        self.assertEqual(datos.mapear_rol_bd("Inspector"), "inspector")
        for rol_jefe in (
            "Jefe Ordenamiento Territorial",
            "Jefe Justicia",
            "Jefe Obras Públicas",
            "Jefe Obras Publicas",
            "Jefe Aseo Urbano",
            "Jefe Unidad Ambiental",
            "Jefe Gerencia de Proyectos",
        ):
            self.assertEqual(datos.mapear_rol_bd(rol_jefe), "empleado", rol_jefe)
        self.assertIsNone(datos.mapear_rol_bd("Otro Rol"))

    def test_acceso_sin_sesion(self):
        resp_html = self.client.get("/dashboards")
        self.assertEqual(resp_html.status_code, 302)
        self.assertTrue(resp_html.headers["Location"].endswith("/"))

        resp_api = self.client.get("/api/incidencias")
        self.assertEqual(resp_api.status_code, 401)
        self.assertIn("error", resp_api.get_json())

    def test_admin_login_y_permisos(self):
        # Rechazado en portal incorrecto
        resp_mal = self._login("inspector", "carlos.mendoza")
        self.assertEqual(resp_mal.status_code, 200)
        self.assertIn("no corresponde a este apartado", resp_mal.get_data(as_text=True))

        # Exitoso en portal admin
        resp_ok = self._login("admin", "carlos.mendoza")
        self.assertEqual(resp_ok.status_code, 302)
        self.assertTrue(resp_ok.headers["Location"].endswith("/panel"))

        # Verificar navbar unificado y eliminación del botón de Historial en el panel admin
        html_panel = self.client.get("/panel").get_data(as_text=True)
        self.assertIn("Bienvenido, Carlos Mendoza", html_panel)
        self.assertIn("Administrador", html_panel)
        self.assertNotIn("Historial de eliminaciones", html_panel)

        # Apartados permitidos (incluyendo rutas con ID varchar USR-2026-000008, editar ruta y procesos administrativos)
        for ruta in (
            "/panel", "/mapa", "/rutas", "/rutas/USR-2026-000008", "/rutas/USR-2026-000008/nueva",
            "/rutas/editar/R001", "/peticiones", "/dashboards", "/reportes/1", "/historial", "/incidencia/001",
            "/admin/procesos", "/admin/procesos/usuarios", "/admin/procesos/emergencias",
            "/admin/procesos/maquinarias-desplegadas", "/admin/procesos/ahorros",
            "/admin/procesos/categorias", "/admin/procesos/cuadrillas",
            "/admin/procesos/maquinaria", "/admin/procesos/tiempos-respuesta",
        ):
            self.assertEqual(self.client.get(ruta).status_code, 200, ruta)
        self.assertEqual(self.client.get("/admin/procesos/inexistente").status_code, 404)

        # Apartados restringidos a otros roles
        for ruta in ("/inspector/nueva", "/inspector/rutas", "/empleado/registros", "/empleado/incidencia/001"):
            self.assertEqual(self.client.get(ruta).status_code, 403, ruta)

    def test_inspector_login_y_permisos(self):
        # Rechazado en portal admin y empleado
        self.assertEqual(self._login("admin", "mateo.vargas").status_code, 200)
        self.assertEqual(self._login("empleado", "mateo.vargas").status_code, 200)

        # Exitoso en portal inspector
        resp = self._login("inspector", "mateo.vargas")
        self.assertEqual(resp.status_code, 302)

        # Permitidos (R001 pertenece al inspector_id=8, Mateo Vargas) y navbar con bienvenida
        html_mapa_insp = self.client.get("/mapa").get_data(as_text=True)
        self.assertIn("Bienvenido, Mateo Vargas", html_mapa_insp)
        self.assertIn("Inspector", html_mapa_insp)
        for ruta in ("/mapa", "/inspector/nueva", "/inspector/rutas", "/inspector/ruta/R001/visita"):
            self.assertEqual(self.client.get(ruta).status_code, 200, ruta)

        # Bloqueados: admin y empleado
        for ruta in ("/dashboards", "/reportes/1", "/rutas", "/peticiones", "/incidencia/001", "/admin/procesos", "/admin/procesos/usuarios", "/empleado/registros"):
            self.assertEqual(self.client.get(ruta).status_code, 403, ruta)

        # Otro inspector (Camila, id=9) no puede registrar visita de Mateo (R001)
        self.client.get("/salir")
        self.assertEqual(self._login("inspector", "camila.flores").status_code, 302)
        self.assertEqual(self.client.get("/inspector/ruta/R001/visita").status_code, 403)

    def test_seis_jefes_de_departamento_en_apartado_empleados(self):
        jefes = [
            ("sofia.ramirez", "Ordenamiento Territorial"),
            ("fernando.castillo", "Justicia"),
            ("valeria.herrera", "Obras Públicas"),
            ("andres.morales", "Aseo Urbano"),
            ("lucia.gomez", "Unidad Ambiental"),
            ("diego.navarro", "Gerencia de Proyectos"),
        ]
        for usuario, depto_esperado in jefes:
            self.client.get("/salir")
            # Bloqueado en admin
            self.assertEqual(self._login("admin", usuario).status_code, 200)
            # Permitido en empleado
            resp = self._login("empleado", usuario)
            self.assertEqual(resp.status_code, 302, usuario)

            with self.client.session_transaction() as sess:
                self.assertEqual(sess["rol"], "empleado")
                self.assertEqual(sess["depto"], depto_esperado)
                if usuario == "andres.morales":
                    self.assertEqual(sess["nombre"], "Andrés Morales")

            # API devuelve solo incidencias de su departamento
            api_resp = self.client.get("/api/incidencias")
            self.assertEqual(api_resp.status_code, 200)
            for inc in api_resp.get_json():
                self.assertEqual(inc["depto"], depto_esperado)

            # Bloqueado en admin e inspector
            self.assertEqual(self.client.get("/dashboards").status_code, 403)
            self.assertEqual(self.client.get("/admin/procesos").status_code, 403)
            self.assertEqual(self.client.get("/inspector/rutas").status_code, 403)
            self.assertEqual(self.client.get("/empleado/registros").status_code, 200)

        # Aislamiento entre departamentos: Obras Públicas (001) vs Aseo Urbano (002)
        self.client.get("/salir")
        self._login("empleado", "valeria.herrera")
        self.assertEqual(self.client.get("/empleado/incidencia/001").status_code, 200)
        self.assertEqual(self.client.get("/empleado/incidencia/002").status_code, 403)

    def test_portal_inicio_y_ciudadano_acceso_directo(self):
        html_inicio = self.client.get("/").get_data(as_text=True)
        self.assertIn("Sistema de Inspección de Incidencias y Mantenimiento Urbano", html_inicio)
        self.assertIn("El Progreso debe continuar", html_inicio)

        # El ingreso ciudadano (/login/ciudadano) no depende de la BD ni pide formulario
        with patch("db.conexion", side_effect=db.ErrorConexionBD("BD desconectada")):
            resp = self.client.get("/login/ciudadano", follow_redirects=False)
            self.assertEqual(resp.status_code, 302)
            self.assertTrue(resp.headers["Location"].endswith("/mapa"))

        resp_mapa = self.client.get("/mapa")
        self.assertEqual(resp_mapa.status_code, 200)
        self.assertNotIn("nav-usuario", resp_mapa.get_data(as_text=True))

        api_resp = self.client.get("/api/incidencias")
        self.assertEqual(api_resp.status_code, 200)
        items = api_resp.get_json()
        self.assertTrue(len(items) > 0)
        self.assertEqual(items[0]["color"], "#E10646")  # color rescatado desde Categorias -> Departamentos
        self.assertNotIn("prioridad", items[0])
        self.assertNotIn("inspector", items[0])
        self.assertNotIn("por_auditar", items[0])
        self.assertNotIn("conteos", items[0])

        # Bloqueado en cualquier apartado interno y en expediente de actividad
        for ruta in ("/dashboards", "/reportes/1", "/rutas", "/peticiones", "/actividad/ACT-2026-000001", "/admin/procesos", "/admin/procesos/usuarios", "/inspector/nueva", "/empleado/registros"):
            self.assertEqual(self.client.get(ruta).status_code, 403, ruta)

    def test_revalidacion_sesion_al_cambiar_rol_en_bd(self):
        self.assertEqual(self._login("admin", "carlos.mendoza").status_code, 302)
        self.assertEqual(self.client.get("/dashboards").status_code, 200)

        # Si RRHH cambia el rol en SQL de Administrador -> Inspector, la sesión previa se invalida
        self.estado_bd["usuarios"][0] = ("USR-2026-000001", "Inspector", "Carlos", "Mendoza", "carlos.mendoza@ejemplo.com", "DEP-2026-000008")
        resp = self.client.get("/dashboards")
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(resp.headers["Location"].endswith("/"))

    def test_error_conexion_bd_en_login_no_rompe_pantalla(self):
        with patch("db.conexion", side_effect=db.ErrorConexionBD("Timeout Monster ASP")):
            resp = self._login("admin", "carlos.mendoza")
            self.assertEqual(resp.status_code, 200)
            self.assertIn("No se pudo conectar con la base de datos", resp.get_data(as_text=True))

    def test_crear_usuario_y_credenciales_con_id_secuencial_y_validaciones(self):
        self.assertEqual(self._login("admin", "carlos.mendoza").status_code, 302)

        # GET muestra nombres de departamentos en el select, filtros de tabla y sin triggers de correo aleatorio
        html = self.client.get("/admin/procesos/usuarios").get_data(as_text=True)
        self.assertIn("Obras Públicas", html)
        self.assertIn("Jefe Obras Públicas", html)
        self.assertIn("f-usr-depto", html)
        self.assertIn("f-usr-nombre", html)
        self.assertIn("f-usr-id", html)
        self.assertNotIn('type="email"', html)
        self.assertNotIn('autocomplete="new-password"', html)

        # Validaciones fallidas: nombre con números, correo sin .com, contraseña < 6
        resp_mal = self.client.post("/admin/procesos/usuarios", data={
            "rol": "Jefe Obras Públicas",
            "nombre": "Ana123",
            "apellido": "L",
            "correo": "ana@municipio.hn",
            "id_departamento": "DEP-2026-000003",
            "usuario": "ana perez",
            "clave": "123",
        })
        self.assertEqual(resp_mal.status_code, 200)
        body_mal = resp_mal.get_data(as_text=True)
        self.assertIn("Nombre solo puede contener letras", body_mal)
        self.assertIn("termine en .com", body_mal)
        self.assertIn("mínimo 6 caracteres", body_mal)

        # Creación exitosa: genera USR-2026-000013 y CRD-2026-000013 y guarda id_Departamento
        resp_ok = self.client.post("/admin/procesos/usuarios", data={
            "rol": "Jefe Obras Públicas",
            "nombre": "María José",
            "apellido": "Delgado",
            "correo": "maria.delgado@ejemplo.com",
            "id_departamento": "DEP-2026-000003",
            "usuario": "maria.delgado",
            "clave": "claveSegura99",
        }, follow_redirects=False)
        self.assertEqual(resp_ok.status_code, 302)
        self.assertEqual(self.estado_bd["usuarios"][-1][0], "USR-2026-000013")
        self.assertEqual(self.estado_bd["usuarios"][-1][5], "DEP-2026-000003")
        self.assertEqual(self.estado_bd["credenciales"][-1][0], "CRD-2026-000013")
        self.assertEqual(self.estado_bd["credenciales"][-1][1], "USR-2026-000013")

        # Rechaza usuario duplicado
        resp_dup = self.client.post("/admin/procesos/usuarios", data={
            "rol": "Administrador",
            "nombre": "Pedro",
            "apellido": "Gómez",
            "correo": "pedro@ejemplo.com",
            "id_departamento": "DEP-2026-000007",
            "usuario": "maria.delgado",
            "clave": "abcdef",
        })
        self.assertEqual(resp_dup.status_code, 200)
        self.assertIn("ya está registrado", resp_dup.get_data(as_text=True))

        # El nuevo usuario puede iniciar sesión de inmediato en su apartado correspondiente
        self.client.get("/salir")
        resp_login = self._login("empleado", "maria.delgado", "claveSegura99")
        self.assertEqual(resp_login.status_code, 302)
        self.assertEqual(self.client.get("/empleado/registros").status_code, 200)
        # Y no puede acceder al formulario de crear usuarios
        self.assertEqual(self.client.post("/admin/procesos/usuarios", data={}).status_code, 403)

    def test_crear_categoria_con_id_secuencial_y_validaciones(self):
        self.assertEqual(self._login("admin", "carlos.mendoza").status_code, 302)

        html = self.client.get("/admin/procesos/categorias").get_data(as_text=True)
        self.assertIn("Obras Públicas", html)
        self.assertIn("CAT-2026-000031", html)

        # Validaciones: nombre vacío, prioridad inválida, departamento faltante
        resp_mal = self.client.post("/admin/procesos/categorias", data={
            "nombre": "   ",
            "prioridad": "Urgente",
            "id_departamento": "",
        })
        self.assertEqual(resp_mal.status_code, 200)
        body_mal = resp_mal.get_data(as_text=True)
        self.assertIn("Debe llenar el nombre", body_mal)
        self.assertIn("Alta, Media o Baja", body_mal)
        self.assertIn("Seleccione un departamento", body_mal)

        # Creación válida: genera CAT-2026-000032 y guarda el código DEP-2026-000003
        resp_ok = self.client.post("/admin/procesos/categorias", data={
            "nombre": "Hundimiento en puente",
            "prioridad": "Alta",
            "id_departamento": "DEP-2026-000003",
        }, follow_redirects=False)
        self.assertEqual(resp_ok.status_code, 302)
        self.assertEqual(
            self.estado_bd["categorias"][-1],
            ("CAT-2026-000032", "Hundimiento en puente", "Alta", "DEP-2026-000003"),
        )

        # Rechaza duplicado en el mismo departamento
        resp_dup = self.client.post("/admin/procesos/categorias", data={
            "nombre": "hundimiento en puente",
            "prioridad": "Media",
            "id_departamento": "DEP-2026-000003",
        })
        self.assertEqual(resp_dup.status_code, 200)
        self.assertIn("Ya existe la categoría", resp_dup.get_data(as_text=True))

        # Bloqueo para roles no admin
        self.client.get("/salir")
        self._login("inspector", "mateo.vargas")
        self.assertEqual(self.client.post("/admin/procesos/categorias", data={}).status_code, 403)

    def test_crear_y_editar_maquinarias_y_cuadrillas(self):
        self.assertEqual(self._login("admin", "carlos.mendoza").status_code, 302)

        # Maquinaria: rechaza vacío
        r_vacio = self.client.post("/admin/procesos/maquinaria", data={"modelo": "   "})
        self.assertEqual(r_vacio.status_code, 200)
        self.assertIn("Debe llenar el campo Modelo", r_vacio.get_data(as_text=True))

        # Maquinaria: crea MQR-2026-000001 y luego edita
        r_ok = self.client.post("/admin/procesos/maquinaria", data={"modelo": "Retroexcavadora CAT 420F"})
        self.assertEqual(r_ok.status_code, 302)
        self.assertEqual(self.estado_bd["maquinarias"][-1], ("MQR-2026-000001", "Retroexcavadora CAT 420F"))

        r_edit = self.client.post("/admin/procesos/maquinaria/MQR-2026-000001/editar", data={"modelo": "Retroexcavadora CAT 420F2"})
        self.assertEqual(r_edit.status_code, 302)
        self.assertEqual(self.estado_bd["maquinarias"][-1], ("MQR-2026-000001", "Retroexcavadora CAT 420F2"))

        # Cuadrilla: rechaza vacío
        rc_vacio = self.client.post("/admin/procesos/cuadrillas", data={"nombre": ""})
        self.assertEqual(rc_vacio.status_code, 200)
        self.assertIn("Debe llenar el campo Nombre", rc_vacio.get_data(as_text=True))

        # Cuadrilla: incrementa sobre CUA-2026-000005 -> CUA-2026-000006 y luego edita
        rc_ok = self.client.post("/admin/procesos/cuadrillas", data={"nombre": "Cuadrilla de Alumbrado #1"})
        self.assertEqual(rc_ok.status_code, 302)
        self.assertEqual(self.estado_bd["cuadrillas"][-1], ("CUA-2026-000006", "Cuadrilla de Alumbrado #1"))

        rc_edit = self.client.post("/admin/procesos/cuadrillas/CUA-2026-000006/editar", data={"nombre": "Cuadrilla de Alumbrado Norte"})
        self.assertEqual(rc_edit.status_code, 302)
        self.assertEqual(self.estado_bd["cuadrillas"][-1], ("CUA-2026-000006", "Cuadrilla de Alumbrado Norte"))

        # Bloqueo para roles no admin
        self.client.get("/salir")
        self._login("empleado", "valeria.herrera")
        self.assertEqual(self.client.post("/admin/procesos/maquinaria", data={"modelo": "Volqueta"}).status_code, 403)
        self.assertEqual(self.client.post("/admin/procesos/cuadrillas", data={"nombre": "Cuadrilla X"}).status_code, 403)

    def test_crear_y_editar_emergencias_con_fecha_pasada_y_fin_null(self):
        self.assertEqual(self._login("admin", "carlos.mendoza").status_code, 302)

        html = self.client.get("/admin/procesos/emergencias").get_data(as_text=True)
        self.assertIn("EMR-2026-000XXX", html)
        self.assertIn("Quebrada Seca", html)

        # Validaciones: tipo inválido, nombre vacío, fecha_fin menor a fecha_inicio
        r_mal = self.client.post("/admin/procesos/emergencias", data={
            "tipo": "OTRO",
            "nombre_evento": "  ",
            "fecha_inicio": "2026-06-10T10:00",
            "fecha_fin": "2026-06-09T08:00",
            "zona_vulnerable_afectada": "Centro",
        })
        self.assertEqual(r_mal.status_code, 200)
        txt = r_mal.get_data(as_text=True)
        self.assertIn("COMUN, MAQUINARIA o RIO_ULUA", txt)
        self.assertIn("Debe llenar el campo Nombre del evento", txt)
        self.assertIn("no puede ser anterior", txt)

        # Crear con fecha pasada y fecha_fin vacía (NULL) -> EMR-2026-000001
        r_ok = self.client.post("/admin/procesos/emergencias", data={
            "tipo": "RIO_ULUA",
            "nombre_evento": "Crecida histórica Ulúa",
            "fecha_inicio": "2025-11-15T06:30",
            "fecha_fin": "",
            "zona_vulnerable_afectada": "Quebrada Seca",
        })
        self.assertEqual(r_ok.status_code, 302)
        emr = self.estado_bd["emergencias"][-1]
        self.assertEqual(emr[0], "EMR-2026-000001")
        self.assertEqual(emr[1], "RIO_ULUA")
        self.assertIsNone(emr[4])  # fecha_fin NULL
        self.assertEqual(emr[5], "Quebrada Seca")

        # Editar luego para llenar fecha_fin
        r_edit = self.client.post("/admin/procesos/emergencias/EMR-2026-000001/editar", data={
            "tipo": "RIO_ULUA",
            "nombre_evento": "Crecida histórica Ulúa",
            "fecha_inicio": "2025-11-15T06:30",
            "fecha_fin": "2025-11-20T18:00",
            "zona_vulnerable_afectada": "Quebrada Seca",
        })
        self.assertEqual(r_edit.status_code, 302)
        self.assertIsNotNone(self.estado_bd["emergencias"][-1][4])

        # Bloqueo para roles no admin
        self.client.get("/salir")
        self._login("inspector", "mateo.vargas")
        self.assertEqual(self.client.post("/admin/procesos/emergencias", data={}).status_code, 403)

    def test_maquinarias_desplegadas_solo_tipo_maquinaria_y_limite_menor_10(self):
        self.assertEqual(self._login("admin", "carlos.mendoza").status_code, 302)

        # Preparar 1 emergencia COMUN, 1 emergencia MAQUINARIA y 1 maquinaria
        self.client.post("/admin/procesos/emergencias", data={
            "tipo": "COMUN", "nombre_evento": "Lluvia leve",
            "fecha_inicio": "2026-06-01T08:00", "fecha_fin": "", "zona_vulnerable_afectada": "Centro",
        })
        self.client.post("/admin/procesos/emergencias", data={
            "tipo": "MAQUINARIA", "nombre_evento": "Deslizamiento carretera norte",
            "fecha_inicio": "2026-06-02T09:00", "fecha_fin": "", "zona_vulnerable_afectada": "Bendeck",
        })
        self.client.post("/admin/procesos/maquinaria", data={"modelo": "Retroexcavadora CAT 420F"})

        # En GET solo aparece la emergencia tipo MAQUINARIA en el arreglo EMERGENCIAS_MAQ
        html = self.client.get("/admin/procesos/maquinarias-desplegadas").get_data(as_text=True)
        linea_js = next(l for l in html.splitlines() if "const EMERGENCIAS_MAQ =" in l)
        self.assertIn("Deslizamiento carretera norte", linea_js)
        self.assertNotIn("Lluvia leve", linea_js)

        # Rechaza emergencia de tipo COMUN aunque se fuerce su ID por POST
        r_tipo = self.client.post("/admin/procesos/maquinarias-desplegadas", data={
            "id_emergencia": "EMR-2026-000001",
            "id_maquinaria": "MQR-2026-000001",
            "unidades_desplegadas": "2",
        })
        self.assertEqual(r_tipo.status_code, 200)
        self.assertIn("tipo MAQUINARIA", r_tipo.get_data(as_text=True))

        # Rechaza unidades <= 0 o >= 10
        for malo in ("0", "-1", "10", "12"):
            r_u = self.client.post("/admin/procesos/maquinarias-desplegadas", data={
                "id_emergencia": "EMR-2026-000002",
                "id_maquinaria": "MQR-2026-000001",
                "unidades_desplegadas": malo,
            })
            self.assertEqual(r_u.status_code, 200)
            self.assertIn("menor que 10", r_u.get_data(as_text=True))

        # Crea MDS-2026-000001 con 6 unidades
        r_ok1 = self.client.post("/admin/procesos/maquinarias-desplegadas", data={
            "id_emergencia": "EMR-2026-000002",
            "id_maquinaria": "MQR-2026-000001",
            "unidades_desplegadas": "6",
        })
        self.assertEqual(r_ok1.status_code, 302)
        self.assertEqual(self.estado_bd["despliegues"][-1], ("MDS-2026-000001", "EMR-2026-000002", "MQR-2026-000001", 6))

        # Rechaza agregar 4 más (6 + 4 = 10 >= 10)
        r_lim = self.client.post("/admin/procesos/maquinarias-desplegadas", data={
            "id_emergencia": "EMR-2026-000002",
            "id_maquinaria": "MQR-2026-000001",
            "unidades_desplegadas": "4",
        })
        self.assertEqual(r_lim.status_code, 200)
        self.assertIn("disponibles: 3", r_lim.get_data(as_text=True))

        # Permite agregar 3 más (total 9 < 10) -> MDS-2026-000002 y editar MDS-2026-000001 a 5
        r_ok2 = self.client.post("/admin/procesos/maquinarias-desplegadas", data={
            "id_emergencia": "EMR-2026-000002",
            "id_maquinaria": "MQR-2026-000001",
            "unidades_desplegadas": "3",
        })
        self.assertEqual(r_ok2.status_code, 302)
        self.assertEqual(self.estado_bd["despliegues"][-1][0], "MDS-2026-000002")

        r_ed = self.client.post("/admin/procesos/maquinarias-desplegadas/MDS-2026-000001/editar", data={
            "id_emergencia": "EMR-2026-000002",
            "id_maquinaria": "MQR-2026-000001",
            "unidades_desplegadas": "5",
        })
        self.assertEqual(r_ed.status_code, 302)
        self.assertEqual(self.estado_bd["despliegues"][0][3], 5)

        # Bloqueo para roles no admin
        self.client.get("/salir")
        self._login("empleado", "valeria.herrera")
        self.assertEqual(self.client.get("/admin/procesos/maquinarias-desplegadas").status_code, 403)

    def test_peticiones_denuncia_actividad_mapa_y_sincronizacion_estado(self):
        self.assertEqual(self._login("admin", "carlos.mendoza").status_code, 302)

        # /peticiones muestra solo las 2 opciones: Agregar denuncia y Consultar (Reporte 4)
        html_pet = self.client.get("/peticiones").get_data(as_text=True)
        self.assertIn("/peticiones/nueva", html_pet)
        self.assertIn("/reportes/4", html_pet)

        # Rechaza fecha pasada en /peticiones/nueva
        ayer = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
        r_pas = self.client.post("/peticiones/nueva", data={
            "fecha": ayer,
            "id_categoria": "CAT-2026-000011",
            "id_zona": "ZON-2026-000001",
            "id_departamento": "DEP-2026-000003",
            "nombre_denunciante": "",
            "contacto": "",
            "lat": "15.401900",
            "lng": "-87.795800",
            "referencia": "Frente a alcaldía",
            "descripcion": "Bache en avenida central",
        })
        self.assertEqual(r_pas.status_code, 200)
        self.assertIn("no puede ser una fecha u hora pasada", r_pas.get_data(as_text=True))

        # Crea denuncia válida con nombre y contacto NULL y sin enviar id_departamento (se autocompleta desde la categoría)
        ahora = (datetime.now() + timedelta(minutes=2)).strftime("%Y-%m-%dT%H:%M")
        r_ok = self.client.post("/peticiones/nueva", data={
            "fecha": ahora,
            "id_categoria": "CAT-2026-000030",
            "id_zona": "ZON-2026-000001",
            "id_departamento": "",
            "nombre_denunciante": "",
            "contacto": "",
            "lat": "15.402500",
            "lng": "-87.794500",
            "referencia": "Esquina norte del parque",
            "descripcion": "Solicitud de obra de drenaje pluvial",
        }, follow_redirects=False)
        self.assertEqual(r_ok.status_code, 302)
        self.assertEqual(self.estado_bd["actividades"][-1][0], "ACT-2026-000002")
        self.assertEqual(self.estado_bd["actividades"][-1][2], "Emitida")
        den = self.estado_bd["denuncias"][-1]
        self.assertEqual(den[0], "DEN-2026-000002")
        self.assertEqual(den[2], "ACT-2026-000002")
        self.assertEqual(den[5], "DEP-2026-000006")  # id_departamento autocompletado desde CAT-2026-000030
        self.assertIsNone(den[6])  # Nombre_denunciante NULL
        self.assertIsNone(den[7])  # Contacto NULL
        self.assertEqual(den[12], "Emitida")

        # Aparece como pin en /api/incidencias con el color del departamento de la categoría (#A855F7)
        pins = self.client.get("/api/incidencias").get_json()
        pin2 = next(p for p in pins if p["id"] == "ACT-2026-000002")
        self.assertEqual(pin2["depto"], "Gerencia de Proyectos")
        self.assertEqual(pin2["color"], "#A855F7")
        self.assertEqual(pin2["conteos"]["denuncias"], 1)

        # Al abrir /actividad/ACT-2026-000002 se ven los 4 apartados (Denuncias, Incidencias, Órdenes, Auditorías)
        html_act = self.client.get("/actividad/ACT-2026-000002").get_data(as_text=True)
        self.assertIn("DEN-2026-000002", html_act)
        self.assertIn("Órdenes de trabajo", html_act)
        self.assertIn("Auditorías", html_act)

        # Actualizar estado en Actividad sincroniza también Denuncias con el mismo id_actividad
        r_est = self.client.post("/actividad/ACT-2026-000002/estado", data={"estado": "En proceso"})
        self.assertEqual(r_est.status_code, 302)
        self.assertEqual(self.estado_bd["actividades"][-1][2], "En proceso")
        self.assertEqual(self.estado_bd["denuncias"][-1][12], "En proceso")

        # Un empleado de otro departamento no puede ver ACT-2026-000002 (Gerencia de Proyectos)
        self.client.get("/salir")
        self._login("empleado", "valeria.herrera")  # Obras Públicas
        self.assertEqual(self.client.get("/actividad/ACT-2026-000001").status_code, 200)
        self.assertEqual(self.client.get("/actividad/ACT-2026-000002").status_code, 403)

    def test_asignar_visita_y_asignar_ruta_protocolo(self):
        self.assertEqual(self._login("admin", "carlos.mendoza").status_code, 302)

        # /rutas muestra las 2 opciones: Asignar visita y Asignar ruta
        html_hub = self.client.get("/rutas").get_data(as_text=True)
        self.assertIn("/rutas/visitas", html_hub)
        self.assertIn("/rutas/protocolo", html_hub)

        # /rutas/visitas muestra DEN-2026-000001 en estado Emitida
        html_vis = self.client.get("/rutas/visitas").get_data(as_text=True)
        self.assertIn("DEN-2026-000001", html_vis)

        # Selección de inspector solo lista usuarios con rol Inspector
        html_insp = self.client.get("/rutas/visitas/DEN-2026-000001/inspectores").get_data(as_text=True)
        self.assertIn("Mateo Vargas", html_insp)
        self.assertNotIn("Valeria Herrera", html_insp)

        # Visita: rechaza instrucciones vacías y fecha pasada
        ayer = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
        r_mal = self.client.post("/rutas/visitas/DEN-2026-000001/asignar/USR-2026-000008", data={
            "instrucciones": "   ",
            "fecha_programada": ayer,
        })
        self.assertEqual(r_mal.status_code, 200)
        txt_mal = r_mal.get_data(as_text=True)
        self.assertIn("instrucciones no pueden estar vacías", txt_mal)
        self.assertIn("no puede ser una fecha u hora pasada", txt_mal)

        # Visita válida -> crea RUT-2026-000001 (DENUNCIA) y actualiza Denuncias y Actividad a 'Asignada'
        manana = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
        r_ok = self.client.post("/rutas/visitas/DEN-2026-000001/asignar/USR-2026-000008", data={
            "instrucciones": "Verificar profundidad del bache y tomar fotos",
            "fecha_programada": manana,
        }, follow_redirects=False)
        self.assertEqual(r_ok.status_code, 302)
        rut1 = self.estado_bd["rutas_bd"][-1]
        self.assertEqual(rut1[0], "RUT-2026-000001")
        self.assertEqual(rut1[1], "USR-2026-000008")
        self.assertEqual(rut1[2], "USR-2026-000001")
        self.assertEqual(rut1[3], "DENUNCIA")
        self.assertEqual(rut1[4], "DEN-2026-000001")
        self.assertEqual(rut1[5], "ZON-2026-000007")
        self.assertEqual(rut1[11], "Asignada")
        self.assertEqual(self.estado_bd["denuncias"][0][12], "Asignada")
        self.assertEqual(self.estado_bd["actividades"][0][2], "Asignada")

        # Ya no aparece DEN-2026-000001 en la tabla de /rutas/visitas (solo muestra Emitida)
        self.assertIn("0 de 0 emitidas", self.client.get("/rutas/visitas").get_data(as_text=True))

        # Protocolo: rechaza sin zona o fecha pasada
        r_pmal = self.client.post("/rutas/protocolo/asignar/USR-2026-000009", data={
            "id_zona": "",
            "fecha_programada": ayer,
        })
        self.assertEqual(r_pmal.status_code, 200)
        self.assertIn("Seleccione una zona válida", r_pmal.get_data(as_text=True))

        # Protocolo válido -> crea RUT-2026-000002 (PROTOCOLO) con id_denuncia=None y sin alterar denuncias/actividades
        r_pok = self.client.post("/rutas/protocolo/asignar/USR-2026-000009", data={
            "id_zona": "ZON-2026-000001",
            "fecha_programada": manana,
            "instrucciones": "Recorrido preventivo zona Centro",
        }, follow_redirects=False)
        self.assertEqual(r_pok.status_code, 302)
        rut2 = self.estado_bd["rutas_bd"][-1]
        self.assertEqual(rut2[0], "RUT-2026-000002")
        self.assertEqual(rut2[1], "USR-2026-000009")
        self.assertEqual(rut2[3], "PROTOCOLO")
        self.assertIsNone(rut2[4])
        self.assertEqual(rut2[5], "ZON-2026-000001")
        self.assertEqual(rut2[11], "Asignada")

        # Bloqueo para roles no admin
        self.client.get("/salir")
        self._login("inspector", "mateo.vargas")
        self.assertEqual(self.client.get("/rutas/visitas").status_code, 403)
        self.assertEqual(self.client.get("/rutas/protocolo").status_code, 403)


if __name__ == "__main__":
    unittest.main()
