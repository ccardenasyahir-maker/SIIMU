-- ==========================================
-- 1. CATÁLOGOS Y TABLAS BASE
-- ==========================================

CREATE TABLE Departamentos (
    id INT IDENTITY(1,1) PRIMARY KEY,
    Nombre VARCHAR(150) NOT NULL,
    Codigod_de_color VARCHAR(50) NOT NULL
);

INSERT INTO Departamentos (Nombre, Codigod_de_color)
VALUES
    ('Ordenamiento Territorial', '#6477F5'),
    ('Justicia', '#F3C600'),
    ('Obras Públicas', '#E10646'),
    ('Aseo Urbano', '#22A7F0'),
    ('Unidad Ambiental', '#2E9E4B'),
    ('Gerencia de Proyectos', '#A855F7'),
    ('Administracion', '#64748B'),
    ('Inspectores', '#F97316');

Select * From Departamentos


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

INSERT INTO Usuarios (Rol, Nombre, Apellido, Correo, id_Departamento)
VALUES
    -- 1 Administrador
    ('Administrador', 'Carlos', 'Mendoza', 'carlos.mendoza@ejemplo.com', 7),

    -- 1 por cada tipo de Jefe
    ('Jefe Ordenamiento Territorial', 'Sofía', 'Ramírez', 'sofia.ramirez@ejemplo.com', 1),
    ('Jefe Justicia', 'Fernando', 'Castillo', 'fernando.castillo@ejemplo.com', 2),
    ('Jefe Obras Públicas', 'Valeria', 'Herrera', 'valeria.herrera@ejemplo.com', 3),
    ('Jefe Aseo Urbano', 'Andrés', ' Morales', 'andres.morales@ejemplo.com', 4),
    ('Jefe Unidad Ambiental', 'Lucía', 'Gómez', 'lucia.gomez@ejemplo.com', 5),
    ('Jefe Gerencia de Proyectos', 'Diego', 'Navarro', 'diego.navarro@ejemplo.com', 6),

    -- 5 Inspectores
    ('Inspector', 'Mateo', 'Vargas', 'mateo.vargas@ejemplo.com', 8),
    ('Inspector', 'Camila', 'Flores', 'camila.flores@ejemplo.com', 8),
    ('Inspector', 'Javier', 'Reyes', 'javier.reyes@ejemplo.com', 8),
    ('Inspector', 'Isabella', 'Cruz', 'isabella.cruz@ejemplo.com', 8),
    ('Inspector', 'Sebastián', 'Ortiz', 'sebastian.ortiz@ejemplo.com', 8);

    select * from Usuarios

    CREATE TABLE Credenciales (
    id INT IDENTITY(1,1) PRIMARY KEY,
    id_Usuario INT NOT NULL UNIQUE,
    Usuario VARCHAR(120) NOT NULL UNIQUE,
    Contraseña VARCHAR(255) NOT NULL,
    CONSTRAINT fk_credenciales_usuario
        FOREIGN KEY (id_Usuario) REFERENCES Usuarios (id)
);

INSERT INTO Credenciales (id_Usuario, Usuario, Contraseña)
VALUES
    -- 1 Administrador
    (1, 'carlos.mendoza', '123456'),

    -- 6 Jefes de Departamento
    (2, 'sofia.ramirez', '123456'),
    (3, 'fernando.castillo', '123456'),
    (4, 'valeria.herrera', '123456'),
    (5, 'andres.morales', '123456'),
    (6, 'lucia.gomez', '123456'),
    (7, 'diego.navarro', '123456'),

    -- 5 Inspectores
    (8, 'mateo.vargas', '123456'),
    (9, 'camila.flores', '123456'),
    (10, 'javier.reyes', '123456'),
    (11, 'isabella.cruz', '123456'),
    (12, 'sebastian.ortiz', '123456');

    select * from Credenciales