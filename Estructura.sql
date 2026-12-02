-- ==========================================
-- 1. CATÁLOGOS Y TABLAS BASE
-- ==========================================

CREATE TABLE Departamentos (
    id INT IDENTITY(1,1) PRIMARY KEY,
    Nombre VARCHAR(150) NOT NULL,
    Codigod_de_color VARCHAR(50) NOT NULL
);

CREATE TABLE Usuarios (
    id INT IDENTITY(1,1) PRIMARY KEY,
    Rol VARCHAR(100) NOT NULL,
    Nombre VARCHAR(120) NOT NULL,
    Apellido VARCHAR(120) NOT NULL,
    Correo VARCHAR(180) NOT NULL,
    id_Departamento INT NOT NULL,
    CONSTRAINT fk_usuarios_departamento
        FOREIGN KEY (id_Departamento) REFERENCES Departamentos (id)
);

CREATE TABLE Credenciales (
    id INT PRIMARY KEY,
    Usuario VARCHAR(120) NOT NULL,
    Contraseña VARCHAR(255) NOT NULL,
    CONSTRAINT fk_credenciales_usuario
        FOREIGN KEY (id) REFERENCES Usuarios (id)
);

CREATE TABLE Actividad (
    id INT IDENTITY(1,1) PRIMARY KEY,
    Nombre VARCHAR(150) NOT NULL,
    fecha_creación DATETIME2,
    Estado VARCHAR(50) NOT NULL
);

CREATE TABLE Zonas (
    id INT IDENTITY(1,1) PRIMARY KEY,
    Nombre VARCHAR(150) NOT NULL
);

CREATE TABLE Categorias (
    id INT IDENTITY(1,1) PRIMARY KEY,
    Nombre VARCHAR(150) NOT NULL,
    Prioridad VARCHAR(50) NOT NULL
);

CREATE TABLE Cuadrillas (
    id INT IDENTITY(1,1) PRIMARY KEY,
    Nombre VARCHAR(150)
);

CREATE TABLE Inventario (
    id INT IDENTITY(1,1) PRIMARY KEY,
    Nombre VARCHAR(150),
    Unidad_medida VARCHAR(50),
    cantidad INT
);

CREATE TABLE Maquinarias (
    id INT IDENTITY(1,1) PRIMARY KEY,
    Modelo VARCHAR(150) NOT NULL
);

CREATE TABLE Emergencias (
    id INT IDENTITY(1,1) PRIMARY KEY,
    nombre_evento VARCHAR(200) NOT NULL,
    fecha_inicio DATE NOT NULL,
    fecha_fin DATE,
    zona_vulnerable_afectada VARCHAR(200)
);

CREATE TABLE Registro_Rio_Ulua (
    id INT IDENTITY(1,1) PRIMARY KEY,
    anio INT NOT NULL,
    cota_maxima_m DECIMAL(10, 2) NOT NULL,
    nivel_alerta_m DECIMAL(10, 2) NOT NULL
);

CREATE TABLE Ahorros_Consolidados (
    id INT IDENTITY(1,1) PRIMARY KEY,
    anio_periodo VARCHAR(50) NOT NULL,
    salarios_estimado DECIMAL(14, 2) NOT NULL,
    salarios_real DECIMAL(14, 2) NOT NULL,
    combustible_estimado DECIMAL(14, 2) NOT NULL,
    combustible_real DECIMAL(14, 2) NOT NULL,
    vehiculos_estimado DECIMAL(14, 2) NOT NULL,
    vehiculos_real DECIMAL(14, 2) NOT NULL,
    costo_reprocesos_est DECIMAL(14, 2) NOT NULL,
    costo_reprocesos_real DECIMAL(14, 2) NOT NULL,
    viajes_antes_est INT NOT NULL,
    viajes_antes_real INT NOT NULL,
    viajes_con_siimu_est INT NOT NULL,
    viajes_con_siimu_real INT NOT NULL,
    ahorro_bruto_est DECIMAL(14, 2) NOT NULL,
    ahorro_bruto_real DECIMAL(14, 2) NOT NULL,
    costo_siimu_est DECIMAL(14, 2) NOT NULL,
    costo_siimu_real DECIMAL(14, 2) NOT NULL
);

-- ==========================================
-- 2. TABLAS OPERATIVAS Y RELACIONALES
-- ==========================================

CREATE TABLE Incidencias (
    id INT IDENTITY(1,1) PRIMARY KEY,
    id_inspector INT NOT NULL,
    id_emergencia INT NOT NULL,
    id_actividad INT NOT NULL,
    id_departamento INT NOT NULL,
    id_categoria INT NOT NULL,
    id_zona INT,
    Coordenadas FLOAT NOT NULL,
    Referencia VARCHAR(255),
    Descripción VARCHAR(MAX),
    Fotos VARCHAR(255),
    Estado VARCHAR(50),
    fecha DATETIME2,
    CONSTRAINT fk_incidencias_inspector
        FOREIGN KEY (id_inspector) REFERENCES Usuarios (id),
    CONSTRAINT fk_incidencias_emergencia
        FOREIGN KEY (id_emergencia) REFERENCES Emergencias (id),
    CONSTRAINT fk_incidencias_actividad
        FOREIGN KEY (id_actividad) REFERENCES Actividad (id),
    CONSTRAINT fk_incidencias_departamento
        FOREIGN KEY (id_departamento) REFERENCES Departamentos (id),
    CONSTRAINT fk_incidencias_categoria
        FOREIGN KEY (id_categoria) REFERENCES Categorias (id),
    CONSTRAINT fk_incidencias_zona
        FOREIGN KEY (id_zona) REFERENCES Zonas (id)
);

CREATE TABLE Denuncias (
    id INT IDENTITY(1,1) PRIMARY KEY,
    fecha DATETIME2 NOT NULL,
    id_actividad INT NOT NULL,
    id_categoria INT NOT NULL,
    id_zona INT NOT NULL,
    id_departamento INT NOT NULL,
    Nombre_denunciante VARCHAR(150),
    Contacto VARCHAR(150),
    Coordenadas FLOAT NOT NULL,
    Referencia VARCHAR(255),
    Descripción VARCHAR(MAX),
    Estado VARCHAR(50),
    CONSTRAINT fk_denuncias_actividad
        FOREIGN KEY (id_actividad) REFERENCES Actividad (id),
    CONSTRAINT fk_denuncias_categoria
        FOREIGN KEY (id_categoria) REFERENCES Categorias (id),
    CONSTRAINT fk_denuncias_zona
        FOREIGN KEY (id_zona) REFERENCES Zonas (id),
    CONSTRAINT fk_denuncias_departamento
        FOREIGN KEY (id_departamento) REFERENCES Departamentos (id)
);

CREATE TABLE Orden_trabajo (
    id INT IDENTITY(1,1) PRIMARY KEY,
    id_actividad INT NOT NULL,
    fecha DATETIME2 NOT NULL,
    id_encargado INT NOT NULL,
    id_cuadrilla INT NOT NULL,
    Instrucciones VARCHAR(MAX),
    Descripción VARCHAR(MAX),
    Estado VARCHAR(50),
    CONSTRAINT fk_orden_actividad
        FOREIGN KEY (id_actividad) REFERENCES Actividad (id),
    CONSTRAINT fk_orden_encargado
        FOREIGN KEY (id_encargado) REFERENCES Usuarios (id),
    CONSTRAINT fk_orden_cuadrilla
        FOREIGN KEY (id_cuadrilla) REFERENCES Cuadrillas (id)
);

CREATE TABLE Materiales_Usados (
    id INT IDENTITY(1,1) PRIMARY KEY,
    id_Orden INT NOT NULL,
    Id_inventario INT,
    cantidad INT,
    CONSTRAINT fk_materiales_orden
        FOREIGN KEY (id_Orden) REFERENCES Orden_trabajo (id),
    CONSTRAINT fk_materiales_inventario
        FOREIGN KEY (Id_inventario) REFERENCES Inventario (id)
);

CREATE TABLE Auditorias (
    id INT IDENTITY(1,1) PRIMARY KEY,
    fecha DATETIME2 NOT NULL,
    id_actividad INT NOT NULL,
    id_inspector INT NOT NULL,
    Foto VARCHAR(255),
    Estado VARCHAR(50),
    Observación FLOAT NOT NULL,
    CONSTRAINT fk_auditorias_actividad
        FOREIGN KEY (id_actividad) REFERENCES Actividad (id),
    CONSTRAINT fk_auditorias_inspector
        FOREIGN KEY (id_inspector) REFERENCES Usuarios (id)
);

CREATE TABLE Maquinaria_desplegadas (
    id INT IDENTITY(1,1) PRIMARY KEY,
    id_emergencia INT NOT NULL,
    id_maquinaria INT NOT NULL,
    unidades_desplegadas INT NOT NULL,
    CONSTRAINT fk_maq_desplegadas_emergencia
        FOREIGN KEY (id_emergencia) REFERENCES Emergencias (id),
    CONSTRAINT fk_maq_desplegadas_maquinaria
        FOREIGN KEY (id_maquinaria) REFERENCES Maquinarias (id)
);

USE db81302;
GO

-- ==========================================
-- 1. CATÁLOGOS Y TABLAS BASE (10 registros c/u)
-- ==========================================

INSERT INTO Departamentos (Nombre, Codigod_de_color) VALUES
('Obras Públicas', '#1E88E5'),
('Gestión Ambiental', '#43A047'),
('Prevención y Riesgos', '#E53935'),
('Mantenimiento Vial', '#FB8C00'),
('Servicios Municipales', '#8E24AA'),
('Agua y Saneamiento', '#00ACC1'),
('Control Urbano', '#6D4C41'),
('Logística y Flota', '#3949AB'),
('Auditoría Interna', '#546E7A'),
('Atención Ciudadana', '#00897B');

INSERT INTO Usuarios (Rol, Nombre, Apellido, Correo, id_Departamento) VALUES
('Inspector', 'Carlos', 'Mejía', 'c.mejia@municipio.hn', 1),
('Inspector', 'María', 'López', 'm.lopez@municipio.hn', 2),
('Coordinador', 'José', 'Martínez', 'j.martinez@municipio.hn', 3),
('Encargado', 'Ana', 'Hernández', 'a.hernandez@municipio.hn', 4),
('Inspector', 'Luis', 'Flores', 'l.flores@municipio.hn', 5),
('Supervisor', 'Sofía', 'Castro', 's.castro@municipio.hn', 6),
('Inspector', 'Diego', 'Reyes', 'd.reyes@municipio.hn', 7),
('Encargado', 'Elena', 'Morales', 'e.morales@municipio.hn', 8),
('Auditor', 'Fernando', 'Gómez', 'f.gomez@municipio.hn', 9),
('Operador', 'Valeria', 'Pineda', 'v.pineda@municipio.hn', 10);

INSERT INTO Credenciales (id, Usuario, Contraseña) VALUES
(1, 'cmejia', 'hash_pass_01'),
(2, 'mlopez', 'hash_pass_02'),
(3, 'jmartinez', 'hash_pass_03'),
(4, 'ahernandez', 'hash_pass_04'),
(5, 'lflores', 'hash_pass_05'),
(6, 'scastro', 'hash_pass_06'),
(7, 'dreyes', 'hash_pass_07'),
(8, 'emorales', 'hash_pass_08'),
(9, 'fgomez', 'hash_pass_09'),
(10, 'vpineda', 'hash_pass_10');

INSERT INTO Actividad (Nombre, fecha_creación, Estado) VALUES
('Limpieza de tragantes', '2026-01-10 08:00:00', 'Activa'),
('Bacheo de calle principal', '2026-01-12 09:30:00', 'Activa'),
('Inspección de bordos', '2026-01-15 07:45:00', 'Activa'),
('Poda de árboles en riesgo', '2026-01-18 10:15:00', 'En proceso'),
('Reparación de tubería', '2026-01-20 11:00:00', 'Activa'),
('Desazolve de canaletas', '2026-01-22 08:20:00', 'Completada'),
('Revisión de alumbrado y vía', '2026-01-25 14:00:00', 'Activa'),
('Control de residuos sólidos', '2026-01-28 06:50:00', 'Activa'),
('Evaluación de zona vulnerable', '2026-02-01 09:00:00', 'Activa'),
('Mantenimiento de cunetas', '2026-02-04 13:30:00', 'Activa');

INSERT INTO Zonas (Nombre) VALUES
('Sector Norte'),
('Sector Sur'),
('Sector Este'),
('Sector Oeste'),
('Centro Histórico'),
('Ribera del Río Ulúa'),
('Colonia Modelo'),
('Barrio Las Palmas'),
('Zona Industrial'),
('Sector Chamelecón');

INSERT INTO Categorias (Nombre, Prioridad) VALUES
('Inundación', 'Alta'),
('Bache profundo', 'Media'),
('Desbordamiento', 'Crítica'),
('Árbol caído', 'Alta'),
('Fuga de agua', 'Alta'),
('Acumulación de basura', 'Media'),
('Derrumbe menor', 'Alta'),
('Obstrucción vial', 'Media'),
('Riesgo estructural', 'Crítica'),
('Falta de señalización', 'Baja');

INSERT INTO Cuadrillas (Nombre) VALUES
('Cuadrilla Alfa'),
('Cuadrilla Bravo'),
('Cuadrilla Charlie'),
('Cuadrilla Delta'),
('Cuadrilla Eco'),
('Cuadrilla Foxtrot'),
('Cuadrilla Golf'),
('Cuadrilla Hotel'),
('Cuadrilla India'),
('Cuadrilla Juliet');

INSERT INTO Inventario (Nombre, Unidad_medida, cantidad) VALUES
('Asfalto frío', 'Sacos', 250),
('Cemento gris', 'Bolsas', 400),
('Tubo PVC 6 pulgadas', 'Unidades', 85),
('Machete de acero', 'Unidades', 60),
('Pala cuadrada', 'Unidades', 75),
('Cinta de precaución', 'Rollos', 120),
('Arena de río', 'Metros cúbicos', 180),
('Grava triturada', 'Metros cúbicos', 160),
('Chaleco reflectivo', 'Unidades', 90),
('Bomba achicadora', 'Unidades', 12);

INSERT INTO Maquinarias (Modelo) VALUES
('Retroexcavadora Caterpillar 420F'),
('Volqueta Freightliner M2'),
('Motoniveladora John Deere 670G'),
('Cargador Frontal Komatsu WA200'),
('Compactadora Vibratoria Dynapac'),
('Camión Cisterna Isuzu NPR'),
('Excavadora Hidráulica Hyundai HX220'),
('Camión Grúa Hino 500'),
('Bobcat S650'),
('Motobomba Diésel Multiquip');

INSERT INTO Emergencias (nombre_evento, fecha_inicio, fecha_fin, zona_vulnerable_afectada) VALUES
('Crecida Río Ulúa Invierno 2026', '2026-06-01', '2026-06-18', 'Ribera del Río Ulúa'),
('Lluvias intensas Sector Norte', '2026-06-10', '2026-06-15', 'Sector Norte'),
('Anegamiento Chamelecón', '2026-07-03', '2026-07-09', 'Sector Chamelecón'),
('Deslizamiento ladera Sur', '2026-07-14', '2026-07-20', 'Sector Sur'),
('Frente frío y vientos', '2026-08-02', '2026-08-05', 'Centro Histórico'),
('Saturación drenajes Este', '2026-08-19', '2026-08-23', 'Sector Este'),
('Crece repentina quebrada', '2026-09-05', '2026-09-10', 'Barrio Las Palmas'),
('Inundación vial Oeste', '2026-09-18', '2026-09-21', 'Sector Oeste'),
('Emergencia sanitaria pluvial', '2026-10-01', '2026-10-07', 'Colonia Modelo'),
('Alerta preventiva crecida Ulúa', '2026-11-02', NULL, 'Ribera del Río Ulúa');

INSERT INTO Registro_Rio_Ulua (anio, cota_maxima_m, nivel_alerta_m) VALUES
(2017, 7.80, 7.00),
(2018, 8.15, 7.00),
(2019, 6.95, 7.00),
(2020, 9.40, 7.00),
(2021, 7.35, 7.00),
(2022, 8.60, 7.00),
(2023, 7.10, 7.00),
(2024, 8.85, 7.00),
(2025, 7.65, 7.00),
(2026, 8.20, 7.00);

INSERT INTO Ahorros_Consolidados (
    anio_periodo, salarios_estimado, salarios_real,
    combustible_estimado, combustible_real, vehiculos_estimado, vehiculos_real,
    costo_reprocesos_est, costo_reprocesos_real, viajes_antes_est, viajes_antes_real,
    viajes_con_siimu_est, viajes_con_siimu_real, ahorro_bruto_est, ahorro_bruto_real,
    costo_siimu_est, costo_siimu_real
) VALUES
('2026-Ene', 50000.00, 46500.00, 22000.00, 19200.00, 18000.00, 16500.00, 8000.00, 5200.00, 300, 295, 180, 172, 12000.00, 10600.00, 3000.00, 2800.00),
('2026-Feb', 50000.00, 47000.00, 21500.00, 18900.00, 18000.00, 16200.00, 7500.00, 4900.00, 290, 288, 175, 170, 11500.00, 10000.00, 3000.00, 2800.00),
('2026-Mar', 52000.00, 48200.00, 23000.00, 20100.00, 18500.00, 16900.00, 8200.00, 5100.00, 310, 305, 185, 179, 13200.00, 11600.00, 3000.00, 2800.00),
('2026-Abr', 52000.00, 48000.00, 24000.00, 21000.00, 19000.00, 17100.00, 8500.00, 5400.00, 320, 315, 190, 184, 14000.00, 12000.00, 3000.00, 2800.00),
('2026-May', 54000.00, 49500.00, 25000.00, 21800.00, 19500.00, 17500.00, 9000.00, 5700.00, 340, 330, 200, 192, 15000.00, 13000.00, 3200.00, 2900.00),
('2026-Jun', 56000.00, 51000.00, 27000.00, 23400.00, 21000.00, 18800.00, 9500.00, 6000.00, 360, 355, 210, 205, 16500.00, 14200.00, 3200.00, 2900.00),
('2026-Jul', 56000.00, 50800.00, 26500.00, 22900.00, 20500.00, 18400.00, 9200.00, 5800.00, 350, 342, 205, 198, 16000.00, 13900.00, 3200.00, 2900.00),
('2026-Ago', 55000.00, 50200.00, 25500.00, 22100.00, 20000.00, 18000.00, 8800.00, 5500.00, 335, 330, 198, 191, 15200.00, 13200.00, 3200.00, 2900.00),
('2026-Sep', 54000.00, 49600.00, 24500.00, 21300.00, 19500.00, 17600.00, 8400.00, 5300.00, 325, 320, 192, 186, 14500.00, 12500.00, 3200.00, 2900.00),
('2026-Oct', 55000.00, 50000.00, 25000.00, 21700.00, 20000.00, 17900.00, 8600.00, 5400.00, 330, 326, 195, 189, 14800.00, 12800.00, 3200.00, 2900.00);

-- ==========================================
-- 2. TABLAS OPERATIVAS Y RELACIONALES (10 registros c/u)
-- ==========================================

INSERT INTO Incidencias (
    id_inspector, id_emergencia, id_actividad, id_departamento, id_categoria,
    id_zona, Coordenadas, Referencia, Descripción, Fotos, Estado, fecha
) VALUES
(1, 1, 1, 1, 1, 1, 15.5042, 'Frente a parque central', 'Agua acumulada en calzada', NULL, 'Abierta', '2026-06-02 08:15:00'),
(2, 2, 2, 2, 2, 2, 15.4890, 'Boulevard principal km 3', 'Bache de consideración en carril derecho', NULL, 'En atención', '2026-06-11 10:20:00'),
(3, 3, 3, 3, 3, 10, 15.4621, 'Bordo norte sector A', 'Nivel de agua cerca del borde', NULL, 'Crítica', '2026-07-04 06:40:00'),
(5, 4, 4, 5, 4, 2, 15.4755, 'Avenida hacia colina', 'Rama grande obstruyendo paso peatonal', NULL, 'Resuelta', '2026-07-15 15:10:00'),
(1, 5, 5, 6, 5, 5, 15.5060, '2da calle esquina 4ta ave', 'Fuga visible en tubería principal', NULL, 'En atención', '2026-08-03 09:05:00'),
(2, 6, 6, 2, 6, 3, 15.5123, 'Mercado zonal este', 'Desechos acumulados en cuneta', NULL, 'Resuelta', '2026-08-20 11:45:00'),
(7, 7, 7, 7, 7, 8, 15.4934, 'Ladera barrio Las Palmas', 'Pequeño deslizamiento de tierra', NULL, 'Abierta', '2026-09-06 16:00:00'),
(5, 8, 8, 4, 8, 4, 15.5180, 'Salida oeste', 'Tráfico lento por trabajos en vía', NULL, 'En atención', '2026-09-19 07:30:00'),
(1, 9, 9, 3, 9, 7, 15.4998, 'Pasaje 4 Colonia Modelo', 'Grieta en muro perimetral', NULL, 'Abierta', '2026-10-02 12:10:00'),
(2, 10, 10, 1, 10, 6, 15.5250, 'Acceso a bordo del Ulúa', 'Falta señal preventiva de crecida', NULL, 'Abierta', '2026-11-03 08:50:00');

INSERT INTO Denuncias (
    fecha, id_actividad, id_categoria, id_zona, id_departamento,
    Nombre_denunciante, Contacto, Coordenadas, Referencia, Descripción, Estado
) VALUES
('2026-02-10 09:00:00', 1, 6, 1, 2, 'Pedro Ramírez', '9911-2233', 15.5011, 'Frente a escuela', 'Basura dejada en la acera', 'Registrada'),
('2026-02-14 14:20:00', 2, 2, 2, 4, 'Lucía Mendoza', '9822-3344', 15.4877, 'Cruce semáforo sur', 'Bache daña vehículos bajos', 'En revisión'),
('2026-02-19 11:10:00', 5, 5, 3, 6, 'Roberto Castro', '9733-4455', 15.5105, 'Calle del comercio', 'Fuga constante desde ayer', 'Asignada'),
('2026-03-03 16:45:00', 4, 4, 4, 5, 'Carmen Zelaya', '9644-5566', 15.5150, 'Parque vecinal oeste', 'Árbol inclinado sobre cerco', 'Atendida'),
('2026-03-11 08:30:00', 6, 1, 5, 1, 'Jorge Dubón', '9555-6677', 15.5050, 'Centro cuadra 5', 'Drenaje tapado al llover', 'Resuelta'),
('2026-03-20 13:15:00', 8, 6, 6, 2, 'Sandra Rivera', '9466-7788', 15.5220, 'Ribera sector 2', 'Quema de desechos cerca del río', 'En revisión'),
('2026-04-02 10:05:00', 7, 8, 7, 4, 'Mario Castellanos', '9377-8899', 15.4980, 'Entrada Colonia Modelo', 'Escombros bloquean medio carril', 'Asignada'),
('2026-04-15 17:00:00', 9, 7, 8, 3, 'Diana Orellana', '9288-9900', 15.4912, 'Calleón Las Palmas', 'Tierra deslizada tras lluvia', 'Registrada'),
('2026-05-01 07:50:00', 10, 10, 9, 7, 'Héctor Valladares', '9199-0011', 15.5300, 'Zona industrial norte', 'Señal caída en cruce', 'Atendida'),
('2026-05-18 15:40:00', 1, 1, 10, 1, 'Karla Banegas', '9010-2030', 15.4650, 'Chamelecón sector B', 'Canal obstruido por maleza', 'En revisión');

INSERT INTO Orden_trabajo (
    id_actividad, fecha, id_encargado, id_cuadrilla, Instrucciones, Descripción, Estado
) VALUES
(1, '2026-06-02 09:00:00', 4, 1, 'Limpiar rejillas y extraer lodo', 'Limpieza de tragantes en Sector Norte', 'En ejecución'),
(2, '2026-06-11 11:00:00', 8, 2, 'Aplicar asfalto frío y compactar', 'Reparación de bache en boulevard', 'Completada'),
(3, '2026-07-04 07:30:00', 4, 3, 'Reforzar bordo y colocar sacos', 'Protección preventiva en bordo', 'Completada'),
(4, '2026-07-15 16:00:00', 8, 4, 'Cortar rama y retirar restos', 'Despeje de vía por árbol caído', 'Completada'),
(5, '2026-08-03 10:00:00', 4, 5, 'Cerrar válvula y cambiar tramo', 'Reparación de fuga de agua', 'En ejecución'),
(6, '2026-08-20 12:30:00', 8, 6, 'Recolectar residuos y lavar zona', 'Limpieza de canaletas y residuos', 'Completada'),
(7, '2026-09-06 16:30:00', 4, 7, 'Retirar material deslizado', 'Limpieza de derrumbe menor', 'Pendiente'),
(8, '2026-09-19 08:15:00', 8, 8, 'Señalizar y liberar carril', 'Liberación de obstrucción vial', 'Completada'),
(9, '2026-10-02 13:00:00', 4, 9, 'Inspeccionar muro y apuntalar', 'Evaluación de riesgo estructural', 'Pendiente'),
(10, '2026-11-03 09:30:00', 8, 10, 'Instalar nueva señal preventiva', 'Colocación de señalización vial', 'En ejecución');

INSERT INTO Materiales_Usados (id_Orden, Id_inventario, cantidad) VALUES
(1, 5, 6),
(2, 1, 25),
(3, 2, 40),
(4, 4, 4),
(5, 3, 5),
(6, 6, 3),
(7, 7, 10),
(8, 9, 8),
(9, 8, 12),
(10, 10, 2);

INSERT INTO Auditorias (
    fecha, id_actividad, id_inspector, Foto, Estado, Observación
) VALUES
('2026-06-05 10:00:00', 1, 1, NULL, 'Aprobada', 95.0),
('2026-06-14 11:30:00', 2, 2, NULL, 'Aprobada', 90.0),
('2026-07-07 09:15:00', 3, 3, NULL, 'Aprobada', 98.5),
('2026-07-18 14:00:00', 4, 5, NULL, 'Observada', 78.0),
('2026-08-06 10:45:00', 5, 1, NULL, 'Aprobada', 92.0),
('2026-08-23 15:20:00', 6, 2, NULL, 'Aprobada', 94.0),
('2026-09-09 08:40:00', 7, 7, NULL, 'Pendiente', 70.0),
('2026-09-22 13:10:00', 8, 5, NULL, 'Aprobada', 91.5),
('2026-10-05 11:00:00', 9, 1, NULL, 'Observada', 75.0),
('2026-11-06 10:25:00', 10, 2, NULL, 'Aprobada', 93.0);

INSERT INTO Maquinaria_desplegadas (
    id_emergencia, id_maquinaria, unidades_desplegadas
) VALUES
(1, 1, 3),
(1, 2, 5),
(2, 10, 4),
(3, 7, 2),
(4, 3, 2),
(5, 8, 1),
(6, 4, 2),
(7, 5, 1),
(8, 6, 3),
(10, 9, 2);


select * from Incidencias
