"""
Pruebas de autenticación contra SQL Server (simulando las filas exactas de Correcciones.sql)
y validación estricta de roles por cada apartado de SIIMU.
"""

from contextlib import contextmanager
from datetime import datetime, timedelta
from decimal import Decimal
import io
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
    "DEP-2026-000001": "#F88331",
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
        "incidencias_fotos": [],
        "ordenes": [],
        "materiales_usados": [],
        "inventario": [
            ("INV-2026-000001", "Cemento Portland gris", Decimal("50.00"), "KG"),
            ("INV-2026-000002", "Mezcla asfáltica en frío", Decimal("1.00"), "M3"),
        ],
        "respuesta_viejo": [
            ("RPV-2026-000001", "DEP-2026-000001", Decimal("246.50")),
            ("RPV-2026-000002", "DEP-2026-000002", Decimal("512.25")),
            ("RPV-2026-000003", "DEP-2026-000003", Decimal("894.75")),
            ("RPV-2026-000004", "DEP-2026-000004", Decimal("198.00")),
            ("RPV-2026-000005", "DEP-2026-000005", Decimal("1128.40")),
            ("RPV-2026-000006", "DEP-2026-000006", Decimal("675.80")),
        ],
        "auditorias": [],
        "auditorias_fotos": [],
        "rutas_bd": [],
        "rutas_completas": [],
        "rutas_completas_fotos": [],
        "registro_rio_ulua": [],
        "ahorro_config": [
            ("ARP-2026-000001", 2026, Decimal("3000000.00"), Decimal("600000.00"),
             Decimal("40.00"), Decimal("72000.00"), datetime(2026, 12, 1, 9, 0)),
        ],
        "ahorro_movimientos": [
            ("ARM-2026-000001", "ARP-2026-000001", "Ajuste salarios y combustibles",
             Decimal("15400.00"), Decimal("0.00"), datetime(2026, 12, 2, 10, 0)),
            ("ARM-2026-000002", "ARP-2026-000001", "Reprocesos adicionales registrados",
             Decimal("0.00"), Decimal("24000.00"), datetime(2026, 12, 3, 11, 0)),
        ],
    }


class CursorFalso:
    def __init__(self, estado):
        self.estado = estado
        self._resultados = []
        self.rowcount = 0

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
        # Quitar update incidencias duplicado viejo: manejado arriba con estado real
        elif "update dbo.orden_trabajo set estado = ? where id_actividad = ?" in q:
            est, aid = params
            self.estado["ordenes"] = [
                o[:7] + (est,) if o[1] == aid else o
                for o in self.estado["ordenes"]
            ]
            self._resultados = []
        elif "update dbo.auditorias set estado = ? where id_actividad = ?" in q:
            self._resultados = []
        elif "update dbo.asignar_rutas set estado = ?" in q:
            self._resultados = []
        elif "dn.nombre_denunciante" in q and "from dbo.denuncias as dn" in q and "outer apply" in q:
            cats = {c[0]: c for c in self.estado["categorias"]}
            zonas_map = {z[0]: z[1] for z in self.estado["zonas"]}
            self._resultados = []
            for d in sorted(self.estado["denuncias"], key=lambda x: (x[1], x[0]), reverse=True):
                cat = cats[d[3]]
                rutas_d = [r for r in self.estado["rutas_bd"] if r[4] == d[0]]
                rt = rutas_d[-1] if rutas_d else None
                ui = usuarios_por_id.get(rt[1]) if rt else None
                insp_nom = f"{ui[2]} {ui[3]}" if ui else ""
                incs = [i for i in self.estado["incidencias"] if i[3] == d[2]]
                auds_t = [a for a in self.estado["auditorias"] if a[2] == d[2] and (a[4] or "").lower() == "terminado"]
                self._resultados.append((
                    d[0], d[1], d[2], d[6], d[7], cat[1], cat[2],
                    DEPARTAMENTOS_SQL[d[5]], COLORES_DEPTO_SQL[d[5]],
                    zonas_map.get(d[4]), d[8], d[9], d[10], d[11], d[12],
                    rt[10] if rt else None, insp_nom,
                    incs[-1][12] if incs else None,
                    auds_t[-1][1] if auds_t else None,
                ))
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
        elif "select ar.id_denuncia, ar.id_inspector from dbo.asignar_rutas as ar" in q:
            aid = params[0]
            dens_act = {d[0] for d in self.estado["denuncias"] if d[2] == aid}
            self._resultados = [
                (r[4], r[1])
                for r in sorted(self.estado["rutas_bd"], key=lambda x: (x[10], x[0]), reverse=True)
                if r[4] in dens_act
            ]
        elif "select top 1 id_inspector from dbo.asignar_rutas where id_denuncia = ?" in q:
            did = params[0]
            coinc = [
                r for r in sorted(self.estado["rutas_bd"], key=lambda x: (x[10], x[0]), reverse=True)
                if r[4] == did
            ]
            self._resultados = [(coinc[0][1],)] if coinc else []
        elif "select id, id_actividad from dbo.denuncias where id = ?" in q:
            did = params[0]
            d = next((x for x in self.estado["denuncias"] if x[0] == did), None)
            self._resultados = [(d[0], d[2])] if d else []
        elif "update dbo.denuncias set id_categoria = ?" in q:
            cat_id, zid, dep_id, nom, con, lat, lng, ref, desc, did = params
            self.estado["denuncias"] = [
                (d[0], d[1], d[2], cat_id, zid, dep_id, nom, con, lat, lng, ref, desc, d[12]) if d[0] == did else d
                for d in self.estado["denuncias"]
            ]
            self._resultados = []
        elif "update dbo.asignar_rutas set id_zona = ?" in q:
            zid, lat, lng, did = params
            self.estado["rutas_bd"] = [
                (r[0], r[1], r[2], r[3], r[4], zid, lat, lng, r[8], r[9], r[10], r[11])
                if (r[4] == did and r[11] == "Asignada") else r
                for r in self.estado["rutas_bd"]
            ]
            self._resultados = []
        elif "from dbo.asignar_rutas as ar" in q and "where ar.id_inspector = ? and ar.estado = 'asignada'" in q:
            iid = params[0]
            zonas_map = {z[0]: z[1] for z in self.estado["zonas"]}
            self._resultados = [
                (r[0], r[3], zonas_map.get(r[5], ""), r[10])
                for r in sorted(self.estado["rutas_bd"], key=lambda x: (x[10], x[0]), reverse=True)
                if r[1] == iid and r[11] == "Asignada"
            ]
        elif "from dbo.asignar_rutas as ar" in q and "where ar.id_inspector = ? and ar.estado = ?" in q:
            iid, est = params
            zonas_map = {z[0]: z[1] for z in self.estado["zonas"]}
            dens = {d[0]: d for d in self.estado["denuncias"]}
            cats = {c[0]: c for c in self.estado["categorias"]}
            self._resultados = []
            for r in self.estado["rutas_bd"]:
                if r[1] == iid and r[11] == est:
                    dn = dens.get(r[4]) if r[4] else None
                    cat = cats.get(dn[3]) if dn else None
                    self._resultados.append((
                        r[0], r[3], r[1], r[4], r[5], zonas_map.get(r[5], "-"),
                        r[6], r[7], r[8], r[9], r[10], r[11],
                        dn[2] if dn else None,
                        cat[1] if cat else None,
                        DEPARTAMENTOS_SQL.get(dn[5]) if dn else None,
                        dn[11] if dn else None,
                    ))
        elif "from dbo.asignar_rutas as ar" in q and "where ar.id = ?" in q:
            rid = params[0]
            zonas_map = {z[0]: z[1] for z in self.estado["zonas"]}
            r = next((x for x in self.estado["rutas_bd"] if x[0] == rid), None)
            self._resultados = [
                (r[0], r[3], r[1], r[2], r[4], r[5], zonas_map.get(r[5], "-"), r[6], r[7], r[8], r[9], r[10], r[11])
            ] if r else []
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
        elif "datediff(minute, a.fecha_creacion, au.fecha_fin)" in q:
            cats = {c[0]: c for c in self.estado["categorias"]}
            acum = {}
            for a in self.estado["actividades"]:
                if (a[2] or "").lower() != "terminado":
                    continue
                auds_t = [au for au in self.estado["auditorias"] if au[2] == a[0] and (au[4] or "").lower() == "terminado"]
                if not auds_t:
                    continue
                fecha_fin = max(au[1] for au in auds_t)
                incs = [i for i in self.estado["incidencias"] if i[3] == a[0]]
                dens = [d for d in self.estado["denuncias"] if d[2] == a[0]]
                dep = cats[incs[-1][5]][3] if incs else (cats[dens[-1][3]][3] if dens else None)
                if dep:
                    hrs = (fecha_fin - a[1]).total_seconds() / 3600.0
                    acum.setdefault(dep, []).append(hrs)
            self._resultados = [(dep, sum(vs) / len(vs), len(vs)) for dep, vs in acum.items()]
        elif "au.fecha_fin" in q and "from dbo.actividad as a" in q and "where lower(a.estado) = 'terminado'" in q:
            cats = {c[0]: c for c in self.estado["categorias"]}
            self._resultados = []
            for a in sorted(self.estado["actividades"], key=lambda x: (x[1], x[0]), reverse=True):
                if (a[2] or "").lower() != "terminado":
                    continue
                auds_t = [au for au in self.estado["auditorias"] if au[2] == a[0] and (au[4] or "").lower() == "terminado"]
                if not auds_t:
                    continue
                fecha_fin = max(au[1] for au in auds_t)
                incs = [i for i in self.estado["incidencias"] if i[3] == a[0]]
                dens = [d for d in self.estado["denuncias"] if d[2] == a[0]]
                dep = cats[incs[-1][5]][3] if incs else (cats[dens[-1][3]][3] if dens else None)
                if dep:
                    self._resultados.append((
                        a[0], a[1], fecha_fin, dep, DEPARTAMENTOS_SQL[dep], COLORES_DEPTO_SQL[dep]
                    ))
        elif "from dbo.respuesta_viejo as rv" in q:
            self._resultados = [
                (rv[0], rv[1], DEPARTAMENTOS_SQL[rv[1]], COLORES_DEPTO_SQL[rv[1]], rv[2])
                for rv in sorted(self.estado["respuesta_viejo"], key=lambda x: x[0])
            ]
        elif "select 1 from dbo.respuesta_viejo where id = ?" in q:
            rid = params[0]
            self._resultados = [(1,)] if any(rv[0] == rid for rv in self.estado["respuesta_viejo"]) else []
        elif "update dbo.respuesta_viejo set tiempo_respuesta_horas = ? where id = ?" in q:
            hrs, rid = params
            self.estado["respuesta_viejo"] = [
                (rv[0], rv[1], hrs) if rv[0] == rid else rv
                for rv in self.estado["respuesta_viejo"]
            ]
            self._resultados = []
        elif "from dbo.ahorro_reprocesos_config order by anio desc" in q:
            self._resultados = sorted(self.estado["ahorro_config"], key=lambda x: (x[1], x[0]), reverse=True)
        elif "select 1 from dbo.ahorro_reprocesos_config where id = ?" in q:
            cid = params[0]
            self._resultados = [(1,)] if any(c[0] == cid for c in self.estado["ahorro_config"]) else []
        elif "from dbo.ahorro_reprocesos_movimientos as m" in q and "where m.id = ?" in q:
            mid = params[0]
            cfgs = {c[0]: c for c in self.estado["ahorro_config"]}
            m = next((x for x in self.estado["ahorro_movimientos"] if x[0] == mid), None)
            self._resultados = [(m[0], m[1], cfgs[m[1]][1], m[2], m[3], m[4], m[5])] if m else []
        elif "from dbo.ahorro_reprocesos_movimientos as m" in q:
            cfgs = {c[0]: c for c in self.estado["ahorro_config"]}
            self._resultados = [
                (m[0], m[1], cfgs[m[1]][1], m[2], m[3], m[4], m[5])
                for m in sorted(self.estado["ahorro_movimientos"], key=lambda x: (x[5], x[0]), reverse=True)
            ]
        elif "select 1 from dbo.ahorro_reprocesos_movimientos where id = ?" in q:
            mid = params[0]
            self._resultados = [(1,)] if any(m[0] == mid for m in self.estado["ahorro_movimientos"]) else []
        elif "select id from dbo.ahorro_reprocesos_movimientos where id like ?" in q:
            pref = params[0].rstrip("%")
            self._resultados = [(m[0],) for m in self.estado["ahorro_movimientos"] if m[0].startswith(pref)]
        elif "insert into dbo.ahorro_reprocesos_movimientos" in q:
            self.estado["ahorro_movimientos"].append(tuple(params))
            self.rowcount = 1
            self._resultados = []
        elif "update dbo.ahorro_reprocesos_movimientos set" in q:
            cid, conc, gasto, perd, mid = params
            self.estado["ahorro_movimientos"] = [
                (m[0], cid, conc, gasto, perd, m[5]) if m[0] == mid else m
                for m in self.estado["ahorro_movimientos"]
            ]
            self.rowcount = 1
            self._resultados = []
        elif "delete from dbo.ahorro_reprocesos_movimientos where id = ?" in q:
            mid = params[0]
            antes = len(self.estado["ahorro_movimientos"])
            self.estado["ahorro_movimientos"] = [m for m in self.estado["ahorro_movimientos"] if m[0] != mid]
            self.rowcount = antes - len(self.estado["ahorro_movimientos"])
            self._resultados = []
        elif "from dbo.actividad as a" in q and "where a.id = ?" in q:
            aid = params[0]
            cats = {c[0]: c for c in self.estado["categorias"]}
            a = next((x for x in self.estado["actividades"] if x[0] == aid), None)
            if not a:
                self._resultados = []
            else:
                incs = [i for i in self.estado["incidencias"] if i[3] == aid]
                dens = [d for d in self.estado["denuncias"] if d[2] == aid]
                dep = cats[incs[-1][5]][3] if incs else (cats[dens[-1][3]][3] if dens else None)
                self._resultados = [(aid, dep)]
        elif "a.estado, d.id as depto_id" in q and "from dbo.actividad as a" in q:
            cats = {c[0]: c for c in self.estado["categorias"]}
            self._resultados = []
            for a in sorted(self.estado["actividades"], key=lambda x: (x[1], x[0]), reverse=True):
                incs = [i for i in self.estado["incidencias"] if i[3] == a[0]]
                dens = [d for d in self.estado["denuncias"] if d[2] == a[0]]
                if not incs and not dens:
                    continue
                cat = cats[incs[-1][5]] if incs else cats[dens[-1][3]]
                dep_id = cat[3]
                self._resultados.append((
                    a[0], a[1], a[2], dep_id, DEPARTAMENTOS_SQL[dep_id], COLORES_DEPTO_SQL[dep_id]
                ))
        elif "from dbo.actividad as a" in q and "outer apply" in q:
            cats = {c[0]: c for c in self.estado["categorias"]}
            zonas_map = {z[0]: z[1] for z in self.estado["zonas"]}
            self._resultados = []
            for a in sorted(self.estado["actividades"], key=lambda x: (x[1], x[0]), reverse=True):
                incs = [i for i in self.estado["incidencias"] if i[3] == a[0]]
                dens = [d for d in self.estado["denuncias"] if d[2] == a[0]]
                if not incs and not dens:
                    continue
                if incs:
                    i0 = incs[-1]
                    cat = cats[i0[5]]
                    lat, lng, zid, desc, ref = i0[7], i0[8], i0[6], i0[10] or "", i0[9] or ""
                    ui = usuarios_por_id.get(i0[1])
                    insp_nom = f"{ui[2]} {ui[3]}" if ui else ""
                else:
                    d0 = dens[-1]
                    cat = cats[d0[3]]
                    lat, lng, zid, desc, ref = d0[8], d0[9], d0[4], d0[11] or "", d0[10] or ""
                    insp_nom = ""
                dep_id = cat[3]
                ords = [o for o in self.estado["ordenes"] if o[1] == a[0]]
                auds = [au for au in self.estado["auditorias"] if au[2] == a[0]]
                self._resultados.append((
                    a[0], a[1], a[2], lat, lng,
                    cat[0], cat[1], cat[2], dep_id, DEPARTAMENTOS_SQL[dep_id], COLORES_DEPTO_SQL[dep_id],
                    zonas_map.get(zid, "Sin zona"), desc, ref, insp_nom,
                    len(dens), len(incs), len(ords), len(auds),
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
            aid = params[0]
            cats = {c[0]: c for c in self.estado["categorias"]}
            zonas_map = {z[0]: z[1] for z in self.estado["zonas"]}
            emrs = {e[0]: e[2] for e in self.estado["emergencias"]}
            self._resultados = []
            for i in self.estado["incidencias"]:
                if i[3] == aid:
                    cat = cats[i[5]]
                    dep_id = cat[3]
                    ui = usuarios_por_id.get(i[1])
                    insp_nom = f"{ui[2]} {ui[3]}" if ui else ""
                    self._resultados.append((
                        i[0], i[12], cat[1], cat[2], dep_id, DEPARTAMENTOS_SQL[dep_id], COLORES_DEPTO_SQL[dep_id],
                        zonas_map.get(i[6], "Sin zona"), insp_nom, emrs.get(i[2], "-"),
                        i[7], i[8], i[9], i[10], i[11],
                    ))
        elif "from dbo.incidencias as i" in q and "order by i.fecha desc, i.id desc" in q and "where " not in q:
            cats = {c[0]: c for c in self.estado["categorias"]}
            zonas_map = {z[0]: z[1] for z in self.estado["zonas"]}
            emrs = {e[0]: e[2] for e in self.estado["emergencias"]}
            self._resultados = []
            for i in sorted(self.estado["incidencias"], key=lambda x: (x[12], x[0]), reverse=True):
                cat = cats[i[5]]
                dep_id = cat[3]
                ui = usuarios_por_id.get(i[1])
                insp_nom = f"{ui[2]} {ui[3]}" if ui else ""
                self._resultados.append((
                    i[0], i[3], i[12], insp_nom, cat[1], cat[2],
                    DEPARTAMENTOS_SQL[dep_id], COLORES_DEPTO_SQL[dep_id],
                    zonas_map.get(i[6], "Sin zona"), emrs.get(i[2], None),
                    i[7], i[8], i[9], i[10], i[11],
                ))
        elif "select id_incidencia, ruta_archivo from dbo.incidencias_fotos order by id" in q:
            self._resultados = [(f[1], f[2]) for f in self.estado["incidencias_fotos"]]
        elif "from dbo.incidencias_fotos as f" in q and "where i.id_actividad = ?" in q:
            aid = params[0]
            incs = {i[0] for i in self.estado["incidencias"] if i[3] == aid}
            self._resultados = [(f[1], f[2]) for f in self.estado["incidencias_fotos"] if f[1] in incs]
        elif "from dbo.orden_trabajo as ot" in q and "outer apply" in q:
            cats = {c[0]: c for c in self.estado["categorias"]}
            cuas = {c[0]: c[1] for c in self.estado["cuadrillas"]}
            zonas_map = {z[0]: z[1] for z in self.estado["zonas"]}
            self._resultados = []
            for o in sorted(self.estado["ordenes"], key=lambda x: (x[2], x[0]), reverse=True):
                ue = usuarios_por_id.get(o[3])
                jefe_nom = f"{ue[2]} {ue[3]}" if ue else ""
                incs = [i for i in self.estado["incidencias"] if i[3] == o[1]]
                dens = [d for d in self.estado["denuncias"] if d[2] == o[1]]
                i0 = incs[-1] if incs else None
                d0 = dens[-1] if dens else None
                cat = cats[i0[5]] if i0 else (cats[d0[3]] if d0 else None)
                dep_id = cat[3] if cat else (ue[5] if ue else None)
                zid = i0[6] if i0 else (d0[4] if d0 else None)
                lat = i0[7] if i0 else (d0[8] if d0 else None)
                lng = i0[8] if i0 else (d0[9] if d0 else None)
                ref = (i0[9] if i0 else (d0[10] if d0 else "")) or ""
                prob = (i0[10] if i0 else (d0[11] if d0 else "")) or ""
                self._resultados.append((
                    o[0], o[1], o[2], jefe_nom, cuas[o[4]], o[5], o[6], o[7],
                    i0[0] if i0 else None,
                    cat[1] if cat else None,
                    cat[2] if cat else None,
                    DEPARTAMENTOS_SQL.get(dep_id, "Sin departamento"),
                    COLORES_DEPTO_SQL.get(dep_id, "#F88331"),
                    zonas_map.get(zid, "Sin zona"),
                    lat, lng, ref, prob,
                ))
        elif "from dbo.materiales_usados as mu" in q and "where " not in q and "order by mu.id" in q:
            invs = {iv[0]: iv for iv in self.estado["inventario"]}
            self._resultados = [
                (m[1], invs[m[2]][1], invs[m[2]][2], invs[m[2]][3], m[3])
                for m in self.estado["materiales_usados"]
            ]
        elif "from dbo.orden_trabajo as ot" in q and "where ot.id_actividad = ?" in q:
            aid = params[0]
            cuas = {c[0]: c[1] for c in self.estado["cuadrillas"]}
            self._resultados = []
            for o in self.estado["ordenes"]:
                if o[1] == aid:
                    ue = usuarios_por_id.get(o[3])
                    enc_nom = f"{ue[2]} {ue[3]}" if ue else ""
                    self._resultados.append((o[0], o[2], enc_nom, cuas[o[4]], o[5], o[6], o[7]))
        elif "from dbo.materiales_usados as mu" in q and "where ot.id_actividad = ?" in q:
            aid = params[0]
            ords = {o[0] for o in self.estado["ordenes"] if o[1] == aid}
            invs = {iv[0]: iv for iv in self.estado["inventario"]}
            self._resultados = [
                (m[0], m[1], invs[m[2]][1], invs[m[2]][2], invs[m[2]][3], m[3])
                for m in self.estado["materiales_usados"]
                if m[1] in ords
            ]
        elif "from dbo.materiales_usados as mu" in q and "where mu.id_orden in" in q:
            ords = set(params)
            invs = {iv[0]: iv for iv in self.estado["inventario"]}
            self._resultados = [
                (m[1], invs[m[2]][1], invs[m[2]][2], invs[m[2]][3], m[3])
                for m in self.estado["materiales_usados"]
                if m[1] in ords
            ]
        elif "from dbo.orden_trabajo as ot" in q and "where i.id_inspector = ? and ot.estado in ('en proceso', 'trabajando')" in q:
            iid = params[0]
            cuas = {c[0]: c[1] for c in self.estado["cuadrillas"]}
            self._resultados = []
            for o in self.estado["ordenes"]:
                if o[7] not in ("En proceso", "Trabajando"):
                    continue
                for i in self.estado["incidencias"]:
                    if i[3] == o[1] and i[1] == iid:
                        self._resultados.append((o[0], i[0], o[1], cuas[o[4]], o[2], o[7]))
        elif "from dbo.incidencias as i" in q and "where cat.id_departamento = ?" in q and "not exists" in q:
            dep_id = params[0]
            cats = {c[0]: c for c in self.estado["categorias"]}
            zonas_map = {z[0]: z[1] for z in self.estado["zonas"]}
            acts_con_orden = {o[1] for o in self.estado["ordenes"]}
            self._resultados = []
            for i in self.estado["incidencias"]:
                cat = cats[i[5]]
                if cat[3] == dep_id and i[3] not in acts_con_orden:
                    self._resultados.append((i[0], i[3], cat[1], zonas_map.get(i[6], "Sin zona"), i[12]))
        elif "from dbo.orden_trabajo as ot" in q and "where exists" in q:
            dep_id = params[0]
            cats = {c[0]: c for c in self.estado["categorias"]}
            cuas = {c[0]: c[1] for c in self.estado["cuadrillas"]}
            acts_depto = {i[3] for i in self.estado["incidencias"] if cats[i[5]][3] == dep_id}
            acts_depto |= {d[2] for d in self.estado["denuncias"] if cats[d[3]][3] == dep_id}
            self._resultados = []
            for o in self.estado["ordenes"]:
                if o[1] in acts_depto:
                    ue = usuarios_por_id.get(o[3])
                    enc_nom = f"{ue[2]} {ue[3]}" if ue else ""
                    self._resultados.append((o[0], o[1], o[2], enc_nom, cuas[o[4]], o[5], o[6], o[7]))
        elif "from dbo.inventario order by nombre" in q:
            self._resultados = sorted(self.estado["inventario"], key=lambda x: x[1])
        elif "select id, nombre, presentacion_cantidad, unidad_medida from dbo.inventario where id = ?" in q:
            ivid = params[0]
            iv = next((x for x in self.estado["inventario"] if x[0] == ivid), None)
            self._resultados = [iv] if iv else []
        elif "select 1 from dbo.inventario where lower(nombre) = ? and id <> ?" in q:
            nom, ivid = params
            self._resultados = [(1,)] if any(x[1].lower() == nom and x[0] != ivid for x in self.estado["inventario"]) else []
        elif "select 1 from dbo.inventario where lower(nombre) = ?" in q:
            nom = params[0]
            self._resultados = [(1,)] if any(x[1].lower() == nom for x in self.estado["inventario"]) else []
        elif "select id from dbo.inventario where id like ?" in q:
            pref = params[0].rstrip("%")
            self._resultados = [(x[0],) for x in self.estado["inventario"] if x[0].startswith(pref)]
        elif "select id from dbo.inventario where id = ?" in q:
            ivid = params[0]
            self._resultados = [(ivid,)] if any(x[0] == ivid for x in self.estado["inventario"]) else []
        elif "select 1 from dbo.inventario where id = ?" in q:
            ivid = params[0]
            self._resultados = [(1,)] if any(iv[0] == ivid for iv in self.estado["inventario"]) else []
        elif "insert into dbo.inventario" in q:
            self.estado["inventario"].append(tuple(params))
            self._resultados = []
        elif "update dbo.inventario set nombre = ?" in q:
            nom, pres, uni, ivid = params
            self.estado["inventario"] = [
                (ivid, nom, pres, uni) if x[0] == ivid else x
                for x in self.estado["inventario"]
            ]
            self._resultados = []
        elif "select id from dbo.orden_trabajo where id like ?" in q:
            pref = params[0].rstrip("%")
            self._resultados = [(o[0],) for o in self.estado["ordenes"] if o[0].startswith(pref)]
        elif "select id from dbo.materiales_usados where id like ?" in q:
            pref = params[0].rstrip("%")
            self._resultados = [(m[0],) for m in self.estado["materiales_usados"] if m[0].startswith(pref)]
        elif "insert into dbo.orden_trabajo" in q:
            self.estado["ordenes"].append(tuple(params))
            self._resultados = []
        elif "insert into dbo.materiales_usados" in q:
            self.estado["materiales_usados"].append(tuple(params))
            self._resultados = []
        elif "update dbo.incidencias set estado = ? where id_actividad = ?" in q:
            est, aid = params
            self.estado["incidencias"] = [
                i[:11] + (est, i[12]) if i[3] == aid else i
                for i in self.estado["incidencias"]
            ]
            self._resultados = []
        elif "select count(*) from dbo.orden_trabajo where id_actividad = ?" in q:
            aid = params[0]
            self._resultados = [(sum(1 for o in self.estado["ordenes"] if o[1] == aid),)]
        elif "select id from dbo.auditorias where id like ?" in q:
            pref = params[0].rstrip("%")
            self._resultados = [(a[0],) for a in self.estado["auditorias"] if a[0].startswith(pref)]
        elif "select id from dbo.auditorias_fotos where id like ?" in q:
            pref = params[0].rstrip("%")
            self._resultados = [(f[0],) for f in self.estado["auditorias_fotos"] if f[0].startswith(pref)]
        elif "insert into dbo.auditorias (" in q:
            self.estado["auditorias"].append(tuple(params))
            self._resultados = []
        elif "insert into dbo.auditorias_fotos" in q:
            self.estado["auditorias_fotos"].append(tuple(params))
            self._resultados = []
        elif "from dbo.auditorias as au" in q and "outer apply" in q:
            acts = {a[0]: a for a in self.estado["actividades"]}
            cats = {c[0]: c for c in self.estado["categorias"]}
            cuas = {c[0]: c[1] for c in self.estado["cuadrillas"]}
            self._resultados = []
            for au in sorted(self.estado["auditorias"], key=lambda x: (x[1], x[0]), reverse=True):
                act = acts[au[2]]
                ui = usuarios_por_id.get(au[3])
                aud_nom = f"{ui[2]} {ui[3]}" if ui else ""
                incs = [i for i in self.estado["incidencias"] if i[3] == au[2]]
                dens = [d for d in self.estado["denuncias"] if d[2] == au[2]]
                ords = [o for o in self.estado["ordenes"] if o[1] == au[2]]
                i0 = incs[-1] if incs else None
                d0 = dens[-1] if dens else None
                o0 = ords[-1] if ords else None
                cat = cats[i0[5]] if i0 else (cats[d0[3]] if d0 else None)
                dep_id = cat[3] if cat else None
                self._resultados.append((
                    au[0], au[1], au[2], act[1], aud_nom, au[4], au[5],
                    i0[0] if i0 else None, i0[12] if i0 else None,
                    o0[0] if o0 else None, cuas[o0[4]] if o0 else None,
                    (o0[5] or o0[6]) if o0 else "",
                    DEPARTAMENTOS_SQL.get(dep_id, "Sin departamento"),
                    COLORES_DEPTO_SQL.get(dep_id, "#F88331"),
                ))
        elif "select i.id_actividad, f.ruta_archivo from dbo.incidencias_fotos as f" in q:
            incs_act = {i[0]: i[3] for i in self.estado["incidencias"]}
            self._resultados = [(incs_act[f[1]], f[2]) for f in self.estado["incidencias_fotos"] if f[1] in incs_act]
        elif "select id_auditoria, ruta_archivo from dbo.auditorias_fotos order by id" in q:
            self._resultados = [(f[1], f[2]) for f in self.estado["auditorias_fotos"]]
        elif "from dbo.auditorias_fotos as f" in q and "where au.id_actividad = ?" in q:
            aid = params[0]
            auds = {a[0] for a in self.estado["auditorias"] if a[2] == aid}
            self._resultados = [(f[1], f[2]) for f in self.estado["auditorias_fotos"] if f[1] in auds]
        elif "from dbo.auditorias as au" in q and "where au.id_actividad = ?" in q:
            aid = params[0]
            self._resultados = []
            for a in sorted(self.estado["auditorias"], key=lambda x: (x[1], x[0]), reverse=True):
                if a[2] == aid:
                    ui = usuarios_por_id.get(a[3])
                    insp_nom = f"{ui[2]} {ui[3]}" if ui else ""
                    self._resultados.append((a[0], a[1], insp_nom, a[4], a[5]))
        elif "from dbo.auditorias as au" in q and "where au.id_inspector = ?" in q:
            iid = params[0]
            self._resultados = [
                (a[0], a[2], a[1])
                for a in self.estado["auditorias"]
                if a[3] == iid and a[4] in ("Pendiente", "Asignada")
            ]
        elif "select id, id_inspector, tipo_ruta, estado from dbo.asignar_rutas where id = ?" in q:
            rid = params[0]
            r = next((x for x in self.estado["rutas_bd"] if x[0] == rid), None)
            self._resultados = [(r[0], r[1], r[3], r[11])] if r else []
        elif "select id, id_inspector, tipo_ruta, id_denuncia, estado from dbo.asignar_rutas where id = ?" in q:
            rid = params[0]
            r = next((x for x in self.estado["rutas_bd"] if x[0] == rid), None)
            self._resultados = [(r[0], r[1], r[3], r[4], r[11])] if r else []
        elif "select id_actividad, id_departamento, id_categoria, id_zona" in q and "from dbo.denuncias where id = ?" in q:
            did = params[0]
            d = next((x for x in self.estado["denuncias"] if x[0] == did), None)
            self._resultados = [(d[2], d[5], d[3], d[4], d[8], d[9], d[10], d[11])] if d else []
        elif "select 1 from dbo.emergencias where id = ?" in q:
            eid = params[0]
            self._resultados = [(1,)] if any(e[0] == eid for e in self.estado["emergencias"]) else []
        elif "select id from dbo.rutas_completas where id like ?" in q:
            pref = params[0].rstrip("%")
            self._resultados = [(x[0],) for x in self.estado["rutas_completas"] if x[0].startswith(pref)]
        elif "select id from dbo.rutas_completas_fotos where id like ?" in q:
            pref = params[0].rstrip("%")
            self._resultados = [(x[0],) for x in self.estado["rutas_completas_fotos"] if x[0].startswith(pref)]
        elif "select id from dbo.incidencias where id like ?" in q:
            pref = params[0].rstrip("%")
            self._resultados = [(x[0],) for x in self.estado["incidencias"] if x[0].startswith(pref)]
        elif "select id from dbo.incidencias_fotos where id like ?" in q:
            pref = params[0].rstrip("%")
            self._resultados = [(x[0],) for x in self.estado["incidencias_fotos"] if x[0].startswith(pref)]
        elif "insert into dbo.rutas_completas (" in q:
            self.estado["rutas_completas"].append(tuple(params))
            self._resultados = []
        elif "insert into dbo.rutas_completas_fotos" in q:
            self.estado["rutas_completas_fotos"].append(tuple(params))
            self._resultados = []
        elif "insert into dbo.incidencias (" in q:
            # params: inc_id, iid, emr_id, act, dep, cat, zon, lat, lng, ref, desc, ahora
            self.estado["incidencias"].append(
                (params[0], params[1], params[2], params[3], params[4], params[5], params[6],
                 params[7], params[8], params[9], params[10], "Visitado", params[11])
            )
            self._resultados = []
        elif "insert into dbo.incidencias_fotos" in q:
            self.estado["incidencias_fotos"].append(tuple(params))
            self._resultados = []
        elif "update dbo.asignar_rutas set estado = 'completado' where id = ?" in q:
            rid = params[0]
            self.estado["rutas_bd"] = [r[:-1] + ("Completado",) if r[0] == rid else r for r in self.estado["rutas_bd"]]
            self._resultados = []
        elif "update dbo.actividad set estado = 'visitado' where id = ?" in q:
            aid = params[0]
            self.estado["actividades"] = [(a[0], a[1], "Visitado") if a[0] == aid else a for a in self.estado["actividades"]]
            self._resultados = []
        elif "update dbo.denuncias set estado = 'visitado' where id_actividad = ?" in q:
            aid = params[0]
            self.estado["denuncias"] = [d[:-1] + ("Visitado",) if d[2] == aid else d for d in self.estado["denuncias"]]
            self._resultados = []
        elif "from dbo.rutas_completas as rc" in q and "where rc.id_inspector = ?" in q:
            iid = params[0]
            self._resultados = [
                (rc[0], rc[1], rc[3], rc[4], rc[5], rc[6])
                for rc in self.estado["rutas_completas"]
                if rc[2] == iid
            ]
        elif "from dbo.rutas_completas_fotos as f" in q and "where rc.id_inspector = ?" in q:
            iid = params[0]
            rcs = {rc[0] for rc in self.estado["rutas_completas"] if rc[2] == iid}
            self._resultados = [(f[1], f[2]) for f in self.estado["rutas_completas_fotos"] if f[1] in rcs]
        elif "from dbo.incidencias as i" in q and "where i.id_inspector = ?" in q:
            iid = params[0]
            self._resultados = [
                (i[0], i[3], i[10], i[12])
                for i in self.estado["incidencias"]
                if i[1] == iid
            ]
        elif "from dbo.incidencias_fotos as f" in q and "where i.id_inspector = ?" in q:
            iid = params[0]
            incs = {i[0] for i in self.estado["incidencias"] if i[1] == iid}
            self._resultados = [(f[1], f[2]) for f in self.estado["incidencias_fotos"] if f[1] in incs]
        elif "from dbo.incidencias as i" in q and "where i.id_emergencia is not null" in q:
            emrs = {e[0]: e for e in self.estado["emergencias"]}
            cats = {c[0]: c for c in self.estado["categorias"]}
            zonas_map = {z[0]: z[1] for z in self.estado["zonas"]}
            self._resultados = []
            for i in sorted(self.estado["incidencias"], key=lambda x: (x[12], x[0]), reverse=True):
                if not i[2] or i[2] not in emrs:
                    continue
                em = emrs[i[2]]
                cat = cats[i[5]]
                ui = usuarios_por_id.get(i[1])
                insp_nom = f"{ui[2]} {ui[3]}" if ui else ""
                fotos_i = [f[2] for f in sorted(self.estado["incidencias_fotos"], key=lambda x: x[0]) if f[1] == i[0]]
                self._resultados.append((
                    i[0], i[12], i[3], i[2], em[1], em[2], em[5],
                    zonas_map.get(i[6]) or em[5],
                    cat[1], DEPARTAMENTOS_SQL[i[4]], COLORES_DEPTO_SQL[i[4]],
                    insp_nom, i[11], i[9], i[7], i[8], i[10],
                    fotos_i[0] if fotos_i else None,
                ))
        elif "from dbo.registro_rio_ulua as r " in q and "order by r.fecha_registro asc" in q:
            emrs = {e[0]: e for e in self.estado["emergencias"]}
            self._resultados = []
            for ru in sorted(self.estado["registro_rio_ulua"], key=lambda x: (x[3], x[0])):
                em = emrs.get(ru[1])
                if not em:
                    continue
                ui = usuarios_por_id.get(ru[2])
                insp_nom = f"{ui[2]} {ui[3]}" if ui else ""
                self._resultados.append((
                    ru[0], ru[1], em[1], em[2], em[5], insp_nom, ru[3], ru[4], ru[5]
                ))
        elif "from dbo.maquinarias_desplegadas as md" in q and "order by md.id_emergencia" in q:
            maqs = {m[0]: m for m in self.estado["maquinarias"]}
            self._resultados = [
                (d[1], maqs[d[2]][1], d[3])
                for d in sorted(self.estado["despliegues"], key=lambda x: (x[1], maqs[x[2]][1]))
            ]
        elif "from dbo.registro_rio_ulua as ru" in q:
            emrs = {e[0]: e[2] for e in self.estado["emergencias"]}
            self._resultados = []
            for ru in sorted(self.estado["registro_rio_ulua"], key=lambda x: (x[3], x[0]), reverse=True):
                ui = usuarios_por_id.get(ru[2])
                insp_nom = f"{ui[2]} {ui[3]}" if ui else ""
                self._resultados.append((
                    ru[0], ru[1], emrs.get(ru[1], ""), ru[2], insp_nom, ru[3], ru[4], ru[5]
                ))
        elif "select id from dbo.registro_rio_ulua where id like ?" in q:
            pref = params[0].rstrip("%")
            self._resultados = [(ru[0],) for ru in self.estado["registro_rio_ulua"] if ru[0].startswith(pref)]
        elif "insert into dbo.registro_rio_ulua" in q:
            self.estado["registro_rio_ulua"].append(tuple(params))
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
        elif "select id, fecha_inicio from dbo.emergencias where id = ?" in q:
            eid = params[0]
            e = next((x for x in self.estado["emergencias"] if x[0] == eid), None)
            self._resultados = [(e[0], e[3])] if e else []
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
        # Limpiar cualquier foto temporal creada durante las pruebas
        for col in ("rutas_completas_fotos", "incidencias_fotos", "auditorias_fotos"):
            for fila in self.estado_bd.get(col, []):
                ruta_arch = fila[2]
                destino = os.path.join(siimu_app.app.static_folder, ruta_arch)
                if os.path.isfile(destino):
                    os.remove(destino)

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

        # Sembrar una ruta SQL asignada a Mateo Vargas (USR-2026-000008)
        self.estado_bd["rutas_bd"].append((
            "RUT-2026-000001", "USR-2026-000008", "USR-2026-000001", "PROTOCOLO",
            None, "ZON-2026-000001", None, None, "Recorrido Centro",
            datetime(2026, 12, 6, 9, 0), datetime(2026, 12, 5, 9, 0), "Asignada",
        ))

        # Exitoso en portal inspector
        resp = self._login("inspector", "mateo.vargas")
        self.assertEqual(resp.status_code, 302)

        # Permitidos y navbar con bienvenida + burbuja de notificación
        html_mapa_insp = self.client.get("/mapa").get_data(as_text=True)
        self.assertIn("Bienvenido, Mateo Vargas", html_mapa_insp)
        self.assertIn("Inspector", html_mapa_insp)
        self.assertIn("Se asignó la ruta: RUT-2026-000001", html_mapa_insp)
        for ruta in ("/mapa", "/inspector/nueva", "/inspector/rutas", "/inspector/rutas/terminadas", "/inspector/ruta/RUT-2026-000001/visita"):
            self.assertEqual(self.client.get(ruta).status_code, 200, ruta)

        # Bloqueados: admin y empleado
        for ruta in ("/dashboards", "/reportes/1", "/rutas", "/peticiones", "/incidencia/001", "/admin/procesos", "/admin/procesos/usuarios", "/empleado/registros"):
            self.assertEqual(self.client.get(ruta).status_code, 403, ruta)

        # Otro inspector (Camila, USR-2026-000009) no puede inspeccionar ruta de Mateo (RUT-2026-000001)
        self.client.get("/salir")
        self.assertEqual(self._login("inspector", "camila.flores").status_code, 302)
        self.assertEqual(self.client.get("/inspector/ruta/RUT-2026-000001/visita").status_code, 403)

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

        # El ciudadano SÍ puede ver todos los reportes de cualquier pin en modo solo lectura (sin editar nada)
        r_act = self.client.get("/actividad/ACT-2026-000001")
        self.assertEqual(r_act.status_code, 200)
        html_act = r_act.get_data(as_text=True)
        self.assertIn("DEN-2026-000001", html_act)
        self.assertIn("<h3>Incidencias</h3>", html_act)
        self.assertIn("<h3>Órdenes de trabajo</h3>", html_act)
        self.assertIn("<h3>Auditorías</h3>", html_act)
        self.assertNotIn("Actualizar estado", html_act)
        self.assertNotIn("Crear orden de trabajo", html_act)
        self.assertNotIn("Realizar auditoría", html_act)
        self.assertNotIn("/editar", html_act)

        # Bloqueado en cualquier apartado interno o acción de edición
        self.assertEqual(self.client.post("/actividad/ACT-2026-000001/estado", data={"estado": "Terminado"}).status_code, 403)
        for ruta in ("/dashboards", "/reportes/1", "/rutas", "/peticiones", "/admin/procesos", "/admin/procesos/usuarios", "/inspector/nueva", "/inspector/denuncia/DEN-2026-000001/editar", "/empleado/registros"):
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

        # Crear con fecha_inicio automática del servidor y fecha_fin vacía (NULL) -> EMR-2026-000001
        r_ok = self.client.post("/admin/procesos/emergencias", data={
            "tipo": "RIO_ULUA",
            "nombre_evento": "Crecida histórica Ulúa",
            "fecha_inicio": "2020-01-01T00:00",  # debe ignorarse; se toma fecha actual del servidor
            "fecha_fin": "",
            "zona_vulnerable_afectada": "Quebrada Seca",
        })
        self.assertEqual(r_ok.status_code, 302)
        emr = self.estado_bd["emergencias"][-1]
        self.assertEqual(emr[0], "EMR-2026-000001")
        self.assertEqual(emr[1], "RIO_ULUA")
        self.assertEqual(emr[3].year, datetime.now().year)  # fecha_inicio automática (no 2020)
        self.assertIsNone(emr[4])  # fecha_fin NULL
        self.assertEqual(emr[5], "Quebrada Seca")

        # Editar: rechaza fecha_fin anterior a fecha_inicio y acepta fecha_fin posterior conservando fecha_inicio original
        fecha_ini_orig = emr[3]
        r_fin_mal = self.client.post("/admin/procesos/emergencias/EMR-2026-000001/editar", data={
            "tipo": "RIO_ULUA",
            "nombre_evento": "Crecida histórica Ulúa",
            "fecha_fin": (fecha_ini_orig - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M"),
            "zona_vulnerable_afectada": "Quebrada Seca",
        })
        self.assertEqual(r_fin_mal.status_code, 200)
        self.assertIn("no puede ser anterior", r_fin_mal.get_data(as_text=True))

        r_edit = self.client.post("/admin/procesos/emergencias/EMR-2026-000001/editar", data={
            "tipo": "RIO_ULUA",
            "nombre_evento": "Crecida histórica Ulúa",
            "fecha_fin": (fecha_ini_orig + timedelta(hours=4)).strftime("%Y-%m-%dT%H:%M"),
            "zona_vulnerable_afectada": "Quebrada Seca",
        })
        self.assertEqual(r_edit.status_code, 302)
        self.assertEqual(self.estado_bd["emergencias"][-1][3], fecha_ini_orig)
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

        # En /peticiones/nueva la fecha es automática (solo lectura, no editable)
        html_pet_new = self.client.get("/peticiones/nueva").get_data(as_text=True)
        self.assertIn('id="fecha_vista"', html_pet_new)
        self.assertIn("readonly disabled", html_pet_new)
        self.assertNotIn('type="datetime-local"', html_pet_new)

        # Crea denuncia válida con nombre y contacto NULL, sin enviar id_departamento (se autocompleta)
        # e incluso si se intenta inyectar una fecha pasada en el POST, se guarda la hora exacta actual del servidor
        ayer = (datetime.now() - timedelta(days=5)).strftime("%Y-%m-%dT%H:%M")
        antes_crear = datetime.now() - timedelta(seconds=2)
        r_ok = self.client.post("/peticiones/nueva", data={
            "fecha": ayer,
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
        self.assertGreaterEqual(self.estado_bd["actividades"][-1][1], antes_crear)
        den = self.estado_bd["denuncias"][-1]
        self.assertEqual(den[0], "DEN-2026-000002")
        self.assertEqual(den[1], self.estado_bd["actividades"][-1][1])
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

    def test_inspector_protocolo_denuncia_fotos_y_notificaciones(self):
        # 1. Admin crea una emergencia y asigna 1 ruta DENUNCIA y 1 ruta PROTOCOLO a Mateo Vargas (USR-2026-000008)
        self.assertEqual(self._login("admin", "carlos.mendoza").status_code, 302)
        self.client.post("/admin/procesos/emergencias", data={
            "tipo": "COMUN", "nombre_evento": "Tormenta tropical norte",
            "fecha_inicio": "2026-06-01T08:00", "fecha_fin": "", "zona_vulnerable_afectada": "Bendeck",
        })
        manana = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
        self.client.post("/rutas/visitas/DEN-2026-000001/asignar/USR-2026-000008", data={
            "instrucciones": "Evaluar bache reportado", "fecha_programada": manana,
        })
        self.client.post("/rutas/protocolo/asignar/USR-2026-000008", data={
            "id_zona": "ZON-2026-000001", "fecha_programada": manana, "instrucciones": "Supervisar zona Centro",
        })

        # 2. Inspector inicia sesión y ve ambas rutas en notificaciones y en pendientes
        self.client.get("/salir")
        self.assertEqual(self._login("inspector", "mateo.vargas").status_code, 302)
        html_pend = self.client.get("/inspector/rutas").get_data(as_text=True)
        self.assertIn("Se asignó la ruta: RUT-2026-000001", html_pend)
        self.assertIn("Se asignó la ruta: RUT-2026-000002", html_pend)
        self.assertIn("Inspeccionar", html_pend)

        # 3. Completar ruta PROTOCOLO (RUT-2026-000002) con 2 fotos -> RCP-2026-000001 + RCF-2026-000001/000002
        r_prot = self.client.post(
            "/inspector/ruta/RUT-2026-000002/visita",
            data={
                "lat": "15.401900",
                "lng": "-87.795800",
                "descripcion": "Recorrido completo sin novedades graves",
                "fotos": [
                    (io.BytesIO(b"fake-jpg-1"), "evidencia1.jpg"),
                    (io.BytesIO(b"fake-jpg-2"), "evidencia2.png"),
                ],
            },
            content_type="multipart/form-data",
            follow_redirects=False,
        )
        self.assertEqual(r_prot.status_code, 302)
        self.assertEqual(self.estado_bd["rutas_completas"][-1][0], "RCP-2026-000001")
        self.assertEqual(len(self.estado_bd["rutas_completas_fotos"]), 2)
        self.assertEqual(self.estado_bd["rutas_completas_fotos"][0][0], "RCF-2026-000001")
        self.assertEqual(self.estado_bd["rutas_completas_fotos"][1][0], "RCF-2026-000002")
        self.assertEqual(self.estado_bd["rutas_bd"][1][11], "Completado")

        # 4. Completar ruta DENUNCIA (RUT-2026-000001) marcando emergencia=Sí, heredando referencia/descripción y subiendo 2 fotos
        html_den_form = self.client.get("/inspector/ruta/RUT-2026-000001/visita").get_data(as_text=True)
        self.assertIn("Obras Públicas", html_den_form)
        self.assertIn("Bache", html_den_form)
        self.assertIn("Bendeck", html_den_form)

        # Si marca es_emergencia=si sin elegir emergencia, rechaza
        r_emr_mal = self.client.post("/inspector/ruta/RUT-2026-000001/visita", data={
            "es_emergencia": "si", "id_emergencia": "", "referencia": "", "descripcion": "",
        })
        self.assertEqual(r_emr_mal.status_code, 200)
        self.assertIn("busque y elija el nombre de la emergencia", r_emr_mal.get_data(as_text=True))

        # Envío válido heredando referencia y descripción de DEN-2026-000001 + 2 fotos -> INC-2026-000001 + IFT-2026-000001/000002
        r_den = self.client.post(
            "/inspector/ruta/RUT-2026-000001/visita",
            data={
                "es_emergencia": "si",
                "id_emergencia": "EMR-2026-000001",
                "referencia": "",
                "descripcion": "",
                "fotos": [
                    (io.BytesIO(b"fake-inc-1"), "bache1.jpg"),
                    (io.BytesIO(b"fake-inc-2"), "bache2.png"),
                ],
            },
            content_type="multipart/form-data",
            follow_redirects=False,
        )
        self.assertEqual(r_den.status_code, 302)
        inc = self.estado_bd["incidencias"][-1]
        self.assertEqual(inc[0], "INC-2026-000001")
        self.assertEqual(inc[2], "EMR-2026-000001")
        self.assertEqual(inc[3], "ACT-2026-000001")
        self.assertEqual(inc[9], "Frente al parque")  # heredado de Denuncia
        self.assertEqual(inc[10], "Bache profundo en calle principal")  # heredado de Denuncia
        self.assertEqual(len(self.estado_bd["incidencias_fotos"]), 2)
        self.assertEqual(self.estado_bd["incidencias_fotos"][0][0], "IFT-2026-000001")
        self.assertEqual(self.estado_bd["incidencias_fotos"][1][0], "IFT-2026-000002")
        self.assertEqual(self.estado_bd["rutas_bd"][0][11], "Completado")
        self.assertEqual(self.estado_bd["actividades"][0][2], "Visitado")
        self.assertEqual(self.estado_bd["denuncias"][0][12], "Visitado")

        # 5. Ambas rutas aparecen ahora en Rutas terminadas con sus reportes y fotos, y 0 notificaciones pendientes
        html_term = self.client.get("/inspector/rutas/terminadas").get_data(as_text=True)
        self.assertIn("RCP-2026-000001", html_term)
        self.assertIn("INC-2026-000001", html_term)
        self.assertIn("No tiene rutas, auditorías ni seguimientos pendientes.", html_term)

    def test_inspector_nueva_incidencia_directa_y_filtros_en_todos_los_mapas(self):
        # 1. Inspector crea una incidencia directa (sin denuncia) desde el botón +
        self.assertEqual(self._login("inspector", "mateo.vargas").status_code, 302)
        html_new = self.client.get("/inspector/nueva").get_data(as_text=True)
        self.assertIn("INC-2026-000XXX", html_new)
        self.assertIn("Bache", html_new)

        # Rechaza referencia/descripción vacías
        r_mal = self.client.post("/inspector/nueva", data={
            "es_emergencia": "no",
            "id_categoria": "CAT-2026-000011",
            "id_zona": "ZON-2026-000001",
            "lat": "15.401900",
            "lng": "-87.795800",
            "referencia": "",
            "descripcion": "",
        })
        self.assertEqual(r_mal.status_code, 200)
        txt = r_mal.get_data(as_text=True)
        self.assertIn("referencia del lugar", txt)
        self.assertIn("descripción de la incidencia", txt)

        # Crea incidencia directa con 2 fotos -> ACT-2026-000002, INC-2026-000001, IFT-2026-000001/000002
        r_ok = self.client.post(
            "/inspector/nueva",
            data={
                "es_emergencia": "no",
                "id_categoria": "CAT-2026-000030",  # Gerencia de Proyectos (DEP-2026-000006, #A855F7)
                "id_zona": "ZON-2026-000002",
                "lat": "15.408800",
                "lng": "-87.791100",
                "referencia": "Cruce hacia Quebrada Seca",
                "descripcion": "Solicitud de proyecto de pavimentación detectada en campo",
                "fotos": [
                    (io.BytesIO(b"img-direct-1"), "campo1.jpg"),
                    (io.BytesIO(b"img-direct-2"), "campo2.png"),
                ],
            },
            content_type="multipart/form-data",
            follow_redirects=False,
        )
        self.assertEqual(r_ok.status_code, 302)
        self.assertEqual(self.estado_bd["actividades"][-1][0], "ACT-2026-000002")
        inc = self.estado_bd["incidencias"][-1]
        self.assertEqual(inc[0], "INC-2026-000001")
        self.assertEqual(inc[1], "USR-2026-000008")
        self.assertIsNone(inc[2])  # es_emergencia = no
        self.assertEqual(inc[3], "ACT-2026-000002")
        self.assertEqual(inc[4], "DEP-2026-000006")  # resuelto automáticamente desde CAT-2026-000030
        self.assertEqual(len(self.estado_bd["incidencias_fotos"]), 2)

        # Aparece como pin en el mapa con color de Gerencia de Proyectos (#A855F7)
        pins = self.client.get("/api/incidencias").get_json()
        pin_nuevo = next(p for p in pins if p["id"] == "ACT-2026-000002")
        self.assertEqual(pin_nuevo["color"], "#A855F7")
        self.assertEqual(pin_nuevo["conteos"]["incidencias"], 1)
        self.assertEqual(pin_nuevo["conteos"]["denuncias"], 0)

        # 2. Verificar filtros en la esquina superior izquierda en TODOS los mapas (admin, inspector, empleado, ciudadano)
        for rol, usr in (("inspector", "mateo.vargas"), ("admin", "carlos.mendoza"), ("empleado", "valeria.herrera")):
            self.client.get("/salir")
            self._login(rol, usr)
            html_m = self.client.get("/mapa").get_data(as_text=True)
            self.assertIn("abrir-filtros", html_m, rol)
            self.assertIn("f-categoria", html_m, rol)
            self.assertIn("f-desde", html_m, rol)
            self.assertIn("f-hasta", html_m, rol)
            if rol != "empleado":
                self.assertIn("f-depto", html_m, rol)

        self.client.get("/salir")
        self.client.get("/login/ciudadano")
        html_c = self.client.get("/mapa").get_data(as_text=True)
        for fid in ("abrir-filtros", "f-categoria", "f-depto", "f-desde", "f-hasta", "lista-f-zonas", "btn-logout"):
            self.assertIn(fid, html_c)

    def test_empleado_orden_trabajo_materiales_notificaciones_y_sin_denuncia_vacia(self):
        # 1. Inspector (Mateo Vargas) crea una incidencia directa (sin denuncia) en Obras Públicas (CAT-2026-000011)
        self.assertEqual(self._login("inspector", "mateo.vargas").status_code, 302)
        r_inc = self.client.post("/inspector/nueva", data={
            "es_emergencia": "no",
            "id_categoria": "CAT-2026-000011",
            "id_zona": "ZON-2026-000001",
            "lat": "15.402100",
            "lng": "-87.794900",
            "referencia": "Esquina catedral",
            "descripcion": "Bache profundo reportado por inspector",
            "fotos": [(io.BytesIO(b"foto-odt-1"), "bache_odt.jpg")],
        }, content_type="multipart/form-data")
        self.assertEqual(r_inc.status_code, 302)

        # Al ver el expediente de ACT-2026-000002 (sin denuncia), NO aparece el apartado de Denuncias
        html_act_sin_den = self.client.get("/actividad/ACT-2026-000002").get_data(as_text=True)
        self.assertNotIn("<h3>Denuncias</h3>", html_act_sin_den)
        self.assertIn("INC-2026-000001", html_act_sin_den)

        # 2. Jefe de Aseo Urbano (otro depto) NO recibe notificación y recibe 403 al intentar crear orden en Obras Públicas
        self.client.get("/salir")
        self._login("empleado", "andres.morales")
        html_otro = self.client.get("/mapa").get_data(as_text=True)
        self.assertNotIn("INC-2026-000001", html_otro)
        self.assertEqual(self.client.get("/empleado/actividad/ACT-2026-000002/orden-trabajo").status_code, 403)

        # 3. Jefe de Obras Públicas (Valeria Herrera) SÍ recibe notificación y puede crear Orden de trabajo + Materiales
        self.client.get("/salir")
        self._login("empleado", "valeria.herrera")
        html_emp = self.client.get("/mapa").get_data(as_text=True)
        self.assertIn("Nueva incidencia sin orden: INC-2026-000001", html_emp)
        self.assertIn("btn-logout", html_emp)

        r_form = self.client.get("/empleado/actividad/ACT-2026-000002/orden-trabajo")
        self.assertEqual(r_form.status_code, 200)
        self.assertIn("Cemento Portland gris", r_form.get_data(as_text=True))

        # Crear orden con 2 materiales -> ODT-2026-000001, MUS-2026-000001/000002, estado 'En proceso' en cascada
        r_ok = self.client.post("/empleado/actividad/ACT-2026-000002/orden-trabajo", data={
            "id_cuadrilla": "CUA-2026-000001",
            "instrucciones": "Limpiar bache, aplicar liga y compactar mezcla",
            "descripcion": "Reparación completa de bache frente a catedral",
            "material_id": ["INV-2026-000001", "INV-2026-000002"],
            "material_cantidad": ["4", "2"],
        }, follow_redirects=False)
        self.assertEqual(r_ok.status_code, 302)
        self.assertEqual(self.estado_bd["ordenes"][-1][0], "ODT-2026-000001")
        self.assertEqual(self.estado_bd["ordenes"][-1][7], "En proceso")
        self.assertEqual(len(self.estado_bd["materiales_usados"]), 2)
        self.assertEqual(self.estado_bd["materiales_usados"][0][0], "MUS-2026-000001")
        self.assertEqual(self.estado_bd["materiales_usados"][1][0], "MUS-2026-000002")
        # Estado actualizado en Actividad e Incidencias a 'En proceso'
        self.assertEqual(self.estado_bd["actividades"][-1][2], "En proceso")
        self.assertEqual(self.estado_bd["incidencias"][-1][11], "En proceso")

        # Ya no aparece en notificaciones pendientes del empleado y aparece en /empleado/registros con cálculo total
        html_reg = self.client.get("/empleado/registros").get_data(as_text=True)
        self.assertIn("ODT-2026-000001", html_reg)
        self.assertIn("200.00 KG", html_reg)
        self.assertNotIn("Nueva incidencia sin orden: INC-2026-000001", html_reg)

        # También permite crear orden SIN materiales (lista vacía)
        r_sin_mat = self.client.post("/empleado/actividad/ACT-2026-000001/orden-trabajo", data={
            "id_cuadrilla": "CUA-2026-000005",
            "instrucciones": "Inspección inicial de bache en Bendeck",
            "descripcion": "Evaluación de obra sin consumo de materiales",
        }, follow_redirects=False)
        self.assertEqual(r_sin_mat.status_code, 302)
        self.assertEqual(self.estado_bd["ordenes"][-1][0], "ODT-2026-000002")
        self.assertEqual(self.estado_bd["denuncias"][0][12], "En proceso")

        # 4. Al inspector encargado (Mateo Vargas) le cae la notificación de que ya están trabajando en su reporte
        self.client.get("/salir")
        self._login("inspector", "mateo.vargas")
        html_insp_notif = self.client.get("/mapa").get_data(as_text=True)
        self.assertIn("Ya están trabajando en tu reporte: INC-2026-000001", html_insp_notif)
        self.assertIn("/inspector/actividad/ACT-2026-000002/auditoria", html_insp_notif)

    def test_auditorias_orden_trabajo_notificaciones_y_antes_despues(self):
        # 1. Mateo Vargas crea una incidencia directa CON foto (ACT-2026-000002, INC-2026-000001, IFT-2026-000001)
        self.assertEqual(self._login("inspector", "mateo.vargas").status_code, 302)
        r_inc = self.client.post(
            "/inspector/nueva",
            data={
                "es_emergencia": "no",
                "id_categoria": "CAT-2026-000011",
                "id_zona": "ZON-2026-000001",
                "lat": "15.402100",
                "lng": "-87.794900",
                "referencia": "Esquina catedral",
                "descripcion": "Bache profundo antes de reparación",
                "fotos": [(io.BytesIO(b"foto-antes-1"), "antes1.jpg")],
            },
            content_type="multipart/form-data",
            follow_redirects=False,
        )
        self.assertEqual(r_inc.status_code, 302)
        foto_antes_ruta = self.estado_bd["incidencias_fotos"][0][2]

        # Sin orden de trabajo todavía: NO se puede auditar y NO aparece botón de auditar
        html_sin_ot = self.client.get("/actividad/ACT-2026-000002").get_data(as_text=True)
        self.assertNotIn("+ Realizar auditoría", html_sin_ot)
        r_bloq = self.client.get("/inspector/actividad/ACT-2026-000002/auditoria", follow_redirects=False)
        self.assertEqual(r_bloq.status_code, 302)

        # 2. Jefe de Obras Públicas crea la orden de trabajo (ODT-2026-000001)
        self.client.get("/salir")
        self._login("empleado", "valeria.herrera")
        r_ot = self.client.post("/empleado/actividad/ACT-2026-000002/orden-trabajo", data={
            "id_cuadrilla": "CUA-2026-000001",
            "instrucciones": "Reparar bache completamente",
            "descripcion": "Bacheo en caliente",
        }, follow_redirects=False)
        self.assertEqual(r_ot.status_code, 302)

        # 3. Otro inspector (Camila Flores) NO recibe la notificación de la incidencia de Mateo,
        #    PERO SÍ puede auditar cualquier actividad que tenga orden de trabajo
        self.client.get("/salir")
        self._login("inspector", "camila.flores")
        html_camila = self.client.get("/mapa").get_data(as_text=True)
        self.assertNotIn("Ya están trabajando en tu reporte: INC-2026-000001", html_camila)
        html_act_camila = self.client.get("/actividad/ACT-2026-000002").get_data(as_text=True)
        self.assertIn("+ Realizar auditoría", html_act_camila)

        # Primera auditoría con Estado='Trabajando' -> AUD-2026-000001, AFT-2026-000001, cascada 'Trabajando', sin Antes/Después
        r_aud1 = self.client.post(
            "/inspector/actividad/ACT-2026-000002/auditoria",
            data={
                "estado": "Trabajando",
                "observacion": "Avance al 60%, falta sellado de bordes",
                "fotos": [(io.BytesIO(b"foto-avance"), "avance.jpg")],
            },
            content_type="multipart/form-data",
            follow_redirects=False,
        )
        self.assertEqual(r_aud1.status_code, 302)
        self.assertEqual(self.estado_bd["auditorias"][0][0], "AUD-2026-000001")
        self.assertEqual(self.estado_bd["auditorias"][0][3], "USR-2026-000009")  # Camila Flores
        self.assertEqual(self.estado_bd["auditorias"][0][4], "Trabajando")
        self.assertEqual(self.estado_bd["auditorias_fotos"][0][0], "AFT-2026-000001")
        self.assertEqual(self.estado_bd["actividades"][-1][2], "Trabajando")
        self.assertEqual(self.estado_bd["incidencias"][-1][11], "Trabajando")
        self.assertEqual(self.estado_bd["ordenes"][-1][7], "Trabajando")

        html_trab = self.client.get("/actividad/ACT-2026-000002").get_data(as_text=True)
        self.assertNotIn("Resumen Antes y Después", html_trab)

        # 4. Mateo Vargas (autor de la incidencia) sigue viendo la notificación (porque aún está Trabajando)
        #    y registra la auditoría final 'Terminado' con foto -> AUD-2026-000002, AFT-2026-000002
        self.client.get("/salir")
        self._login("inspector", "mateo.vargas")
        html_mateo_notif = self.client.get("/mapa").get_data(as_text=True)
        self.assertIn("Ya están trabajando en tu reporte: INC-2026-000001", html_mateo_notif)
        self.assertIn("/inspector/actividad/ACT-2026-000002/auditoria", html_mateo_notif)

        r_aud2 = self.client.post(
            "/inspector/actividad/ACT-2026-000002/auditoria",
            data={
                "estado": "Terminado",
                "observacion": "Trabajo finalizado y compactado correctamente",
                "fotos": [(io.BytesIO(b"foto-despues-1"), "despues1.png")],
            },
            content_type="multipart/form-data",
            follow_redirects=False,
        )
        self.assertEqual(r_aud2.status_code, 302)
        self.assertEqual(self.estado_bd["auditorias"][1][0], "AUD-2026-000002")
        self.assertEqual(self.estado_bd["auditorias"][1][4], "Terminado")
        self.assertEqual(self.estado_bd["auditorias_fotos"][1][0], "AFT-2026-000002")
        foto_despues_ruta = self.estado_bd["auditorias_fotos"][1][2]

        # Cascada 'Terminado' en Actividad, Incidencias y Orden_trabajo
        self.assertEqual(self.estado_bd["actividades"][-1][2], "Terminado")
        self.assertEqual(self.estado_bd["incidencias"][-1][11], "Terminado")
        self.assertEqual(self.estado_bd["ordenes"][-1][7], "Terminado")

        # Notificación desaparece al estar Terminado
        html_mateo_post = self.client.get("/mapa").get_data(as_text=True)
        self.assertNotIn("Ya están trabajando en tu reporte: INC-2026-000001", html_mateo_post)

        # 5. Al ver /actividad/ACT-2026-000002 aparece PRIMERO el Resumen Antes y Después
        #    con la fecha de inicio, fecha final de AUD-2026-000002, primera foto de Incidencias y primera foto de Auditoría
        html_fin = self.client.get("/actividad/ACT-2026-000002").get_data(as_text=True)
        self.assertIn("Resumen Antes y Después", html_fin)
        self.assertIn("Cierre: AUD-2026-000002", html_fin)
        self.assertIn(foto_antes_ruta, html_fin)
        self.assertIn(foto_despues_ruta, html_fin)
        self.assertLess(html_fin.index("Resumen Antes y Después"), html_fin.index("<h3>Incidencias</h3>"))

    def test_inspector_registro_rio_ulua_emergencia_fija_y_nivel_alerta_10(self):
        # Precargar emergencia fija EMR-2026-000001
        self.estado_bd["emergencias"].append((
            "EMR-2026-000001", "RIO_ULUA", "Crecida histórica del Río Ulúa",
            datetime(2026, 1, 1, 0, 0), None, "Centro",
        ))

        # Admin y empleado NO pueden acceder (403)
        self._login("admin", "carlos.mendoza")
        self.assertEqual(self.client.get("/inspector/rio-ulua").status_code, 403)
        self.client.get("/salir")
        self._login("empleado", "valeria.herrera")
        self.assertEqual(self.client.get("/inspector/rio-ulua").status_code, 403)
        self.client.get("/salir")

        # Inspector accede, ve el nombre de EMR-2026-000001, nivel de alerta fijo 10.00 m y acceso discreto en rutas/mapa
        self.assertEqual(self._login("inspector", "mateo.vargas").status_code, 302)
        self.assertIn("/inspector/rio-ulua", self.client.get("/inspector/rutas").get_data(as_text=True))
        self.assertIn("/inspector/rio-ulua", self.client.get("/mapa").get_data(as_text=True))

        r_get = self.client.get("/inspector/rio-ulua")
        self.assertEqual(r_get.status_code, 200)
        html = r_get.get_data(as_text=True)
        self.assertIn("Crecida histórica del Río Ulúa", html)
        self.assertIn("EMR-2026-000001", html)
        self.assertIn("10.00 m", html)
        self.assertIn("RUA-2026-000XXX", html)

        # Rechaza cota vacía o <= 0
        r_vacio = self.client.post("/inspector/rio-ulua", data={"cota_max_m": ""})
        self.assertEqual(r_vacio.status_code, 200)
        self.assertIn("cota máxima", r_vacio.get_data(as_text=True))

        r_neg = self.client.post("/inspector/rio-ulua", data={"cota_max_m": "-3.5"})
        self.assertEqual(r_neg.status_code, 200)
        self.assertIn("0.01 y 9999.99", r_neg.get_data(as_text=True))

        # Registra medición válida -> RUA-2026-000001, EMR-2026-000001, USR-2026-000008, cota=11.45, nivel_alerta=10.00
        # Incluso si alguien intenta mandar otro nivel_alerta_m en el POST, el backend SIEMPRE guarda 10.00
        r_ok = self.client.post("/inspector/rio-ulua", data={
            "cota_max_m": "11.45",
            "nivel_alerta_m": "99.99",
        }, follow_redirects=False)
        self.assertEqual(r_ok.status_code, 302)
        self.assertEqual(len(self.estado_bd["registro_rio_ulua"]), 1)
        fila = self.estado_bd["registro_rio_ulua"][0]
        self.assertEqual(fila[0], "RUA-2026-000001")
        self.assertEqual(fila[1], "EMR-2026-000001")
        self.assertEqual(fila[2], "USR-2026-000008")
        self.assertEqual(fila[4], Decimal("11.45"))
        self.assertEqual(fila[5], Decimal("10.00"))

        html_despues = self.client.get("/inspector/rio-ulua").get_data(as_text=True)
        self.assertIn("RUA-2026-000001", html_despues)
        self.assertIn("11.45 m", html_despues)
        self.assertIn("En alerta", html_despues)

    def test_admin_inventario_y_tiempos_respuesta_viejo(self):
        # Inspector y empleado no pueden entrar a procesos de inventario ni tiempos de respuesta
        self._login("inspector", "mateo.vargas")
        self.assertEqual(self.client.get("/admin/procesos/inventario").status_code, 403)
        self.assertEqual(self.client.get("/admin/procesos/tiempos-respuesta").status_code, 403)
        self.client.get("/salir")

        # Admin entra a /admin/procesos y ve el módulo de inventario
        self.assertEqual(self._login("admin", "carlos.mendoza").status_code, 302)
        self.assertIn("Agregar artículos al inventario", self.client.get("/admin/procesos").get_data(as_text=True))

        # 1. Inventario: crear INV-2026-000003, rechazar duplicado y editar existente
        r_inv_get = self.client.get("/admin/procesos/inventario")
        self.assertEqual(r_inv_get.status_code, 200)
        self.assertIn("Cemento Portland gris", r_inv_get.get_data(as_text=True))

        r_inv_mal = self.client.post("/admin/procesos/inventario", data={
            "nombre": "Cemento Portland gris",
            "presentacion_cantidad": "50.00",
            "unidad_medida": "kg",
        })
        self.assertEqual(r_inv_mal.status_code, 200)
        self.assertIn("Ya existe un artículo", r_inv_mal.get_data(as_text=True))

        r_inv_ok = self.client.post("/admin/procesos/inventario", data={
            "nombre": "Pintura de tráfico amarilla",
            "presentacion_cantidad": "18.92",
            "unidad_medida": "l",
        }, follow_redirects=False)
        self.assertEqual(r_inv_ok.status_code, 302)
        nuevo = self.estado_bd["inventario"][-1]
        self.assertEqual(nuevo, ("INV-2026-000003", "Pintura de tráfico amarilla", Decimal("18.92"), "L"))

        r_inv_edit = self.client.post("/admin/procesos/inventario/INV-2026-000003/editar", data={
            "nombre": "Pintura vial reflectiva",
            "presentacion_cantidad": "20.00",
            "unidad_medida": "gal",
        }, follow_redirects=False)
        self.assertEqual(r_inv_edit.status_code, 302)
        editado = next(x for x in self.estado_bd["inventario"] if x[0] == "INV-2026-000003")
        self.assertEqual(editado, ("INV-2026-000003", "Pintura vial reflectiva", Decimal("20.00"), "GAL"))

        # 2. Tiempos de respuesta (dbo.Respuesta_Viejo): instrucción exacta, promedio SIIMU y edición solo de horas
        # Simular una actividad terminada de Obras Públicas de exactamente 48 horas para verificar el promedio SIIMU
        self.estado_bd["actividades"][0] = ("ACT-2026-000001", datetime(2026, 12, 1, 10, 0), "Terminado")
        self.estado_bd["auditorias"].append((
            "AUD-2026-000001", datetime(2026, 12, 3, 10, 0), "ACT-2026-000001",
            "USR-2026-000008", "Terminado", "Cierre verificado",
        ))

        r_tr_get = self.client.get("/admin/procesos/tiempos-respuesta")
        self.assertEqual(r_tr_get.status_code, 200)
        html_tr = r_tr_get.get_data(as_text=True)
        self.assertIn(
            "Bienvenido al apartado de tiempo de respuesta, asigne los valores de tiempo de respuesta del ultimo periodo antes de SIIMU",
            html_tr,
        )
        self.assertIn("Obras Públicas", html_tr)
        self.assertIn("894.75", html_tr)
        self.assertIn("48.00 h", html_tr)

        # Rechaza valor negativo
        r_tr_mal = self.client.post("/admin/procesos/tiempos-respuesta", data={
            "tiempo_RPV-2026-000001": "-10",
            "tiempo_RPV-2026-000002": "500.00",
            "tiempo_RPV-2026-000003": "850.00",
            "tiempo_RPV-2026-000004": "180.00",
            "tiempo_RPV-2026-000005": "1000.00",
            "tiempo_RPV-2026-000006": "650.00",
        })
        self.assertEqual(r_tr_mal.status_code, 200)
        self.assertIn("mayor que 0", r_tr_mal.get_data(as_text=True))

        # Guarda actualización de tiempos de respuesta (solo tiempo_respuesta_horas cambia)
        r_tr_ok = self.client.post("/admin/procesos/tiempos-respuesta", data={
            "tiempo_RPV-2026-000001": "240.00",
            "tiempo_RPV-2026-000002": "500.50",
            "tiempo_RPV-2026-000003": "850.25",
            "tiempo_RPV-2026-000004": "190.00",
            "tiempo_RPV-2026-000005": "1100.00",
            "tiempo_RPV-2026-000006": "660.75",
        }, follow_redirects=False)
        self.assertEqual(r_tr_ok.status_code, 302)
        rpv3 = next(x for x in self.estado_bd["respuesta_viejo"] if x[0] == "RPV-2026-000003")
        self.assertEqual(rpv3, ("RPV-2026-000003", "DEP-2026-000003", Decimal("850.25")))

    def test_usuario_depto_bloqueado_marca_siimu_y_reporte1_conectado(self):
        # 1. Marca SIIMU (SII naranja + MU rojo) en inicio y login
        for ruta_pub in ("/", "/login/admin"):
            html_p = self.client.get(ruta_pub).get_data(as_text=True)
            self.assertIn('<span class="marca-sii">SII</span><span class="marca-mu">MU</span>', html_p, ruta_pub)

        # 2. En Agregar usuarios el campo departamento es solo lectura y el backend impone el departamento del rol
        self.assertEqual(self._login("admin", "carlos.mendoza").status_code, 302)
        html_u = self.client.get("/admin/procesos/usuarios").get_data(as_text=True)
        self.assertIn('id="departamento_vista"', html_u)
        self.assertIn("readonly disabled", html_u)
        self.assertNotIn('<select id="id_departamento"', html_u)

        # Aunque alguien mande otro id_departamento en el POST, para Inspector SIEMPRE guarda DEP-2026-000008 (Inspectores)
        r_u = self.client.post("/admin/procesos/usuarios", data={
            "rol": "Inspector",
            "id_departamento": "DEP-2026-000001",  # manipulado a propósito
            "nombre": "Roberto",
            "apellido": "Lagos",
            "correo": "roberto.lagos@ejemplo.com",
            "usuario": "roberto.lagos",
            "clave": "clave1234",
        }, follow_redirects=False)
        self.assertEqual(r_u.status_code, 302)
        self.assertEqual(self.estado_bd["usuarios"][-1][5], "DEP-2026-000008")

        # 3. Registrar una incidencia real con foto para probar Reporte #1 conectado a la BD
        self.client.get("/salir")
        self._login("inspector", "mateo.vargas")
        r_inc = self.client.post(
            "/inspector/nueva",
            data={
                "es_emergencia": "no",
                "id_categoria": "CAT-2026-000011",
                "id_zona": "ZON-2026-000001",
                "lat": "15.402100",
                "lng": "-87.794900",
                "referencia": "Esquina parque central",
                "descripcion": "Incidencia real para reporte 1 bitacora",
                "fotos": [(io.BytesIO(b"foto-rep1"), "rep1.jpg")],
            },
            content_type="multipart/form-data",
            follow_redirects=False,
        )
        self.assertEqual(r_inc.status_code, 302)
        foto_ruta = self.estado_bd["incidencias_fotos"][0][2]

        # 4. Todos los reportes (1..8) usan el navbar del sistema (marca SII+MU y botón ← Volver) y sin botón viejo .reg
        self.client.get("/salir")
        self._login("admin", "carlos.mendoza")
        for num in range(1, 9):
            resp_rep = self.client.get(f"/reportes/{num}")
            self.assertEqual(resp_rep.status_code, 200, f"/reportes/{num}")
            html_rep = resp_rep.get_data(as_text=True)
            self.assertIn("encabezado-nav", html_rep, f"/reportes/{num}")
            self.assertIn('<span class="marca-sii">SII</span><span class="marca-mu">MU</span>', html_rep, f"/reportes/{num}")
            self.assertIn('class="btn-volver"', html_rep, f"/reportes/{num}")
            self.assertNotIn('class="reg"', html_rep, f"/reportes/{num}")

        # 5. Reporte #1 contiene los datos reales de dbo.Incidencias y dbo.Incidencias_Fotos
        html_r1 = self.client.get("/reportes/1").get_data(as_text=True)
        self.assertIn("INC-2026-000001", html_r1)
        self.assertIn("Mateo Vargas", html_r1)
        self.assertIn("Incidencia real para reporte 1 bitacora", html_r1)
        self.assertIn(f"/static/{foto_ruta}", html_r1)

    def test_reporte2_ordenes_paginacion_logo_impresion_y_descripciones(self):
        # 1. Crear incidencia y dos órdenes de trabajo: una CON materiales y otra SIN materiales
        self.assertEqual(self._login("inspector", "mateo.vargas").status_code, 302)
        self.assertEqual(self.client.post("/inspector/nueva", data={
            "es_emergencia": "no",
            "id_categoria": "CAT-2026-000011",
            "id_zona": "ZON-2026-000001",
            "lat": "15.402100",
            "lng": "-87.794900",
            "referencia": "Frente a plaza central",
            "descripcion": "Bache severo en avenida principal",
            "fotos": [(io.BytesIO(b"foto-r2"), "bache_r2.png")],
        }, content_type="multipart/form-data").status_code, 302)

        self.client.get("/salir")
        self._login("empleado", "valeria.herrera")
        self.assertEqual(self.client.post("/empleado/actividad/ACT-2026-000002/orden-trabajo", data={
            "id_cuadrilla": "CUA-2026-000001",
            "instrucciones": "Cortar bordes y aplicar cemento",
            "descripcion": "Reparación estructural del bache",
            "material_id": ["INV-2026-000001"],
            "material_cantidad": ["4"],
        }).status_code, 302)
        self.assertEqual(self.client.post("/empleado/actividad/ACT-2026-000001/orden-trabajo", data={
            "id_cuadrilla": "CUA-2026-000005",
            "instrucciones": "Limpieza superficial sin materiales",
            "descripcion": "Inspección de cuadrilla en Bendeck",
        }).status_code, 302)

        # 2. Admin verifica logo.png en encabezado de impresión y descripción en TODOS los 8 reportes
        self.client.get("/salir")
        self._login("admin", "carlos.mendoza")
        for rep in siimu_app.REPORTES:
            html_r = self.client.get(f"/reportes/{rep['n']}").get_data(as_text=True)
            self.assertIn("img/logo.png", html_r, rep["n"])
            self.assertIn("MUNICIPALIDAD DE EL PROGRESO, YORO", html_r, rep["n"])
            self.assertIn("rep-print-barra", html_r, rep["n"])
            self.assertIn(rep["texto"], html_r, rep["n"])

        # 3. Reporte #1 tiene paginado v4
        html_r1 = self.client.get("/reportes/1").get_data(as_text=True)
        self.assertIn('id="paginacion"', html_r1)
        self.assertIn("POR_PAGINA = 10", html_r1)

        # 4. Reporte #2 conectado a dbo.Orden_trabajo + relaciones + Materiales necesarios condicional + paginado v4
        html_r2 = self.client.get("/reportes/2").get_data(as_text=True)
        self.assertIn("ODT-2026-000001", html_r2)
        self.assertIn("ODT-2026-000002", html_r2)
        self.assertIn("INC-2026-000001", html_r2)
        self.assertIn("Valeria Herrera", html_r2)
        self.assertIn("Cuadrilla de Bacheo #1", html_r2)
        self.assertIn("Cemento Portland gris", html_r2)
        self.assertIn("Materiales necesarios", html_r2)
        self.assertNotIn("Materiales y herramientas", html_r2)
        self.assertIn('id="paginacion"', html_r2)
        self.assertIn("POR_PAGINA = 10", html_r2)
        self.assertIn(".rep-scope .izq", html_r2)

    def test_reportes_3_y_4_auditorias_y_denuncias_conectados(self):
        # 1. Crear denuncia anónima (Nombre_denunciante=None, Contacto=None, Referencia=None)
        self.estado_bd["actividades"].append(("ACT-2026-000002", datetime(2026, 12, 4, 15, 0), "Emitida"))
        self.estado_bd["denuncias"].append((
            "DEN-2026-000002", datetime(2026, 12, 4, 15, 0), "ACT-2026-000002",
            "CAT-2026-000011", "ZON-2026-000001", "DEP-2026-000003",
            None, None, Decimal("15.401900"), Decimal("-87.795800"),
            None, "Queja anónima sin contacto ni referencia", "Emitida",
        ))

        # 2. Crear incidencia con foto, orden de trabajo y auditoría con foto en ACT-2026-000001
        self.assertEqual(self._login("inspector", "mateo.vargas").status_code, 302)
        self.estado_bd["incidencias"].append((
            "INC-2026-000001", "USR-2026-000008", None, "ACT-2026-000001",
            "DEP-2026-000003", "CAT-2026-000011", "ZON-2026-000007",
            Decimal("15.403200"), Decimal("-87.792100"), "Frente al parque",
            "Bache profundo", "Visitado", datetime(2026, 12, 4, 11, 0),
        ))
        self.estado_bd["incidencias_fotos"].append(("IFT-2026-000001", "INC-2026-000001", "uploads/antes_r3.jpg"))

        self.client.get("/salir")
        self._login("empleado", "valeria.herrera")
        self.assertEqual(self.client.post("/empleado/actividad/ACT-2026-000001/orden-trabajo", data={
            "id_cuadrilla": "CUA-2026-000001",
            "instrucciones": "Reparar bache en Bendeck",
            "descripcion": "Bacheo completo",
        }).status_code, 302)

        self.client.get("/salir")
        self._login("inspector", "mateo.vargas")
        self.assertEqual(self.client.post(
            "/inspector/actividad/ACT-2026-000001/auditoria",
            data={
                "estado": "Terminado",
                "observacion": "Bache nivelado y sellado correctamente",
                "fotos": [(io.BytesIO(b"foto-aud-r3"), "despues_r3.jpg")],
            },
            content_type="multipart/form-data",
            follow_redirects=False,
        ).status_code, 302)
        foto_despues = self.estado_bd["auditorias_fotos"][0][2]

        # 3. Verificar Reporte #3 (Auditorías): Estado (no Resultado), Fecha inicio + Fecha final, fotos, sin firmas, paginado v4
        self.client.get("/salir")
        self._login("admin", "carlos.mendoza")
        html_r3 = self.client.get("/reportes/3").get_data(as_text=True)
        self.assertIn("AUD-2026-000001", html_r3)
        self.assertIn("<th>Estado</th>", html_r3)
        self.assertNotIn("<th>Resultado</th>", html_r3)
        self.assertIn("Fecha de inicio", html_r3)
        self.assertIn("Fecha final", html_r3)
        self.assertIn("04/12/26 10:00", html_r3)  # fecha inicio de ACT-2026-000001
        self.assertIn("/static/uploads/antes_r3.jpg", html_r3)
        self.assertIn(f"/static/{foto_despues}", html_r3)
        self.assertNotIn("class=\"firmas\"", html_r3)
        self.assertIn('id="paginacion"', html_r3)
        self.assertIn("POR_PAGINA = 10", html_r3)

        # 4. Verificar Reporte #4 (Denuncias): ciudadano NULL -> Anónimo, otros nulos -> --, paginado v4
        den_lista = datos.listar_reporte4_denuncias_bd()
        den_anon = next(d for d in den_lista if d["id"] == "DEN-2026-000002")
        self.assertEqual(den_anon["ciudadano"], "Anónimo")
        self.assertEqual(den_anon["contacto"], "--")
        self.assertEqual(den_anon["referencia"], "--")
        self.assertEqual(den_anon["fecha_asignacion_txt"], "--")

        html_r4 = self.client.get("/reportes/4").get_data(as_text=True)
        self.assertIn("DEN-2026-000001", html_r4)
        self.assertIn("DEN-2026-000002", html_r4)
        self.assertIn("An\\u00f3nimo", html_r4)  # serializado en JSON de DATOS
        self.assertIn('id="paginacion"', html_r4)
        self.assertIn("POR_PAGINA = 10", html_r4)
        self.assertIn("Asignar denuncia", html_r4)
        self.assertIn("/rutas/visitas/${encodeURIComponent(d.id)}/inspectores", html_r4)
        self.assertIn('norm(d.estado) === "emitida"', html_r4)
        # El enlace de asignación para la denuncia sin asignar abre el selector de inspector
        self.assertEqual(self.client.get("/rutas/visitas/DEN-2026-000002/inspectores").status_code, 200)

        # 5. Verificar filtro de prioridad en /rutas/visitas
        html_vis = self.client.get("/rutas/visitas").get_data(as_text=True)
        self.assertIn('id="f-vis-prio"', html_vis)
        self.assertIn('<option value="alta">Alta</option>', html_vis)
        self.assertIn('<option value="media">Media</option>', html_vis)
        self.assertIn('<option value="baja">Baja</option>', html_vis)
        self.assertIn('data-prioridad="alta"', html_vis)

    def test_reporte5_resumen_ejecutivo_actividades_dos_colores_y_estados(self):
        # Crear una segunda actividad de Gerencia de Proyectos en estado Visitado
        self.assertEqual(self._login("inspector", "mateo.vargas").status_code, 302)
        self.assertEqual(self.client.post("/inspector/nueva", data={
            "es_emergencia": "no",
            "id_categoria": "CAT-2026-000030",  # Gerencia de Proyectos
            "id_zona": "ZON-2026-000002",
            "lat": "15.408800",
            "lng": "-87.791100",
            "referencia": "Acceso principal",
            "descripcion": "Solicitud de proyecto en campo",
            "fotos": [(io.BytesIO(b"foto-r5"), "proy_r5.jpg")],
        }, content_type="multipart/form-data").status_code, 302)

        self.client.get("/salir")
        self._login("admin", "carlos.mendoza")
        acts, deptos_op = datos.listar_reporte5_actividades_bd()
        self.assertEqual(len(acts), 2)
        self.assertEqual(len(deptos_op), 6)  # excluye Administracion e Inspectores

        r5 = self.client.get("/reportes/5")
        self.assertEqual(r5.status_code, 200)
        html_r5 = r5.get_data(as_text=True)
        # Sin tarjetas KPI redundantes arriba
        self.assertNotIn('id="kpis"', html_r5)
        self.assertNotIn('class="kpis"', html_r5)
        # Diagrama de barras y tabla a la par (.rep5-grid), dos colores intercalados y columnas exactas de estado
        self.assertIn("rep5-grid", html_r5)
        self.assertIn('["#F88331", "#E8004B"]', html_r5)
        for est in ("Emitida", "Asignada", "Visitado", "En proceso", "Trabajando", "Terminado"):
            self.assertIn(f'<th class="n">{est}</th>', html_r5)
        self.assertIn("ACT-2026-000001", html_r5)
        self.assertIn("ACT-2026-000002", html_r5)
        self.assertIn("img/logo.png", html_r5)

    def test_inspector_editar_denuncia_y_bloqueo_si_asignada_a_otro(self):
        # 1. Mientras DEN-2026-000001 NO está asignada a ningún inspector, cualquier inspector puede editarla
        self.assertEqual(self._login("inspector", "camila.flores").status_code, 302)
        html_libre = self.client.get("/actividad/ACT-2026-000001").get_data(as_text=True)
        self.assertIn("/inspector/denuncia/DEN-2026-000001/editar", html_libre)
        self.assertNotIn("Denuncia asignada a inspector codigo:", html_libre)

        fecha_orig = self.estado_bd["denuncias"][0][1]
        r_ed1 = self.client.post("/inspector/denuncia/DEN-2026-000001/editar", data={
            "id_categoria": "CAT-2026-000011",
            "id_zona": "ZON-2026-000001",
            "nombre_denunciante": "María López",
            "contacto": "9958-5888",
            "lat": "15.403500",
            "lng": "-87.792500",
            "referencia": "Esquina ajustada en campo",
            "descripcion": "Bache profundo verificado antes de asignación",
        }, follow_redirects=False)
        self.assertEqual(r_ed1.status_code, 302)
        d0 = self.estado_bd["denuncias"][0]
        self.assertEqual(d0[1], fecha_orig)  # fecha intacta
        self.assertEqual(d0[4], "ZON-2026-000001")
        self.assertEqual(d0[11], "Bache profundo verificado antes de asignación")
        self.assertEqual(d0[12], "Emitida")  # estado intacto

        # 2. Admin asigna DEN-2026-000001 al inspector Mateo Vargas (USR-2026-000008)
        self.client.get("/salir")
        self._login("admin", "carlos.mendoza")
        manana = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
        self.assertEqual(self.client.post("/rutas/visitas/DEN-2026-000001/asignar/USR-2026-000008", data={
            "instrucciones": "Atender bache reportado",
            "fecha_programada": manana,
        }, follow_redirects=False).status_code, 302)

        # 3. Mateo Vargas (el inspector asignado) SÍ puede seguir editándola
        self.client.get("/salir")
        self._login("inspector", "mateo.vargas")
        html_mateo = self.client.get("/actividad/ACT-2026-000001").get_data(as_text=True)
        self.assertIn("/inspector/denuncia/DEN-2026-000001/editar", html_mateo)
        self.assertEqual(self.client.get("/inspector/denuncia/DEN-2026-000001/editar").status_code, 200)

        # 4. Otro inspector (Camila Flores, USR-2026-000009) ve el mensaje con el código del inspector asignado
        #    y NO puede acceder ni modificar la denuncia
        self.client.get("/salir")
        self._login("inspector", "camila.flores")
        html_bloq = self.client.get("/actividad/ACT-2026-000001").get_data(as_text=True)
        self.assertIn("Denuncia asignada a inspector codigo:", html_bloq)
        self.assertIn("USR-2026-000008", html_bloq)
        self.assertNotIn("/inspector/denuncia/DEN-2026-000001/editar", html_bloq)

        r_bloq_get = self.client.get("/inspector/denuncia/DEN-2026-000001/editar", follow_redirects=True)
        self.assertIn("Denuncia asignada a inspector codigo: USR-2026-000008", r_bloq_get.get_data(as_text=True))

        r_bloq_post = self.client.post("/inspector/denuncia/DEN-2026-000001/editar", data={
            "id_categoria": "CAT-2026-000011",
            "id_zona": "ZON-2026-000002",
            "lat": "15.400000",
            "lng": "-87.790000",
            "descripcion": "Intento no autorizado de edición",
        }, follow_redirects=True)
        self.assertIn("Denuncia asignada a inspector codigo: USR-2026-000008", r_bloq_post.get_data(as_text=True))
        self.assertEqual(self.estado_bd["denuncias"][0][11], "Bache profundo verificado antes de asignación")

    def test_reporte6_tiempos_respuesta_sin_tarjetas_y_meta_40(self):
        # Preparar una actividad terminada de Obras Públicas con duración exacta de 48 horas
        self.estado_bd["actividades"][0] = ("ACT-2026-000001", datetime(2026, 12, 1, 10, 0), "Terminado")
        self.estado_bd["auditorias"].append((
            "AUD-2026-000001", datetime(2026, 12, 3, 10, 0), "ACT-2026-000001",
            "USR-2026-000008", "Terminado", "Trabajo concluido en 48 horas",
        ))

        lineas_base, acts_term = datos.listar_reporte6_tiempos_bd()
        self.assertEqual(len(lineas_base), 6)
        self.assertEqual(len(acts_term), 1)
        self.assertEqual(acts_term[0]["id"], "ACT-2026-000001")
        self.assertEqual(acts_term[0]["departamento"], "Obras Públicas")
        self.assertAlmostEqual(acts_term[0]["horas"], 48.0, places=2)

        self.assertEqual(self._login("admin", "carlos.mendoza").status_code, 302)
        resp = self.client.get("/reportes/6")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)

        # Sin tarjetas KPI arriba
        self.assertNotIn('id="kpis"', html)
        self.assertNotIn('class="kpis"', html)
        # Encabezado oficial + logo + descripción
        self.assertIn("img/logo.png", html)
        self.assertIn("rep-print-barra", html)
        self.assertIn("Indicador de Tiempos de Respuesta y Rendimiento Operativo", html)
        # Gráfico comparativo Antes vs Después (promedio de promedios)
        self.assertIn("Antes de SIIMU", html)
        self.assertIn("Después de SIIMU", html)
        self.assertIn('id="graf"', html)
        # Columnas exactas solicitadas en la tabla y sin En plazo / Atrasadas / % cumpl.
        for col in ("Departamento", "Atendidas", "Resp. antes", "Resp. después", "Reducción", "Meta"):
            self.assertIn(f">{col}</th>", html)
        self.assertNotIn("En plazo", html)
        self.assertNotIn("Atrasadas", html)
        self.assertNotIn("% cumpl.", html)
        # Regla de meta: promedio actual menor al 40% del valor en Respuesta_Viejo
        self.assertIn("despues < (antes * 0.40)", html)
        # Datos reales serializados
        self.assertIn("894.75", html)
        self.assertIn("ACT-2026-000001", html)

    def test_admin_ahorros_movimientos_y_reporte7_consolidado(self):
        self.assertEqual(self._login("admin", "carlos.mendoza").status_code, 302)

        # 1. Apartado "Adjuntar valor de gasto final" (/admin/procesos/ahorros)
        r_get = self.client.get("/admin/procesos/ahorros")
        self.assertEqual(r_get.status_code, 200)
        html_adm = r_get.get_data(as_text=True)
        self.assertIn("ARP-2026-000001", html_adm)
        self.assertIn("ARM-2026-000001", html_adm)
        self.assertIn("ARM-2026-000002", html_adm)

        # Validación: ambos montos en 0 rechazados
        r_bad = self.client.post("/admin/procesos/ahorros", data={
            "id_config": "ARP-2026-000001",
            "concepto": "Movimiento vacío",
            "gasto_cuadrillas_ahora": "0",
            "perdida_reproceso_ahora": "0",
        })
        self.assertEqual(r_bad.status_code, 200)
        self.assertIn("distinto de 0", r_bad.get_data(as_text=True))

        # Crear movimiento nuevo (ARM-2026-000003) con ajuste negativo (resta)
        r_new = self.client.post("/admin/procesos/ahorros", data={
            "id_config": "ARP-2026-000001",
            "concepto": "Optimización rutas combustible",
            "gasto_cuadrillas_ahora": "-5400.00",
            "perdida_reproceso_ahora": "-4000.00",
        }, follow_redirects=False)
        self.assertEqual(r_new.status_code, 302)
        self.assertEqual(self.estado_bd["ahorro_movimientos"][-1][0], "ARM-2026-000003")
        self.assertEqual(self.estado_bd["ahorro_movimientos"][-1][3], Decimal("-5400.00"))

        # Editar movimiento existente
        r_ed = self.client.post("/admin/procesos/ahorros/ARM-2026-000003/editar", data={
            "id_config": "ARP-2026-000001",
            "concepto": "Optimización rutas combustible ajustada",
            "gasto_cuadrillas_ahora": "-6000.00",
            "perdida_reproceso_ahora": "-4000.00",
        }, follow_redirects=False)
        self.assertEqual(r_ed.status_code, 302)
        m3 = next(m for m in self.estado_bd["ahorro_movimientos"] if m[0] == "ARM-2026-000003")
        self.assertEqual(m3[3], Decimal("-6000.00"))

        # 2. Reporte #7 conectado a Config + Movimientos, sin tarjetas, tabla resumida + botón detalle + barras al lado
        r7 = self.client.get("/reportes/7")
        self.assertEqual(r7.status_code, 200)
        html7 = r7.get_data(as_text=True)
        self.assertNotIn('id="kpis"', html7)
        self.assertNotIn('class="kpis"', html7)
        self.assertIn("rep7-grid", html7)
        self.assertIn("Resumen financiero (totales)", html7)
        self.assertIn("Ver detalle completo", html7)
        self.assertIn("Ver solo totales", html7)
        self.assertIn('id="graf"', html7)
        self.assertIn("img/logo.png", html7)
        self.assertIn("rep-print-barra", html7)
        self.assertIn("/admin/procesos/ahorros", html7)
        self.assertIn("ARP-2026-000001", html7)
        self.assertIn("ARM-2026-000003", html7)

        # Eliminar movimiento de prueba
        r_del = self.client.post("/admin/procesos/ahorros/ARM-2026-000003/eliminar", follow_redirects=False)
        self.assertEqual(r_del.status_code, 302)
        self.assertFalse(any(m[0] == "ARM-2026-000003" for m in self.estado_bd["ahorro_movimientos"]))

    def test_reporte8_emergencias_comun_maquinaria_y_rio_ulua(self):
        # Preparar 3 tipos de emergencias: RIO_ULUA (EMR-2026-000001), MAQUINARIA (EMR-2026-000002), COMUN (EMR-2026-000003)
        self.estado_bd["emergencias"].extend([
            ("EMR-2026-000001", "RIO_ULUA", "Crecida histórica del Río Ulúa",
             datetime(2026, 12, 1, 8, 0), None, "Monterrey"),
            ("EMR-2026-000002", "MAQUINARIA", "Derrumbe de Noviembre",
             datetime(2026, 11, 11, 9, 0), datetime(2026, 11, 15, 17, 0), "Agua Blanca Sur"),
            ("EMR-2026-000003", "COMUN", "Huracán Sara",
             datetime(2026, 9, 12, 6, 0), datetime(2026, 9, 16, 18, 0), "Quebrada Seca"),
        ])
        self.estado_bd["maquinarias"].append(("MQR-2026-000001", "Retroexcavadora"))
        self.estado_bd["despliegues"].append(("MDS-2026-000001", "EMR-2026-000002", "MQR-2026-000001", 2))
        self.estado_bd["registro_rio_ulua"].extend([
            ("RUA-2026-000001", "EMR-2026-000001", "USR-2026-000008",
             datetime(2026, 7, 1, 8, 0), Decimal("11.85"), Decimal("10.00")),
            ("RUA-2026-000002", "EMR-2026-000001", "USR-2026-000008",
             datetime(2026, 10, 1, 8, 0), Decimal("8.90"), Decimal("10.00")),
        ])
        self.estado_bd["categorias"].append(("CAT-2026-000026", "Emergencia Climatica", "Alta", "DEP-2026-000005"))
        self.estado_bd["actividades"].extend([
            ("ACT-2026-000010", datetime(2026, 11, 11, 13, 0), "En proceso"),
            ("ACT-2026-000011", datetime(2026, 9, 12, 10, 0), "Terminado"),
        ])
        self.estado_bd["incidencias"].extend([
            ("INC-2026-000010", "USR-2026-000008", "EMR-2026-000002", "ACT-2026-000010",
             "DEP-2026-000005", "CAT-2026-000026", "ZON-2026-000001",
             Decimal("15.417800"), Decimal("-87.788500"), "Sector quebrada",
             "Deslizamiento de talud", "En proceso", datetime(2026, 11, 11, 13, 0)),
            ("INC-2026-000011", "USR-2026-000009", "EMR-2026-000003", "ACT-2026-000011",
             "DEP-2026-000005", "CAT-2026-000026", "ZON-2026-000002",
             Decimal("15.414200"), Decimal("-87.794600"), "Paso vehicular",
             "Lluvias intensas por Huracán Sara", "Terminado", datetime(2026, 9, 12, 10, 0)),
        ])
        self.estado_bd["incidencias_fotos"].extend([
            ("IFT-2026-000010", "INC-2026-000010", "uploads/Derrumbe.PNG"),
            ("IFT-2026-000011", "INC-2026-000011", "uploads/Lluvias.PNG"),
        ])

        reportes, maqs, rios = datos.listar_reporte8_emergencias_bd()
        self.assertEqual(len(reportes), 4)  # 2 incidencias + 2 registros Río Ulúa
        self.assertIn("EMR-2026-000002", maqs)
        self.assertEqual(maqs["EMR-2026-000002"][0]["unidades"], 2)
        self.assertIn("EMR-2026-000001", rios)
        self.assertEqual(len(rios["EMR-2026-000001"]["puntos"]), 2)

        self.assertEqual(self._login("admin", "carlos.mendoza").status_code, 302)
        r8 = self.client.get("/reportes/8")
        self.assertEqual(r8.status_code, 200)
        html8 = r8.get_data(as_text=True)

        # Basado en v4: modal de detalle individual, paginado, los 3 tipos, fotos, maquinaria, gráfico del río y formato de impresión oficial
        self.assertIn("img/logo.png", html8)
        self.assertIn("rep-print-barra", html8)
        self.assertIn('id="detalle-modal"', html8)
        self.assertIn('id="sec-maq"', html8)
        self.assertIn('id="sec-rio"', html8)
        self.assertIn('id="paginacion"', html8)
        self.assertIn("POR_PAGINA = 10", html8)
        self.assertIn("Hurac\\u00e1n Sara", html8)
        self.assertIn("Derrumbe de Noviembre", html8)
        self.assertIn("RUA-2026-000001", html8)
        self.assertIn("/static/uploads/Derrumbe.PNG", html8)
        self.assertIn("/static/uploads/Lluvias.PNG", html8)

    def test_validaciones_pdf_y_errores_reportados(self):
        # 1. Usuarios: rechaza correo solo números, dominio solo números y nombre/apellido con números
        self.assertEqual(self._login("admin", "carlos.mendoza").status_code, 302)
        r_u1 = self.client.post("/admin/procesos/usuarios", data={
            "rol": "Inspector",
            "nombre": "Carlos123",
            "apellido": "Mejia!",
            "correo": "123456@gmail.com",
            "usuario": "carlos.num",
            "clave": "Password123",
        })
        self.assertEqual(r_u1.status_code, 200)
        h_u1 = r_u1.get_data(as_text=True)
        self.assertIn("solo puede contener letras", h_u1)
        self.assertIn("únicamente por números", h_u1)

        _, err_dom = datos.validar_correo_com("juan@12345.com")
        self.assertIsNotNone(err_dom)

        # 2. Inventario: unidad de medida es catálogo cerrado (<select>) y rechaza valores libres
        html_inv = self.client.get("/admin/procesos/inventario").get_data(as_text=True)
        self.assertIn('<select id="unidad_medida" name="unidad_medida"', html_inv)
        r_inv_bad = self.client.post("/admin/procesos/inventario", data={
            "nombre": "Clavos de acero",
            "presentacion_cantidad": "5.00",
            "unidad_medida": "CAJITAS_RARAS",
        })
        self.assertEqual(r_inv_bad.status_code, 200)
        self.assertIn("catálogo cerrado", r_inv_bad.get_data(as_text=True))

        # 3. Entrada #3 (Denuncia): departamento bloqueado (no editable), valida nombre, teléfono 8 dígitos y coords
        html_pet = self.client.get("/peticiones/nueva").get_data(as_text=True)
        self.assertIn('id="depto_vista"', html_pet)
        self.assertNotIn('<select id="id_departamento"', html_pet)

        r_den_bad = self.client.post("/peticiones/nueva", data={
            "id_categoria": "CAT-2026-000011",
            "id_zona": "ZON-2026-000001",
            "id_departamento": "DEP-2026-000001",  # intento de cambiar depto (debe ignorarse)
            "nombre_denunciante": "Juan 999",
            "contacto": "12345",  # no son 8 dígitos
            "lat": "0.000000",
            "lng": "0.000000",
            "referencia": "123",
            "descripcion": "corto",
        })
        self.assertEqual(r_den_bad.status_code, 200)
        h_den = r_den_bad.get_data(as_text=True)
        self.assertIn("solo puede contener letras", h_den)
        self.assertIn("8 dígitos", h_den)
        self.assertIn("perímetro municipal", h_den)
        self.assertIn("al menos 10 caracteres", h_den)

        # Al guardar denuncia válida, ignora cualquier id_departamento alterado y usa el de la categoría
        r_den_ok = self.client.post("/peticiones/nueva", data={
            "id_categoria": "CAT-2026-000011",  # Obras Públicas -> DEP-2026-000003
            "id_zona": "ZON-2026-000001",
            "id_departamento": "DEP-2026-000001",  # manipulado -> debe ignorarse
            "nombre_denunciante": "María Elena Flores",
            "contacto": "99602879",
            "lat": "15.401900",
            "lng": "-87.795800",
            "referencia": "Barrio El Centro frente al parque",
            "descripcion": "Bache profundo en la calle principal afectando vehículos",
        })
        self.assertEqual(r_den_ok.status_code, 302)
        den_creada = self.estado_bd["denuncias"][-1]
        self.assertEqual(den_creada[5], "DEP-2026-000003")  # departamento derivado de categoría
        self.assertEqual(den_creada[7], "9960-2879")

        # 4. Entrada #1 (Incidencia): rechaza foto vacía 0 KB, extensión .txt, descripción < 20 chars y sin foto
        self.client.get("/salir")
        self._login("inspector", "mateo.vargas")
        r_inc_txt = self.client.post("/inspector/nueva", data={
            "es_emergencia": "no",
            "id_categoria": "CAT-2026-000011",
            "id_zona": "ZON-2026-000001",
            "lat": "15.401900",
            "lng": "-87.795800",
            "referencia": "Frente a la escuela central",
            "descripcion": "Descripción válida de prueba con más de veinte caracteres.",
            "fotos": [(io.BytesIO(b"no-imagen"), "mal.txt")],
        }, content_type="multipart/form-data")
        self.assertEqual(r_inc_txt.status_code, 200)
        self.assertIn(".jpg o .png", r_inc_txt.get_data(as_text=True))

        r_inc_0kb = self.client.post("/inspector/nueva", data={
            "es_emergencia": "no",
            "id_categoria": "CAT-2026-000011",
            "id_zona": "ZON-2026-000001",
            "lat": "15.401900",
            "lng": "-87.795800",
            "referencia": "Frente a la escuela central",
            "descripcion": "Descripción válida de prueba con más de veinte caracteres.",
            "fotos": [(io.BytesIO(b""), "vacia.jpg")],
        }, content_type="multipart/form-data")
        self.assertEqual(r_inc_0kb.status_code, 200)
        self.assertIn("vacío (0 KB)", r_inc_0kb.get_data(as_text=True))

        # 5. Entrada #2 (Orden de trabajo): rechaza instrucciones < 10 chars y cantidad fuera de rango
        self.client.get("/salir")
        self._login("empleado", "valeria.herrera")
        r_odt_bad = self.client.post("/empleado/actividad/ACT-2026-000001/orden-trabajo", data={
            "id_cuadrilla": "CUA-2026-000001",
            "instrucciones": "Corto",
            "descripcion": "1234567",
            "material_id": ["INV-2026-000001"],
            "material_cantidad": ["50000"],
        })
        self.assertEqual(r_odt_bad.status_code, 200)
        h_odt = r_odt_bad.get_data(as_text=True)
        self.assertIn("al menos 10 caracteres", h_odt)
        self.assertIn("texto descriptivo válido", h_odt)
        self.assertIn("entre 1 y 10,000", h_odt)


if __name__ == "__main__":
    unittest.main()
