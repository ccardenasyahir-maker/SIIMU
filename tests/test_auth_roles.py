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
    1: "Ordenamiento Territorial",
    2: "Justicia",
    3: "Obras Públicas",
    4: "Aseo Urbano",
    5: "Unidad Ambiental",
    6: "Gerencia de Proyectos",
    7: "Administracion",
    8: "Inspectores",
}


def crear_estado_bd_prueba():
    usuarios = [
        (1, "Administrador", "Carlos", "Mendoza", "carlos.mendoza@ejemplo.com", 7),
        (2, "Jefe Ordenamiento Territorial", "Sofía", "Ramírez", "sofia.ramirez@ejemplo.com", 1),
        (3, "Jefe Justicia", "Fernando", "Castillo", "fernando.castillo@ejemplo.com", 2),
        (4, "Jefe Obras Públicas", "Valeria", "Herrera", "valeria.herrera@ejemplo.com", 3),
        (5, "Jefe Aseo Urbano", "Andrés", " Morales", "andres.morales@ejemplo.com", 4),
        (6, "Jefe Unidad Ambiental", "Lucía", "Gómez", "lucia.gomez@ejemplo.com", 5),
        (7, "Jefe Gerencia de Proyectos", "Diego", "Navarro", "diego.navarro@ejemplo.com", 6),
        (8, "Inspector", "Mateo", "Vargas", "mateo.vargas@ejemplo.com", 8),
        (9, "Inspector", "Camila", "Flores", "camila.flores@ejemplo.com", 8),
        (10, "Inspector", "Javier", "Reyes", "javier.reyes@ejemplo.com", 8),
        (11, "Inspector", "Isabella", "Cruz", "isabella.cruz@ejemplo.com", 8),
        (12, "Inspector", "Sebastián", "Ortiz", "sebastian.ortiz@ejemplo.com", 8),
    ]
    credenciales = [
        (1, 1, "carlos.mendoza", "123456"),
        (2, 2, "sofia.ramirez", "123456"),
        (3, 3, "fernando.castillo", "123456"),
        (4, 4, "valeria.herrera", "123456"),
        (5, 5, "andres.morales", generate_password_hash("123456")),  # prueba hash Werkzeug
        (6, 6, "lucia.gomez", "123456"),
        (7, 7, "diego.navarro", "123456"),
        (8, 8, "mateo.vargas", "123456"),
        (9, 9, "camila.flores", "123456"),
        (10, 10, "javier.reyes", "123456"),
        (11, 11, "isabella.cruz", "123456"),
        (12, 12, "sebastian.ortiz", "123456"),
    ]
    return {"usuarios": usuarios, "credenciales": credenciales}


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

        # Apartados permitidos
        for ruta in ("/panel", "/mapa", "/rutas", "/peticiones", "/dashboards", "/reportes/1", "/historial", "/incidencia/001"):
            self.assertEqual(self.client.get(ruta).status_code, 200, ruta)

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

        # Permitidos (R001 pertenece al inspector_id=8, Mateo Vargas)
        for ruta in ("/mapa", "/inspector/nueva", "/inspector/rutas", "/inspector/ruta/R001/visita"):
            self.assertEqual(self.client.get(ruta).status_code, 200, ruta)

        # Bloqueados: admin y empleado
        for ruta in ("/dashboards", "/reportes/1", "/rutas", "/peticiones", "/incidencia/001", "/empleado/registros"):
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
            self.assertEqual(self.client.get("/inspector/rutas").status_code, 403)
            self.assertEqual(self.client.get("/empleado/registros").status_code, 200)

        # Aislamiento entre departamentos: Obras Públicas (001) vs Aseo Urbano (002)
        self.client.get("/salir")
        self._login("empleado", "valeria.herrera")
        self.assertEqual(self.client.get("/empleado/incidencia/001").status_code, 200)
        self.assertEqual(self.client.get("/empleado/incidencia/002").status_code, 403)

    def test_ciudadano_sin_credenciales_y_sin_consultar_bd(self):
        # Incluso si la BD falla, el ciudadano puede entrar al apartado restringido
        with patch("db.conexion", side_effect=db.ErrorConexionBD("BD desconectada")):
            resp = self.client.post(
                "/login/ciudadano",
                data={"nombre": "María Fernanda López", "identidad": "0801-1990-12345"},
                follow_redirects=False,
            )
            self.assertEqual(resp.status_code, 302)
            self.assertEqual(self.client.get("/mapa").status_code, 200)

            api_resp = self.client.get("/api/incidencias")
            self.assertEqual(api_resp.status_code, 200)
            items = api_resp.get_json()
            self.assertTrue(len(items) > 0)
            self.assertNotIn("prioridad", items[0])
            self.assertNotIn("inspector", items[0])
            self.assertNotIn("por_auditar", items[0])

            # Bloqueado en cualquier apartado interno
            for ruta in ("/dashboards", "/reportes/1", "/rutas", "/peticiones", "/inspector/nueva", "/empleado/registros"):
                self.assertEqual(self.client.get(ruta).status_code, 403, ruta)

    def test_revalidacion_sesion_al_cambiar_rol_en_bd(self):
        self.assertEqual(self._login("admin", "carlos.mendoza").status_code, 302)
        self.assertEqual(self.client.get("/dashboards").status_code, 200)

        # Si RRHH cambia el rol en SQL de Administrador -> Inspector, la sesión previa se invalida
        self.estado_bd["usuarios"][0] = (1, "Inspector", "Carlos", "Mendoza", "carlos.mendoza@ejemplo.com", 8)
        resp = self.client.get("/dashboards")
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(resp.headers["Location"].endswith("/"))

    def test_error_conexion_bd_en_login_no_rompe_pantalla(self):
        with patch("db.conexion", side_effect=db.ErrorConexionBD("Timeout Monster ASP")):
            resp = self._login("admin", "carlos.mendoza")
            self.assertEqual(resp.status_code, 200)
            self.assertIn("No se pudo conectar con la base de datos", resp.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
