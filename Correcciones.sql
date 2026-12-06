-- ==========================================
-- 1. CATÁLOGOS Y TABLAS BASE
-- ==========================================

CREATE TABLE Departamentos (
    id VARCHAR(30) PRIMARY KEY, -- ej. DEP-2026-000001
    Nombre VARCHAR(150) NOT NULL,
    Codigod_de_color VARCHAR(50) NOT NULL
);

INSERT INTO Departamentos (id, Nombre, Codigod_de_color)
VALUES
    ('DEP-2026-000001', 'Ordenamiento Territorial', '#6477F5'),
    ('DEP-2026-000002', 'Justicia', '#F3C600'),
    ('DEP-2026-000003', 'Obras Públicas', '#E10646'),
    ('DEP-2026-000004', 'Aseo Urbano', '#22A7F0'),
    ('DEP-2026-000005', 'Unidad Ambiental', '#2E9E4B'),
    ('DEP-2026-000006', 'Gerencia de Proyectos', '#A855F7'),
    ('DEP-2026-000007', 'Administracion', '#64748B'),
    ('DEP-2026-000008', 'Inspectores', '#F97316');


CREATE TABLE Usuarios (
    id VARCHAR(30) PRIMARY KEY, -- ej. USR-2026-000001
    Rol VARCHAR(100) NOT NULL,
    Nombre VARCHAR(120) NOT NULL,
    Apellido VARCHAR(120) NOT NULL,
    Correo VARCHAR(180) NOT NULL,
    id_Departamento VARCHAR(30) NOT NULL,
    CONSTRAINT fk_usuarios_departamento
        FOREIGN KEY (id_Departamento) REFERENCES Departamentos (id)
);

INSERT INTO Usuarios (id, Rol, Nombre, Apellido, Correo, id_Departamento)
VALUES
    -- 1 Administrador
    ('USR-2026-000001', 'Administrador', 'Carlos', 'Mendoza', 'carlos.mendoza@ejemplo.com', 'DEP-2026-000007'),

    -- 1 por cada tipo de Jefe
    ('USR-2026-000002', 'Jefe Ordenamiento Territorial', 'Sofía', 'Ramírez', 'sofia.ramirez@ejemplo.com', 'DEP-2026-000001'),
    ('USR-2026-000003', 'Jefe Justicia', 'Fernando', 'Castillo', 'fernando.castillo@ejemplo.com', 'DEP-2026-000002'),
    ('USR-2026-000004', 'Jefe Obras Públicas', 'Valeria', 'Herrera', 'valeria.herrera@ejemplo.com', 'DEP-2026-000003'),
    ('USR-2026-000005', 'Jefe Aseo Urbano', 'Andrés', 'Morales', 'andres.morales@ejemplo.com', 'DEP-2026-000004'),
    ('USR-2026-000006', 'Jefe Unidad Ambiental', 'Lucía', 'Gómez', 'lucia.gomez@ejemplo.com', 'DEP-2026-000005'),
    ('USR-2026-000007', 'Jefe Gerencia de Proyectos', 'Diego', 'Navarro', 'diego.navarro@ejemplo.com', 'DEP-2026-000006'),

    -- 5 Inspectores
    ('USR-2026-000008', 'Inspector', 'Mateo', 'Vargas', 'mateo.vargas@ejemplo.com', 'DEP-2026-000008'),
    ('USR-2026-000009', 'Inspector', 'Camila', 'Flores', 'camila.flores@ejemplo.com', 'DEP-2026-000008'),
    ('USR-2026-000010', 'Inspector', 'Javier', 'Reyes', 'javier.reyes@ejemplo.com', 'DEP-2026-000008'),
    ('USR-2026-000011', 'Inspector', 'Isabella', 'Cruz', 'isabella.cruz@ejemplo.com', 'DEP-2026-000008'),
    ('USR-2026-000012', 'Inspector', 'Sebastián', 'Ortiz', 'sebastian.ortiz@ejemplo.com', 'DEP-2026-000008');


CREATE TABLE Credenciales (
    id VARCHAR(30) PRIMARY KEY, -- ej. CRD-2026-000001
    id_Usuario VARCHAR(30) NOT NULL UNIQUE,
    Usuario VARCHAR(120) NOT NULL UNIQUE,
    Contraseña VARCHAR(255) NOT NULL,
    CONSTRAINT fk_credenciales_usuario
        FOREIGN KEY (id_Usuario) REFERENCES Usuarios (id)
);

INSERT INTO Credenciales (id, id_Usuario, Usuario, Contraseña)
VALUES
    -- 1 Administrador
    ('CRD-2026-000001', 'USR-2026-000001', 'carlos.mendoza', '123456'),

    -- 6 Jefes de Departamento
    ('CRD-2026-000002', 'USR-2026-000002', 'sofia.ramirez', '123456'),
    ('CRD-2026-000003', 'USR-2026-000003', 'fernando.castillo', '123456'),
    ('CRD-2026-000004', 'USR-2026-000004', 'valeria.herrera', '123456'),
    ('CRD-2026-000005', 'USR-2026-000005', 'andres.morales', '123456'),
    ('CRD-2026-000006', 'USR-2026-000006', 'lucia.gomez', '123456'),
    ('CRD-2026-000007', 'USR-2026-000007', 'diego.navarro', '123456'),

    -- 5 Inspectores
    ('CRD-2026-000008', 'USR-2026-000008', 'mateo.vargas', '123456'),
    ('CRD-2026-000009', 'USR-2026-000009', 'camila.flores', '123456'),
    ('CRD-2026-000010', 'USR-2026-000010', 'javier.reyes', '123456'),
    ('CRD-2026-000011', 'USR-2026-000011', 'isabella.cruz', '123456'),
    ('CRD-2026-000012', 'USR-2026-000012', 'sebastian.ortiz', '123456');


CREATE TABLE Zonas (
    id VARCHAR(30) PRIMARY KEY, -- ej. ZON-2026-000001
    Nombre VARCHAR(150) NOT NULL
);

INSERT INTO Zonas (id, Nombre)
VALUES
    ('ZON-2026-000001', 'Centro'),
    ('ZON-2026-000002', 'Quebrada Seca'),
    ('ZON-2026-000003', 'Berlín'),
    ('ZON-2026-000004', 'Suazo Córdoba'),
    ('ZON-2026-000005', 'Palermo City'),
    ('ZON-2026-000006', 'Corocol'),
    ('ZON-2026-000007', 'Bendeck'),
    ('ZON-2026-000008', 'Esperanza de Jesús'),
    ('ZON-2026-000009', 'San Jorge'),
    ('ZON-2026-000010', '3 de Abril'),
    ('ZON-2026-000011', '2 de Marzo'),
    ('ZON-2026-000012', 'Agua Blanca Sur'),
    ('ZON-2026-000013', 'El Bálsamo'),
    ('ZON-2026-000014', 'La Mina'),
    ('ZON-2026-000015', 'La Sarrosa'),
    ('ZON-2026-000016', 'Guaymitas'),
    ('ZON-2026-000017', 'La Guacamaya'),
    ('ZON-2026-000018', 'Urraco Pueblo'),
    ('ZON-2026-000019', 'Monterrey'),
    ('ZON-2026-000020', 'Amapa');


CREATE TABLE Categorias (
    id VARCHAR(30) PRIMARY KEY, -- ej. CAT-2026-000001
    Nombre VARCHAR(150) NOT NULL,
    Prioridad VARCHAR(50) NOT NULL,
    id_Departamento VARCHAR(30) NOT NULL,
    CONSTRAINT fk_categorias_departamento
        FOREIGN KEY (id_Departamento) REFERENCES Departamentos (id)
);

INSERT INTO Categorias (id, Nombre, Prioridad, id_Departamento)
VALUES
    -- 1. Ordenamiento Territorial
    ('CAT-2026-000001', 'Construcción sin permiso', 'Media', 'DEP-2026-000001'),
    ('CAT-2026-000002', 'Invasión de espacio público', 'Alta', 'DEP-2026-000001'),
    ('CAT-2026-000003', 'Lote baldío', 'Media', 'DEP-2026-000001'),
    ('CAT-2026-000004', 'Modificación no autorizada de fachada o cerco', 'Baja', 'DEP-2026-000001'),
    ('CAT-2026-000005', 'Rótulo o valla sin permiso', 'Baja', 'DEP-2026-000001'),

    -- 2. Justicia
    ('CAT-2026-000006', 'Ruido excesivo', 'Media', 'DEP-2026-000002'),
    ('CAT-2026-000007', 'Venta en vía pública', 'Media', 'DEP-2026-000002'),
    ('CAT-2026-000008', 'Conflicto vecinal', 'Media', 'DEP-2026-000002'),
    ('CAT-2026-000009', 'Animales sueltos o agresivos en vía pública', 'Media', 'DEP-2026-000002'),
    ('CAT-2026-000010', 'Uso indebido de vía o estacionamiento problemático', 'Baja', 'DEP-2026-000002'),

    -- 3. Obras Públicas
    ('CAT-2026-000011', 'Bache', 'Alta', 'DEP-2026-000003'),
    ('CAT-2026-000012', 'Calle dañada', 'Alta', 'DEP-2026-000003'),
    ('CAT-2026-000013', 'Alcantarilla / fuga de agua', 'Alta', 'DEP-2026-000003'),
    ('CAT-2026-000014', 'Alumbrado público dañado', 'Media', 'DEP-2026-000003'),
    ('CAT-2026-000015', 'Acera o cuneta quebrada', 'Media', 'DEP-2026-000003'),
    ('CAT-2026-000016', 'Señalización vial dañada o faltante', 'Media', 'DEP-2026-000003'),

    -- 4. Aseo Urbano
    ('CAT-2026-000017', 'Basura acumulada', 'Alta', 'DEP-2026-000004'),
    ('CAT-2026-000018', 'Basurero clandestino', 'Alta', 'DEP-2026-000004'),
    ('CAT-2026-000019', 'Contenedor dañado', 'Media', 'DEP-2026-000004'),
    ('CAT-2026-000020', 'Escombros o maleza en vía pública', 'Media', 'DEP-2026-000004'),
    ('CAT-2026-000021', 'Falta de recolección en ruta', 'Media', 'DEP-2026-000004'),

    -- 5. Unidad Ambiental
    ('CAT-2026-000022', 'Árbol caído o en riesgo', 'Alta', 'DEP-2026-000005'),
    ('CAT-2026-000023', 'Quema', 'Alta', 'DEP-2026-000005'),
    ('CAT-2026-000024', 'Contaminación de río o quebrada', 'Alta', 'DEP-2026-000005'),
    ('CAT-2026-000025', 'Poda inadecuada o tala sin permiso', 'Media', 'DEP-2026-000005'),
    ('CAT-2026-000026', 'Emergencia Climatica', 'Alta', 'DEP-2026-000005'),
    ('CAT-2026-000027', 'Malos olores o foco de contaminación ambiental', 'Media', 'DEP-2026-000005'),

    -- 6. Gerencia de Proyectos
    ('CAT-2026-000028', 'Obra en ejecución', 'Baja', 'DEP-2026-000006'),
    ('CAT-2026-000029', 'Obra retrasada', 'Media', 'DEP-2026-000006'),
    ('CAT-2026-000030', 'Solicitud de proyecto', 'Baja', 'DEP-2026-000006'),
    ('CAT-2026-000031', 'Falta de señalización o seguridad en obra municipal', 'Alta', 'DEP-2026-000006');


CREATE TABLE Actividad (
    id VARCHAR(30) PRIMARY KEY, -- ej. ACT-2026-000001
    fecha_creacion DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    estado VARCHAR(50) NOT NULL
);


CREATE TABLE Emergencias (
    id VARCHAR(30) PRIMARY KEY, -- ej. EME-2026-000001
    tipo VARCHAR(20) NOT NULL,  -- 'COMUN', 'MAQUINARIA', 'RIO_ULUA'
    nombre_evento VARCHAR(150) NOT NULL,
    fecha_inicio DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    fecha_fin DATETIME2 NULL,
    zona_vulnerable_afectada VARCHAR(150) NULL,
    CONSTRAINT chk_emergencias_tipo
        CHECK (tipo IN ('COMUN', 'MAQUINARIA', 'RIO_ULUA'))
);


CREATE TABLE Maquinarias (
    id VARCHAR(30) PRIMARY KEY, -- ej. MAQ-2026-000001
    modelo VARCHAR(150) NOT NULL
);


CREATE TABLE Maquinarias_desplegadas (
    id VARCHAR(30) PRIMARY KEY, -- ej. MDS-2026-000001
    id_emergencia VARCHAR(30) NOT NULL,
    id_maquinaria VARCHAR(30) NOT NULL,
    unidades_desplegadas INT NOT NULL,
    CONSTRAINT fk_maq_desp_emergencia
        FOREIGN KEY (id_emergencia) REFERENCES Emergencias (id),
    CONSTRAINT fk_maq_desp_maquinaria
        FOREIGN KEY (id_maquinaria) REFERENCES Maquinarias (id)
);

select * from Emergencias
CREATE TABLE Registro_Rio_Ulua (
    id VARCHAR(30) PRIMARY KEY, -- ej. RUA-2026-000001
    id_emergencia VARCHAR(30) NOT NULL,
    id_inspector VARCHAR(30) NOT NULL,
    fecha_registro DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    cota_max_m DECIMAL(6,2) NOT NULL,
    nivel_alerta_m DECIMAL(6,2) NOT NULL,
    CONSTRAINT fk_rio_ulua_emergencia
        FOREIGN KEY (id_emergencia) REFERENCES Emergencias (id),
    CONSTRAINT fk_rio_ulua_inspector
        FOREIGN KEY (id_inspector) REFERENCES Usuarios (id)
);
select * from Inventario
INSERT INTO Registro_Rio_Ulua (
    id,
    id_emergencia,
    id_inspector,
    fecha_registro,
    cota_max_m,
    nivel_alerta_m
)
VALUES
    ('RUA-2026-000001', 'EMR-2026-000001', 'USR-2026-000015', '2024-10-01 08:00:00',  8.45, 10.00),
    ('RUA-2026-000002', 'EMR-2026-000001', 'USR-2026-000015', '2025-01-01 08:00:00',  5.20, 10.00),
    ('RUA-2026-000003', 'EMR-2026-000001', 'USR-2026-000015', '2025-04-01 08:00:00',  12.80, 10.00),
    ('RUA-2026-000004', 'EMR-2026-000001', 'USR-2026-000015', '2025-07-01 08:00:00',  7.35, 10.00),
    ('RUA-2026-000005', 'EMR-2026-000001', 'USR-2026-000015', '2025-10-01 08:00:00', 11.60, 10.00),
    ('RUA-2026-000006', 'EMR-2026-000001', 'USR-2026-000015', '2026-01-01 08:00:00',  6.95, 10.00),
    ('RUA-2026-000007', 'EMR-2026-000001', 'USR-2026-000015', '2026-04-01 08:00:00',  7.40, 10.00),
    ('RUA-2026-000008', 'EMR-2026-000001', 'USR-2026-000015', '2026-07-01 08:00:00',  11.85, 10.00),
    ('RUA-2026-000009', 'EMR-2026-000001', 'USR-2026-000015', '2026-10-01 08:00:00', 8.90, 10.00);



select * from usuarios
CREATE TABLE Inventario (
    id VARCHAR(30) PRIMARY KEY, -- ej. INV-2026-000001
    Nombre VARCHAR(150) NOT NULL,
    Presentacion_cantidad DECIMAL(10,2) NOT NULL DEFAULT 1,
    Unidad_medida VARCHAR(50) NOT NULL
);

INSERT INTO Inventario (id, Nombre, Presentacion_cantidad, Unidad_medida)
VALUES
    ('INV-2026-000001', 'Cemento Portland gris', 50.00, 'KG'),
    ('INV-2026-000002', 'Mezcla asfáltica en frío', 1.00, 'M3'),
    ('INV-2026-000003', 'Mezcla asfáltica en caliente', 1.00, 'M3'),
    ('INV-2026-000004', 'Emulsión asfáltica de liga', 200.00, 'L'),
    ('INV-2026-000005', 'Imprimante asfáltico', 20.00, 'L'),
    ('INV-2026-000006', 'Arena de río lavada', 1.00, 'M3'),
    ('INV-2026-000007', 'Grava triturada 3/4', 1.00, 'M3'),
    ('INV-2026-000008', 'Material selecto / base granular', 1.00, 'M3'),
    ('INV-2026-000009', 'Piedra cuarta / balastre', 1.00, 'M3'),
    ('INV-2026-000010', 'Varilla corrugada #3 (3/8)', 6.00, 'M'),
    ('INV-2026-000011', 'Varilla corrugada #4 (1/2)', 6.00, 'M'),
    ('INV-2026-000012', 'Alambre de amarre #16', 25.00, 'KG'),
    ('INV-2026-000013', 'Aditivo acelerante de fraguado', 20.00, 'L'),
    ('INV-2026-000014', 'Sellador de grietas asfáltico', 18.00, 'L'),
    ('INV-2026-000015', 'Cal hidratada para estabilización', 25.00, 'KG');


CREATE TABLE Cuadrillas (
    id VARCHAR(30) PRIMARY KEY, -- ej. CUA-2026-000001
    Nombre VARCHAR(150) NOT NULL
);

INSERT INTO Cuadrillas (id, Nombre)
VALUES
    ('CUA-2026-000001', 'Cuadrilla de Bacheo #1'),
    ('CUA-2026-000002', 'Cuadrilla de Bacheo #2'),
    ('CUA-2026-000003', 'Cuadrilla de Drenajes y Cunetas'),
    ('CUA-2026-000004', 'Cuadrilla de Pavimento y Concreto'),
    ('CUA-2026-000005', 'Cuadrilla de Respuesta Rápida Vial');


-- ==========================================
-- 2. TABLAS OPERATIVAS Y RELACIONALES
-- ==========================================

CREATE TABLE Denuncias (
    id VARCHAR(30) PRIMARY KEY, -- ej. DEN-2026-000001
    fecha DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    id_actividad VARCHAR(30) NOT NULL,
    id_categoria VARCHAR(30) NOT NULL,
    id_zona VARCHAR(30) NOT NULL,
    id_departamento VARCHAR(30) NOT NULL,
    Nombre_denunciante VARCHAR(150) NULL,
    Contacto VARCHAR(150) NULL,
    Latitud DECIMAL(9,6) NOT NULL,
    Longitud DECIMAL(9,6) NOT NULL,
    Referencia VARCHAR(255) NULL,
    Descripción VARCHAR(MAX) NULL,
    Estado VARCHAR(50) NOT NULL,
    CONSTRAINT fk_denuncias_actividad
        FOREIGN KEY (id_actividad) REFERENCES Actividad (id),
    CONSTRAINT fk_denuncias_categoria
        FOREIGN KEY (id_categoria) REFERENCES Categorias (id),
    CONSTRAINT fk_denuncias_zona
        FOREIGN KEY (id_zona) REFERENCES Zonas (id),
    CONSTRAINT fk_denuncias_departamento
        FOREIGN KEY (id_departamento) REFERENCES Departamentos (id)
);


CREATE TABLE Incidencias (
    id VARCHAR(30) PRIMARY KEY, -- ej. INC-2026-000001
    id_inspector VARCHAR(30) NOT NULL,
    id_emergencia VARCHAR(30) NULL,
    id_actividad VARCHAR(30) NOT NULL,
    id_departamento VARCHAR(30) NOT NULL,
    id_categoria VARCHAR(30) NOT NULL,
    id_zona VARCHAR(30) NULL,
    Latitud DECIMAL(9,6) NOT NULL,
    Longitud DECIMAL(9,6) NOT NULL,
    Referencia VARCHAR(255) NULL,
    Descripción VARCHAR(MAX) NULL,
    Estado VARCHAR(50) NOT NULL,
    fecha DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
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
select * from Denuncias

CREATE TABLE Incidencias_Fotos (
    id VARCHAR(30) PRIMARY KEY, -- ej. IFT-2026-000001
    id_incidencia VARCHAR(30) NOT NULL,
    ruta_archivo VARCHAR(255) NOT NULL,
    CONSTRAINT fk_incidencias_fotos_incidencia
        FOREIGN KEY (id_incidencia) REFERENCES Incidencias (id)
);


CREATE TABLE Orden_trabajo (
    id VARCHAR(30) PRIMARY KEY, -- ej. OT-2026-000001
    id_actividad VARCHAR(30) NOT NULL,
    fecha DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    id_encargado VARCHAR(30) NOT NULL,
    id_cuadrilla VARCHAR(30) NOT NULL,
    Instrucciones VARCHAR(MAX) NULL,
    Descripción VARCHAR(MAX) NULL,
    Estado VARCHAR(50) NOT NULL,
    CONSTRAINT fk_orden_actividad
        FOREIGN KEY (id_actividad) REFERENCES Actividad (id),
    CONSTRAINT fk_orden_encargado
        FOREIGN KEY (id_encargado) REFERENCES Usuarios (id),
    CONSTRAINT fk_orden_cuadrilla
        FOREIGN KEY (id_cuadrilla) REFERENCES Cuadrillas (id)
);


CREATE TABLE Materiales_Usados (
    id VARCHAR(30) PRIMARY KEY, -- ej. MUS-2026-000001
    id_orden VARCHAR(30) NOT NULL,
    id_inventario VARCHAR(30) NOT NULL,
    cantidad DECIMAL(10,2) NOT NULL,
    CONSTRAINT fk_materiales_orden
        FOREIGN KEY (id_orden) REFERENCES Orden_trabajo (id),
    CONSTRAINT fk_materiales_inventario
        FOREIGN KEY (id_inventario) REFERENCES Inventario (id)
);


CREATE TABLE Auditorias (
    id VARCHAR(30) PRIMARY KEY, -- ej. AUD-2026-000001
    fecha DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    id_actividad VARCHAR(30) NOT NULL,
    id_inspector VARCHAR(30) NOT NULL,
    Estado VARCHAR(50) NOT NULL,
    Observación VARCHAR(MAX) NULL,
    CONSTRAINT fk_auditorias_actividad
        FOREIGN KEY (id_actividad) REFERENCES Actividad (id),
    CONSTRAINT fk_auditorias_inspector
        FOREIGN KEY (id_inspector) REFERENCES Usuarios (id)
);
select * from Departamentos

CREATE TABLE Auditorias_Fotos (
    id VARCHAR(30) PRIMARY KEY, -- ej. AFT-2026-000001
    id_auditoria VARCHAR(30) NOT NULL,
    ruta_archivo VARCHAR(255) NOT NULL,
    CONSTRAINT fk_auditorias_fotos_auditoria
        FOREIGN KEY (id_auditoria) REFERENCES Auditorias (id)
);


CREATE TABLE Respuesta_Viejo (
    id VARCHAR(30) PRIMARY KEY, -- ej. RPV-2026-000001
    id_departamento VARCHAR(30) NOT NULL,
    tiempo_respuesta_horas DECIMAL(10,2) NOT NULL, -- ej. 168.00 = 1 semana
    CONSTRAINT fk_respuesta_viejo_departamento
        FOREIGN KEY (id_departamento) REFERENCES Departamentos (id)
);
INSERT INTO Respuesta_Viejo (
    id,
    id_departamento,
    tiempo_respuesta_horas
)
VALUES
    ('RPV-2026-000001', 'DEP-2026-000001', 246.50),
    ('RPV-2026-000002', 'DEP-2026-000002', 512.25),
    ('RPV-2026-000003', 'DEP-2026-000003', 894.75),
    ('RPV-2026-000004', 'DEP-2026-000004', 198.00),
    ('RPV-2026-000005', 'DEP-2026-000005', 1128.40),
    ('RPV-2026-000006', 'DEP-2026-000006', 675.80);

select * from Departamentos

CREATE TABLE Ahorro_Reprocesos_Config (
    id VARCHAR(30) PRIMARY KEY, -- ej. ARP-2026-000001
    anio INT NOT NULL,
    gasto_cuadrillas_base DECIMAL(12,2) NOT NULL,
    perdida_reproceso_base DECIMAL(12,2) NOT NULL,
    porcentaje_reduccion_obj DECIMAL(5,2) NOT NULL,
    costo_sistema_anual DECIMAL(12,2) NOT NULL,
    fecha_actualizacion DATETIME2 NOT NULL DEFAULT SYSDATETIME()
);


CREATE TABLE Ahorro_Reprocesos_Movimientos (
    id VARCHAR(30) PRIMARY KEY, -- ej. ARM-2026-000001
    id_config VARCHAR(30) NOT NULL,
    concepto VARCHAR(150) NOT NULL,
    gasto_cuadrillas_ahora DECIMAL(12,2) NOT NULL DEFAULT 0,
    perdida_reproceso_ahora DECIMAL(12,2) NOT NULL DEFAULT 0,
    fecha_registro DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    CONSTRAINT fk_ahorro_mov_config
        FOREIGN KEY (id_config) REFERENCES Ahorro_Reprocesos_Config (id)
);
-- 1. Valor base / plano (Estimado)
INSERT INTO Ahorro_Reprocesos_Config (
    id,
    anio,
    gasto_cuadrillas_base,
    perdida_reproceso_base,
    porcentaje_reduccion_obj,
    costo_sistema_anual
)
VALUES (
    'ARP-2026-000001',
    2026,
    3000000.00,
    600000.00,
    40.00,
    72000.00
);

-- 2. Movimientos que se van sumando al real
INSERT INTO Ahorro_Reprocesos_Movimientos (
    id,
    id_config,
    concepto,
    gasto_cuadrillas_ahora,
    perdida_reproceso_ahora
)
VALUES
    ('ARM-2026-000001', 'ARP-2026-000001', 'Ajuste salarios y combustibles', 15400.00, 0.00),
    ('ARM-2026-000002', 'ARP-2026-000001', 'Reprocesos adicionales registrados', 0.00, 24000.00);

CREATE TABLE Asignar_rutas (
    id VARCHAR(30) PRIMARY KEY,              -- ej. RUT-2026-000001
    id_inspector VARCHAR(30) NOT NULL,
    id_asignado_por VARCHAR(30) NOT NULL,    -- Jefe o Administrador que asigna
    tipo_ruta VARCHAR(20) NOT NULL,          -- 'DENUNCIA' o 'PROTOCOLO'
    id_denuncia VARCHAR(30) NULL,            -- Obligatorio si tipo_ruta = 'DENUNCIA'
    id_zona VARCHAR(30) NULL,                -- Obligatorio si tipo_ruta = 'PROTOCOLO' (o respaldo de zona)
    Latitud DECIMAL(9,6) NULL,               -- Opcional en 'PROTOCOLO'
    Longitud DECIMAL(9,6) NULL,              -- Opcional en 'PROTOCOLO'
    Instrucciones VARCHAR(MAX) NULL,
    fecha_programada DATETIME2 NULL,
    fecha_asignacion DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    Estado VARCHAR(50) NOT NULL DEFAULT 'Asignada',
    
    CONSTRAINT fk_rutas_inspector
        FOREIGN KEY (id_inspector) REFERENCES Usuarios (id),
    CONSTRAINT fk_rutas_asignado_por
        FOREIGN KEY (id_asignado_por) REFERENCES Usuarios (id),
    CONSTRAINT fk_rutas_denuncia
        FOREIGN KEY (id_denuncia) REFERENCES Denuncias (id),
    CONSTRAINT fk_rutas_zona
        FOREIGN KEY (id_zona) REFERENCES Zonas (id),

    CONSTRAINT chk_rutas_tipo
        CHECK (tipo_ruta IN ('DENUNCIA', 'PROTOCOLO')),

    CONSTRAINT chk_rutas_origen_segun_tipo
        CHECK (
            (tipo_ruta = 'DENUNCIA' AND id_denuncia IS NOT NULL)
            OR
            (tipo_ruta = 'PROTOCOLO' AND id_denuncia IS NULL AND id_zona IS NOT NULL)
        )
);
GO

-- Tabla para registrar el cierre / evidencia de rutas (especialmente PROTOCOLO)
CREATE TABLE Rutas_completas (
    id VARCHAR(30) PRIMARY KEY,              -- ej. RCP-2026-000001
    id_ruta VARCHAR(30) NOT NULL UNIQUE,     -- Conecta 1 a 1 con Asignar_rutas.id
    id_inspector VARCHAR(30) NOT NULL,
    Latitud DECIMAL(9,6) NOT NULL,
    Longitud DECIMAL(9,6) NOT NULL,
    Descripción VARCHAR(MAX) NULL,
    fecha_registro DATETIME2 NOT NULL DEFAULT SYSDATETIME(),

    CONSTRAINT fk_rutas_completas_ruta
        FOREIGN KEY (id_ruta) REFERENCES Asignar_rutas (id),
    CONSTRAINT fk_rutas_completas_inspector
        FOREIGN KEY (id_inspector) REFERENCES Usuarios (id)
);
GO

-- Tabla hija para múltiples fotos por registro en Rutas_completas
CREATE TABLE Rutas_completas_fotos (
    id VARCHAR(30) PRIMARY KEY,              -- ej. RCF-2026-000001
    id_ruta_completa VARCHAR(30) NOT NULL,
    ruta_archivo VARCHAR(255) NOT NULL,
    fecha_subida DATETIME2 NOT NULL DEFAULT SYSDATETIME(),

    CONSTRAINT fk_rcf_ruta_completa
        FOREIGN KEY (id_ruta_completa) REFERENCES Rutas_completas (id)
);
GO

select * from Asignar_rutas
select * from Actividad