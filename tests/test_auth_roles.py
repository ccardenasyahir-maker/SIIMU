"""
Pruebas de autenticación contra SQL Server (simulando las filas exactas de Correcciones.sql)
y validación estricta de roles por cada apartado de SIIMU.
"""

from contextlib import contextmanager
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
    return {
        "usuarios": usuarios,
        "credenciales": credenciales,
        "categorias": categorias,
        "maquinarias": maquinarias,
        "cuadrillas": cuadrillas,
        "zonas": zonas,
        "emergencias": emergencias,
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
            self._resultados = [(did, nom, "#FF8C32") for did, nom in sorted(DEPARTAMENTOS_SQL.items())]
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
        elif "insert into dbo.maquinarias" in q:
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
        elif "from dbo.emergencias order by id desc" in q:
            self._resultados = sorted(self.estado["emergencias"], key=lambda x: x[0], reverse=True)
        elif "from dbo.emergencias where id = ?" in q:
            eid = params[0]
            e = next((x for x in self.estado["emergencias"] if x[0] == eid), None)
            self._resultados = [e] if e else []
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
            "/admin/procesos/ahorros", "/admin/procesos/categorias", "/admin/procesos/cuadrillas",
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

        # Incluso si la BD falla, el ciudadano entra directo al mapa con GET sin formulario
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
            self.assertNotIn("prioridad", items[0])
            self.assertNotIn("inspector", items[0])
            self.assertNotIn("por_auditar", items[0])

            # Bloqueado en cualquier apartado interno
            for ruta in ("/dashboards", "/reportes/1", "/rutas", "/peticiones", "/admin/procesos", "/admin/procesos/usuarios", "/inspector/nueva", "/empleado/registros"):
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


if __name__ == "__main__":
    unittest.main()
