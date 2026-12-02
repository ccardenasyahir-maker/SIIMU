# SIIMU - Sistema de Inspección de Incidencias y Mantenimiento Urbano

Maqueta de interfaces (sin base de datos). Los datos de ejemplo están en `datos.py`.

## Cómo correrlo (VS Code)
1. Abrir esta carpeta en VS Code.
2. Terminal: `pip install -r requirements.txt`
3. Terminal: `python app.py`
4. Abrir http://127.0.0.1:5000

## Usuarios de prueba
| Rol | Usuario | Contraseña |
|---|---|---|
| Administrador | admin1 | admin123 |
| Inspector | inspector1 | insp123 |
| Empleado (Obras Públicas) | jefe_obras | jefe123 |
| Empleado (Aseo Urbano) | jefe_aseo | jefe123 |
| Inspectores 2 y 3 | inspector2, inspector3 | insp123 |
| Ciudadano | cualquier nombre + identidad de 13 dígitos (ej. 0801-1990-12345) | - |

## Probar desde el celular
Con el celular en la misma red Wi-Fi: `flask run --host=0.0.0.0` y abrir `http://IP-DE-LA-PC:5000`.
El botón "Usar mi ubicación" solo funciona en HTTPS o en localhost; en HTTP por red local el navegador lo bloquea (se puede marcar el punto tocando el mapa).

## Estructura
- `app.py`: rutas y sesión por rol.
- `datos.py`: datos de ejemplo. Es lo único que se cambia cuando exista la base de datos.
- `templates/`: pantallas HTML.
- `static/`: estilos, JavaScript e imágenes. El escudo de la alcaldía está en `static/img/logo.png` (se puede reemplazar).
- `reportes/`: los 8 reportes (HTML independientes). Se abren desde Admin > Reportes. Hoy usan datos de ejemplo propios; con la base de datos se reemplaza el arreglo `DATOS` de cada uno.
- `static/uploads/`: aquí irán las fotos de las incidencias (paso 3).

## Nota
Los cambios se guardan en memoria mientras el servidor corre. Al reiniciarlo vuelven los datos de ejemplo de `datos.py`.

## Avance
- [x] Paso 1: base común (selección de rol, login, mapa con pins, estilos)
- [x] Paso 2: Administrador (mapa con ficha y filtros, rutas, peticiones, dashboards, historial)
- [x] Paso 3: Inspector (reportar incidencia con foto, tablero de rutas, registrar visitas y auditorías)
- [x] Reportes: selección de los 8 reportes dentro del apartado del admin (antes Dashboards)
- [x] Paso 4: Empleado (asignar personal, contrarreporte, registros)
- [ ] Paso 5: Ciudadano completo
