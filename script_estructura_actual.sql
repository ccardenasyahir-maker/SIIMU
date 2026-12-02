USE [master]
GO
/****** Objeto: Database [db81302] Fecha de script: 1/12/2026 19:51:51 ******/
CREATE DATABASE [db81302]
 CONTAINMENT = NONE
 ON  PRIMARY 
( NAME = N'db81302', FILENAME = N'D:\Services\MSSQL\Data\db81302.mdf' , SIZE = 8192KB , MAXSIZE = 1048576KB , FILEGROWTH = 65536KB )
 LOG ON 
( NAME = N'db81302_log', FILENAME = N'D:\Services\MSSQL\Data\db81302_log.ldf' , SIZE = 8192KB , MAXSIZE = 5242880KB , FILEGROWTH = 65536KB )
 WITH CATALOG_COLLATION = DATABASE_DEFAULT, LEDGER = OFF
GO
ALTER DATABASE [db81302] SET COMPATIBILITY_LEVEL = 170
GO
IF (1 = FULLTEXTSERVICEPROPERTY('IsFullTextInstalled'))
begin
EXEC [db81302].[dbo].[sp_fulltext_database] @action = 'enable'
end
GO
ALTER DATABASE [db81302] SET ANSI_NULL_DEFAULT OFF 
GO
ALTER DATABASE [db81302] SET ANSI_NULLS OFF 
GO
ALTER DATABASE [db81302] SET ANSI_PADDING OFF 
GO
ALTER DATABASE [db81302] SET ANSI_WARNINGS OFF 
GO
ALTER DATABASE [db81302] SET ARITHABORT OFF 
GO
ALTER DATABASE [db81302] SET AUTO_CLOSE OFF 
GO
ALTER DATABASE [db81302] SET AUTO_SHRINK OFF 
GO
ALTER DATABASE [db81302] SET AUTO_UPDATE_STATISTICS ON 
GO
ALTER DATABASE [db81302] SET CURSOR_CLOSE_ON_COMMIT OFF 
GO
ALTER DATABASE [db81302] SET CURSOR_DEFAULT  GLOBAL 
GO
ALTER DATABASE [db81302] SET CONCAT_NULL_YIELDS_NULL OFF 
GO
ALTER DATABASE [db81302] SET NUMERIC_ROUNDABORT OFF 
GO
ALTER DATABASE [db81302] SET QUOTED_IDENTIFIER OFF 
GO
ALTER DATABASE [db81302] SET RECURSIVE_TRIGGERS OFF 
GO
ALTER DATABASE [db81302] SET  ENABLE_BROKER 
GO
ALTER DATABASE [db81302] SET AUTO_UPDATE_STATISTICS_ASYNC OFF 
GO
ALTER DATABASE [db81302] SET DATE_CORRELATION_OPTIMIZATION OFF 
GO
ALTER DATABASE [db81302] SET TRUSTWORTHY OFF 
GO
ALTER DATABASE [db81302] SET ALLOW_SNAPSHOT_ISOLATION OFF 
GO
ALTER DATABASE [db81302] SET PARAMETERIZATION SIMPLE 
GO
ALTER DATABASE [db81302] SET READ_COMMITTED_SNAPSHOT OFF 
GO
ALTER DATABASE [db81302] SET HONOR_BROKER_PRIORITY OFF 
GO
ALTER DATABASE [db81302] SET RECOVERY SIMPLE 
GO
ALTER DATABASE [db81302] SET  MULTI_USER 
GO
ALTER DATABASE [db81302] SET PAGE_VERIFY CHECKSUM  
GO
ALTER DATABASE [db81302] SET DB_CHAINING OFF 
GO
ALTER DATABASE [db81302] SET FILESTREAM( NON_TRANSACTED_ACCESS = OFF ) 
GO
ALTER DATABASE [db81302] SET TARGET_RECOVERY_TIME = 60 SECONDS 
GO
ALTER DATABASE [db81302] SET DELAYED_DURABILITY = DISABLED 
GO
ALTER DATABASE [db81302] SET OPTIMIZED_LOCKING = OFF 
GO
ALTER DATABASE [db81302] SET ACCELERATED_DATABASE_RECOVERY = OFF  
GO
ALTER DATABASE [db81302] SET QUERY_STORE = ON
GO
ALTER DATABASE [db81302] SET QUERY_STORE (OPERATION_MODE = READ_WRITE, CLEANUP_POLICY = (STALE_QUERY_THRESHOLD_DAYS = 30), DATA_FLUSH_INTERVAL_SECONDS = 900, INTERVAL_LENGTH_MINUTES = 60, MAX_STORAGE_SIZE_MB = 1000, QUERY_CAPTURE_MODE = AUTO, SIZE_BASED_CLEANUP_MODE = AUTO, MAX_PLANS_PER_QUERY = 200, WAIT_STATS_CAPTURE_MODE = ON)
GO
USE [db81302]
GO
/****** Objeto: FullTextCatalog [db81302] Fecha de script: 1/12/2026 19:51:55 ******/
CREATE FULLTEXT CATALOG [db81302] WITH ACCENT_SENSITIVITY = ON
AS DEFAULT
GO
/****** Objeto: Table [dbo].[Actividad] Fecha de script: 1/12/2026 19:51:55 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
CREATE TABLE [dbo].[Actividad](
	[id] [int] IDENTITY(1,1) NOT NULL,
	[Nombre] [varchar](150) NOT NULL,
	[fecha_creación] [datetime2](7) NULL,
	[Estado] [varchar](50) NOT NULL,
PRIMARY KEY CLUSTERED 
(
	[id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO
/****** Objeto: Table [dbo].[Ahorros_Consolidados] Fecha de script: 1/12/2026 19:51:55 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
CREATE TABLE [dbo].[Ahorros_Consolidados](
	[id] [int] IDENTITY(1,1) NOT NULL,
	[anio_periodo] [varchar](50) NOT NULL,
	[salarios_estimado] [decimal](14, 2) NOT NULL,
	[salarios_real] [decimal](14, 2) NOT NULL,
	[combustible_estimado] [decimal](14, 2) NOT NULL,
	[combustible_real] [decimal](14, 2) NOT NULL,
	[vehiculos_estimado] [decimal](14, 2) NOT NULL,
	[vehiculos_real] [decimal](14, 2) NOT NULL,
	[costo_reprocesos_est] [decimal](14, 2) NOT NULL,
	[costo_reprocesos_real] [decimal](14, 2) NOT NULL,
	[viajes_antes_est] [int] NOT NULL,
	[viajes_antes_real] [int] NOT NULL,
	[viajes_con_siimu_est] [int] NOT NULL,
	[viajes_con_siimu_real] [int] NOT NULL,
	[ahorro_bruto_est] [decimal](14, 2) NOT NULL,
	[ahorro_bruto_real] [decimal](14, 2) NOT NULL,
	[costo_siimu_est] [decimal](14, 2) NOT NULL,
	[costo_siimu_real] [decimal](14, 2) NOT NULL,
PRIMARY KEY CLUSTERED 
(
	[id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO
/****** Objeto: Table [dbo].[Auditorias] Fecha de script: 1/12/2026 19:51:55 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
CREATE TABLE [dbo].[Auditorias](
	[id] [int] IDENTITY(1,1) NOT NULL,
	[fecha] [datetime2](7) NOT NULL,
	[id_actividad] [int] NOT NULL,
	[id_inspector] [int] NOT NULL,
	[Foto] [varchar](255) NULL,
	[Estado] [varchar](50) NULL,
	[Observación] [float] NOT NULL,
PRIMARY KEY CLUSTERED 
(
	[id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO
/****** Objeto: Table [dbo].[Categorias] Fecha de script: 1/12/2026 19:51:55 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
CREATE TABLE [dbo].[Categorias](
	[id] [int] IDENTITY(1,1) NOT NULL,
	[Nombre] [varchar](150) NOT NULL,
	[Prioridad] [varchar](50) NOT NULL,
PRIMARY KEY CLUSTERED 
(
	[id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO
/****** Objeto: Table [dbo].[Credenciales] Fecha de script: 1/12/2026 19:51:55 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
CREATE TABLE [dbo].[Credenciales](
	[id] [int] NOT NULL,
	[Usuario] [varchar](120) NOT NULL,
	[Contraseña] [varchar](255) NOT NULL,
PRIMARY KEY CLUSTERED 
(
	[id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO
/****** Objeto: Table [dbo].[Cuadrillas] Fecha de script: 1/12/2026 19:51:55 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
CREATE TABLE [dbo].[Cuadrillas](
	[id] [int] IDENTITY(1,1) NOT NULL,
	[Nombre] [varchar](150) NULL,
PRIMARY KEY CLUSTERED 
(
	[id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO
/****** Objeto: Table [dbo].[Denuncias] Fecha de script: 1/12/2026 19:51:55 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
CREATE TABLE [dbo].[Denuncias](
	[id] [int] IDENTITY(1,1) NOT NULL,
	[fecha] [datetime2](7) NOT NULL,
	[id_actividad] [int] NOT NULL,
	[id_categoria] [int] NOT NULL,
	[id_zona] [int] NOT NULL,
	[id_departamento] [int] NOT NULL,
	[Nombre_denunciante] [varchar](150) NULL,
	[Contacto] [varchar](150) NULL,
	[Coordenadas] [float] NOT NULL,
	[Referencia] [varchar](255) NULL,
	[Descripción] [varchar](max) NULL,
	[Estado] [varchar](50) NULL,
PRIMARY KEY CLUSTERED 
(
	[id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY] TEXTIMAGE_ON [PRIMARY]
GO
/****** Objeto: Table [dbo].[Departamentos] Fecha de script: 1/12/2026 19:51:55 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
CREATE TABLE [dbo].[Departamentos](
	[id] [int] IDENTITY(1,1) NOT NULL,
	[Nombre] [varchar](150) NOT NULL,
	[Codigod_de_color] [varchar](50) NOT NULL,
PRIMARY KEY CLUSTERED 
(
	[id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO
/****** Objeto: Table [dbo].[Emergencias] Fecha de script: 1/12/2026 19:51:55 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
CREATE TABLE [dbo].[Emergencias](
	[id] [int] IDENTITY(1,1) NOT NULL,
	[nombre_evento] [varchar](200) NOT NULL,
	[fecha_inicio] [date] NOT NULL,
	[fecha_fin] [date] NULL,
	[zona_vulnerable_afectada] [varchar](200) NULL,
PRIMARY KEY CLUSTERED 
(
	[id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO
/****** Objeto: Table [dbo].[Incidencias] Fecha de script: 1/12/2026 19:51:55 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
CREATE TABLE [dbo].[Incidencias](
	[id] [int] IDENTITY(1,1) NOT NULL,
	[id_inspector] [int] NOT NULL,
	[id_emergencia] [int] NOT NULL,
	[id_actividad] [int] NOT NULL,
	[id_departamento] [int] NOT NULL,
	[id_categoria] [int] NOT NULL,
	[id_zona] [int] NULL,
	[Coordenadas] [float] NOT NULL,
	[Referencia] [varchar](255) NULL,
	[Descripción] [varchar](max) NULL,
	[Fotos] [varchar](255) NULL,
	[Estado] [varchar](50) NULL,
	[fecha] [datetime2](7) NULL,
PRIMARY KEY CLUSTERED 
(
	[id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY] TEXTIMAGE_ON [PRIMARY]
GO
/****** Objeto: Table [dbo].[Inventario] Fecha de script: 1/12/2026 19:51:55 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
CREATE TABLE [dbo].[Inventario](
	[id] [int] IDENTITY(1,1) NOT NULL,
	[Nombre] [varchar](150) NULL,
	[Unidad_medida] [varchar](50) NULL,
	[cantidad] [int] NULL,
PRIMARY KEY CLUSTERED 
(
	[id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO
/****** Objeto: Table [dbo].[Maquinaria_desplegadas] Fecha de script: 1/12/2026 19:51:55 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
CREATE TABLE [dbo].[Maquinaria_desplegadas](
	[id] [int] IDENTITY(1,1) NOT NULL,
	[id_emergencia] [int] NOT NULL,
	[id_maquinaria] [int] NOT NULL,
	[unidades_desplegadas] [int] NOT NULL,
PRIMARY KEY CLUSTERED 
(
	[id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO
/****** Objeto: Table [dbo].[Maquinarias] Fecha de script: 1/12/2026 19:51:55 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
CREATE TABLE [dbo].[Maquinarias](
	[id] [int] IDENTITY(1,1) NOT NULL,
	[Modelo] [varchar](150) NOT NULL,
PRIMARY KEY CLUSTERED 
(
	[id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO
/****** Objeto: Table [dbo].[Materiales_Usados] Fecha de script: 1/12/2026 19:51:55 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
CREATE TABLE [dbo].[Materiales_Usados](
	[id] [int] IDENTITY(1,1) NOT NULL,
	[id_Orden] [int] NOT NULL,
	[Id_inventario] [int] NULL,
	[cantidad] [int] NULL,
PRIMARY KEY CLUSTERED 
(
	[id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO
/****** Objeto: Table [dbo].[Orden_trabajo] Fecha de script: 1/12/2026 19:51:55 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
CREATE TABLE [dbo].[Orden_trabajo](
	[id] [int] IDENTITY(1,1) NOT NULL,
	[id_actividad] [int] NOT NULL,
	[fecha] [datetime2](7) NOT NULL,
	[id_encargado] [int] NOT NULL,
	[id_cuadrilla] [int] NOT NULL,
	[Instrucciones] [varchar](max) NULL,
	[Descripción] [varchar](max) NULL,
	[Estado] [varchar](50) NULL,
PRIMARY KEY CLUSTERED 
(
	[id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY] TEXTIMAGE_ON [PRIMARY]
GO
/****** Objeto: Table [dbo].[Registro_Rio_Ulua] Fecha de script: 1/12/2026 19:51:55 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
CREATE TABLE [dbo].[Registro_Rio_Ulua](
	[id] [int] IDENTITY(1,1) NOT NULL,
	[anio] [int] NOT NULL,
	[cota_maxima_m] [decimal](10, 2) NOT NULL,
	[nivel_alerta_m] [decimal](10, 2) NOT NULL,
PRIMARY KEY CLUSTERED 
(
	[id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO
/****** Objeto: Table [dbo].[Usuarios] Fecha de script: 1/12/2026 19:51:55 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
CREATE TABLE [dbo].[Usuarios](
	[id] [int] IDENTITY(1,1) NOT NULL,
	[Rol] [varchar](100) NOT NULL,
	[Nombre] [varchar](120) NOT NULL,
	[Apellido] [varchar](120) NOT NULL,
	[Correo] [varchar](180) NOT NULL,
	[id_Departamento] [int] NOT NULL,
PRIMARY KEY CLUSTERED 
(
	[id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO
/****** Objeto: Table [dbo].[Zonas] Fecha de script: 1/12/2026 19:51:55 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
CREATE TABLE [dbo].[Zonas](
	[id] [int] IDENTITY(1,1) NOT NULL,
	[Nombre] [varchar](150) NOT NULL,
PRIMARY KEY CLUSTERED 
(
	[id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO
ALTER TABLE [dbo].[Auditorias]  WITH CHECK ADD  CONSTRAINT [fk_auditorias_actividad] FOREIGN KEY([id_actividad])
REFERENCES [dbo].[Actividad] ([id])
GO
ALTER TABLE [dbo].[Auditorias] CHECK CONSTRAINT [fk_auditorias_actividad]
GO
ALTER TABLE [dbo].[Auditorias]  WITH CHECK ADD  CONSTRAINT [fk_auditorias_inspector] FOREIGN KEY([id_inspector])
REFERENCES [dbo].[Usuarios] ([id])
GO
ALTER TABLE [dbo].[Auditorias] CHECK CONSTRAINT [fk_auditorias_inspector]
GO
ALTER TABLE [dbo].[Credenciales]  WITH CHECK ADD  CONSTRAINT [fk_credenciales_usuario] FOREIGN KEY([id])
REFERENCES [dbo].[Usuarios] ([id])
GO
ALTER TABLE [dbo].[Credenciales] CHECK CONSTRAINT [fk_credenciales_usuario]
GO
ALTER TABLE [dbo].[Denuncias]  WITH CHECK ADD  CONSTRAINT [fk_denuncias_actividad] FOREIGN KEY([id_actividad])
REFERENCES [dbo].[Actividad] ([id])
GO
ALTER TABLE [dbo].[Denuncias] CHECK CONSTRAINT [fk_denuncias_actividad]
GO
ALTER TABLE [dbo].[Denuncias]  WITH CHECK ADD  CONSTRAINT [fk_denuncias_categoria] FOREIGN KEY([id_categoria])
REFERENCES [dbo].[Categorias] ([id])
GO
ALTER TABLE [dbo].[Denuncias] CHECK CONSTRAINT [fk_denuncias_categoria]
GO
ALTER TABLE [dbo].[Denuncias]  WITH CHECK ADD  CONSTRAINT [fk_denuncias_departamento] FOREIGN KEY([id_departamento])
REFERENCES [dbo].[Departamentos] ([id])
GO
ALTER TABLE [dbo].[Denuncias] CHECK CONSTRAINT [fk_denuncias_departamento]
GO
ALTER TABLE [dbo].[Denuncias]  WITH CHECK ADD  CONSTRAINT [fk_denuncias_zona] FOREIGN KEY([id_zona])
REFERENCES [dbo].[Zonas] ([id])
GO
ALTER TABLE [dbo].[Denuncias] CHECK CONSTRAINT [fk_denuncias_zona]
GO
ALTER TABLE [dbo].[Incidencias]  WITH CHECK ADD  CONSTRAINT [fk_incidencias_actividad] FOREIGN KEY([id_actividad])
REFERENCES [dbo].[Actividad] ([id])
GO
ALTER TABLE [dbo].[Incidencias] CHECK CONSTRAINT [fk_incidencias_actividad]
GO
ALTER TABLE [dbo].[Incidencias]  WITH CHECK ADD  CONSTRAINT [fk_incidencias_categoria] FOREIGN KEY([id_categoria])
REFERENCES [dbo].[Categorias] ([id])
GO
ALTER TABLE [dbo].[Incidencias] CHECK CONSTRAINT [fk_incidencias_categoria]
GO
ALTER TABLE [dbo].[Incidencias]  WITH CHECK ADD  CONSTRAINT [fk_incidencias_departamento] FOREIGN KEY([id_departamento])
REFERENCES [dbo].[Departamentos] ([id])
GO
ALTER TABLE [dbo].[Incidencias] CHECK CONSTRAINT [fk_incidencias_departamento]
GO
ALTER TABLE [dbo].[Incidencias]  WITH CHECK ADD  CONSTRAINT [fk_incidencias_emergencia] FOREIGN KEY([id_emergencia])
REFERENCES [dbo].[Emergencias] ([id])
GO
ALTER TABLE [dbo].[Incidencias] CHECK CONSTRAINT [fk_incidencias_emergencia]
GO
ALTER TABLE [dbo].[Incidencias]  WITH CHECK ADD  CONSTRAINT [fk_incidencias_inspector] FOREIGN KEY([id_inspector])
REFERENCES [dbo].[Usuarios] ([id])
GO
ALTER TABLE [dbo].[Incidencias] CHECK CONSTRAINT [fk_incidencias_inspector]
GO
ALTER TABLE [dbo].[Incidencias]  WITH CHECK ADD  CONSTRAINT [fk_incidencias_zona] FOREIGN KEY([id_zona])
REFERENCES [dbo].[Zonas] ([id])
GO
ALTER TABLE [dbo].[Incidencias] CHECK CONSTRAINT [fk_incidencias_zona]
GO
ALTER TABLE [dbo].[Maquinaria_desplegadas]  WITH CHECK ADD  CONSTRAINT [fk_maq_desplegadas_emergencia] FOREIGN KEY([id_emergencia])
REFERENCES [dbo].[Emergencias] ([id])
GO
ALTER TABLE [dbo].[Maquinaria_desplegadas] CHECK CONSTRAINT [fk_maq_desplegadas_emergencia]
GO
ALTER TABLE [dbo].[Maquinaria_desplegadas]  WITH CHECK ADD  CONSTRAINT [fk_maq_desplegadas_maquinaria] FOREIGN KEY([id_maquinaria])
REFERENCES [dbo].[Maquinarias] ([id])
GO
ALTER TABLE [dbo].[Maquinaria_desplegadas] CHECK CONSTRAINT [fk_maq_desplegadas_maquinaria]
GO
ALTER TABLE [dbo].[Materiales_Usados]  WITH CHECK ADD  CONSTRAINT [fk_materiales_inventario] FOREIGN KEY([Id_inventario])
REFERENCES [dbo].[Inventario] ([id])
GO
ALTER TABLE [dbo].[Materiales_Usados] CHECK CONSTRAINT [fk_materiales_inventario]
GO
ALTER TABLE [dbo].[Materiales_Usados]  WITH CHECK ADD  CONSTRAINT [fk_materiales_orden] FOREIGN KEY([id_Orden])
REFERENCES [dbo].[Orden_trabajo] ([id])
GO
ALTER TABLE [dbo].[Materiales_Usados] CHECK CONSTRAINT [fk_materiales_orden]
GO
ALTER TABLE [dbo].[Orden_trabajo]  WITH CHECK ADD  CONSTRAINT [fk_orden_actividad] FOREIGN KEY([id_actividad])
REFERENCES [dbo].[Actividad] ([id])
GO
ALTER TABLE [dbo].[Orden_trabajo] CHECK CONSTRAINT [fk_orden_actividad]
GO
ALTER TABLE [dbo].[Orden_trabajo]  WITH CHECK ADD  CONSTRAINT [fk_orden_cuadrilla] FOREIGN KEY([id_cuadrilla])
REFERENCES [dbo].[Cuadrillas] ([id])
GO
ALTER TABLE [dbo].[Orden_trabajo] CHECK CONSTRAINT [fk_orden_cuadrilla]
GO
ALTER TABLE [dbo].[Orden_trabajo]  WITH CHECK ADD  CONSTRAINT [fk_orden_encargado] FOREIGN KEY([id_encargado])
REFERENCES [dbo].[Usuarios] ([id])
GO
ALTER TABLE [dbo].[Orden_trabajo] CHECK CONSTRAINT [fk_orden_encargado]
GO
ALTER TABLE [dbo].[Usuarios]  WITH CHECK ADD  CONSTRAINT [fk_usuarios_departamento] FOREIGN KEY([id_Departamento])
REFERENCES [dbo].[Departamentos] ([id])
GO
ALTER TABLE [dbo].[Usuarios] CHECK CONSTRAINT [fk_usuarios_departamento]
GO
USE [master]
GO
ALTER DATABASE [db81302] SET  READ_WRITE 
GO
