# 🌐 Mi espacio digital — Web personal y portfolio

Aplicación web personal desarrollada con **Python y Flask**, diseñada para presentar proyectos, mostrar insignias y certificaciones profesionales, compartir información sobre el desarrollo de la propia web y facilitar el contacto profesional.

El proyecto incluye un panel privado de administración, persistencia de datos mediante SQLite, notificaciones por correo electrónico y distintas medidas de seguridad. También incorpora pruebas automatizadas y herramientas auxiliares para el mantenimiento del proyecto.

## ✨ Características principales

### 🖥️ Sitio web público

- **Página de inicio:** presentación y acceso a las distintas secciones.
- **Portfolio:** exposición de proyectos, tecnologías utilizadas, categorías y enlaces a repositorios o demostraciones.
- **Insignias y certificaciones:** presentación de credenciales e imágenes almacenadas localmente.
- **Sobre esta web:** información sobre el proyecto y estadísticas del código fuente.
- **Formulario de contacto:** recepción de consultas y propuestas de contacto profesional.
- **Política de privacidad:** información sobre el tratamiento de los datos personales.
- **Diseño adaptable:** interfaz responsive para distintos tamaños de pantalla.
- **Tema claro y oscuro:** selección manual con persistencia de la preferencia del usuario y compatibilidad con la preferencia del sistema operativo.
- **Preparación de favicons:** las plantillas HTML incluyen los enlaces necesarios para integrar iconos de navegador, dispositivos Apple y Android mediante un manifiesto web. Los archivos de los iconos no se incluyen en el repositorio, ya que el proyecto está pensado para reutilizarse y modificarse. De este modo, cada persona puede incorporar sus propios favicons, adaptados a su marca, empresa o identidad visual.

### 🔐 Panel de administración

Panel privado protegido mediante autenticación, desde el que es posible:

- Crear, consultar, editar y eliminar proyectos.
- Gestionar insignias y certificaciones.
- Consultar los mensajes recibidos mediante el formulario de contacto.
- Consultar el detalle de cada mensaje y cambiar su estado de lectura.
- Cerrar y reabrir consultas.
- Eliminar mensajes individualmente.
- Eliminar manualmente los mensajes cuyo periodo de conservación haya finalizado.

### 📩 Gestión de mensajes y notificaciones

- Almacenamiento de los mensajes recibidos en SQLite.
- Envío de notificaciones por correo electrónico mediante **Resend**.
- Registro del estado del envío de cada notificación.
- Protección frente a contenido HTML no deseado en los mensajes enviados por correo.
- Conservación de los mensajes durante tres meses naturales desde el cierre de la consulta.
- Eliminación manual, sin borrado automático programado.
- Las consultas abiertas no se incluyen en la eliminación por caducidad.

### 🛡️ Seguridad

El proyecto incorpora diferentes medidas de protección:

- Protección CSRF mediante Flask-WTF.
- Limitación de peticiones con Flask-Limiter.
- Autenticación y gestión de sesiones mediante Flask-Login.
- Contraseñas almacenadas mediante hash seguro.
- Validación y filtrado de los datos recibidos en los formularios.
- Protección frente a contenido HTML no deseado.
- Cabeceras de seguridad HTTP, incluida Content Security Policy (CSP).
- Configuración de HSTS para entornos de producción con HTTPS.
- Cookies de sesión con atributos de seguridad.
- Protección frente al almacenamiento en caché de páginas privadas.
- Configuración explícita de confianza en cabeceras de proxy.

## 🖼️ Capturas de pantalla

A continuación se muestran algunas imágenes de la interfaz de la aplicación:

### 🏠 Página de inicio

![Página de inicio de Mi espacio digital](docs/images/homepage.png)

### 🔐 Acceso al panel de administración

![Pantalla de inicio de sesión del panel de administración](docs/images/admin-login.png)

## 🧰 Tecnologías utilizadas

| Tecnología              | Utilización                                    |
| ----------------------- | ---------------------------------------------- |
| Python                  | Lenguaje principal                             |
| Flask                   | Framework web                                  |
| Flask-SQLAlchemy        | Integración con la base de datos               |
| SQLAlchemy              | ORM y modelos de datos                         |
| SQLite                  | Base de datos                                  |
| Flask-Migrate / Alembic | Migraciones de base de datos                   |
| Flask-Login             | Autenticación y sesiones                       |
| Flask-WTF / WTForms     | Formularios y protección CSRF                  |
| Flask-Limiter           | Limitación de peticiones                       |
| HTML5                   | Estructura de las páginas                      |
| CSS3                    | Diseño y adaptación responsive                 |
| JavaScript              | Interactividad y preferencias visuales         |
| Resend                  | Envío de notificaciones por correo electrónico |
| python-dotenv           | Gestión de variables de entorno                |
| Git / GitHub            | Control de versiones y alojamiento del código  |

### 🧪 Herramientas de desarrollo y calidad

- **pytest:** pruebas automatizadas.
- **Beautiful Soup:** inspección de HTML en pruebas.
- **Coverage / pytest-cov:** medición de cobertura.
- **Bandit:** análisis estático de seguridad.
- **pip-audit:** auditoría de vulnerabilidades en dependencias.
- **GitHub Linguist:** análisis del lenguaje y estadísticas del repositorio.
- **GPG:** cifrado de copias de seguridad.

## 📁 Estructura del proyecto

```text
web-personal/
│
├── app/
│   ├── forms/             # Formularios, filtros y validadores
│   ├── models/            # Modelos de la base de datos
│   ├── routes/            # Rutas públicas y de administración
│   ├── services/          # Servicios auxiliares, como el correo
│   ├── static/            # CSS, JavaScript e imágenes
│   │   ├── css/
│   │   ├── js/
│   │   └── img/
│   │       └── favicons/  # Añadir aquí los favicons propios
│   │
│   ├── templates/         # Plantillas HTML y páginas de error
│   ├── commands.py        # Comandos personalizados de Flask
│   ├── extensions.py      # Inicialización de extensiones
│   └── security.py        # Cabeceras de seguridad HTTP
│
├── docs/
│   └── images/            # Capturas de pantalla para el README
│
├── migrations/            # Historial de migraciones
│
├── scripts/
│   ├── backup_database.py
│   ├── restore_test.py
│   └── update_code_stats.py
│
├── tests/                 # Pruebas automatizadas
│
├── config.py              # Configuración de la aplicación
├── run.py                 # Punto de entrada
├── requirements.txt       # Dependencias de producción
├── requirements-dev.txt
├── .env.example           # Plantilla de variables de entorno
└── README.md
```

## ⚙️ Instalación y ejecución local

### 📋 Requisitos previos

- Python 3.11 o superior.
- pip.
- Git.

Se recomienda utilizar un entorno virtual para aislar las dependencias del proyecto.

### 1. 📥 Clonar el repositorio

```bash
git clone https://github.com/MonkeyDr3am/web-personal.git
cd web-personal
```

### 2. 🐍 Crear y activar el entorno virtual

En Linux y macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

En Windows:

```powershell
py -m venv .venv
.venv\Scripts\activate
```

### 3. 📦 Instalar las dependencias

Para instalar las dependencias de desarrollo, incluidas las necesarias para ejecutar las pruebas:

```bash
pip install -r requirements-dev.txt
```

Si únicamente se necesitan las dependencias de la aplicación:

```bash
pip install -r requirements.txt
```

### 4. 🔑 Configurar las variables de entorno

Crear el archivo `.env` a partir de la plantilla:

```bash
cp .env.example .env
```

Generar una clave secreta aleatoria:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Añadir el resultado a `SECRET_KEY` en el archivo `.env` y configurar los demás valores según el entorno.

Entre las variables disponibles se encuentran:

| Variable                | Descripción                                                   |
| ----------------------- | ------------------------------------------------------------- |
| `SECRET_KEY`            | Clave secreta de Flask. Obligatoria.                          |
| `DATABASE_URL`          | URL de conexión a la base de datos.                           |
| `RESEND_API_KEY`        | Clave API de Resend.                                          |
| `RESEND_SENDER`         | Dirección remitente de las notificaciones.                    |
| `CONTACT_EMAIL`         | Dirección que recibe las notificaciones.                      |
| `CREDLY_URL`            | Enlace al perfil público de Credly.                           |
| `GITHUB_REPOSITORY_URL` | Enlace al repositorio de GitHub.                              |
| `SITE_OWNER_NAME`       | Nombre del titular del sitio.                                 |
| `PUBLIC_EMAIL`          | Dirección pública de contacto.                                |
| `SITE_URL`              | URL pública de la web.                                        |
| `SESSION_COOKIE_SECURE` | Activa el atributo Secure de las cookies.                     |
| `RATELIMIT_STORAGE_URI` | Almacenamiento de los límites de peticiones.                  |
| `TRUST_X_REAL_IP`       | Permite confiar en X-Real-IP detrás de un proxy de confianza. |
| `CSP_REPORT_ONLY`       | Selecciona el modo de observación o aplicación de CSP.        |
| `HSTS_ENABLED`          | Activa HSTS cuando se cumplen las condiciones de HTTPS.       |

Los valores de seguridad deben configurarse de acuerdo con el entorno. En producción, utiliza HTTPS y no compartas nunca las claves privadas ni el contenido de `.env`.

La configuración de Resend es necesaria para enviar notificaciones por correo. El formulario puede guardar los mensajes en la base de datos aunque no se pueda enviar una notificación.

### 5. 🗄️ Aplicar las migraciones

Con las dependencias instaladas y las variables de entorno configuradas:

```bash
flask --app run.py db upgrade
```

El repositorio ya incluye el historial de migraciones, por lo que no es necesario inicializar uno nuevo.

### 6. 👤 Crear la cuenta de administración

```bash
flask --app run.py create-admin
```

El comando solicita un nombre de usuario y una contraseña, y permite crear la cuenta inicial de administración.

### 7. 🚀 Ejecutar la aplicación

```bash
python run.py
```

La aplicación estará disponible localmente en:

```text
http://127.0.0.1:5000
```

El panel de administración se encuentra en:

```text
http://127.0.0.1:5000/admin/login
```

## ✅ Pruebas automatizadas

El proyecto dispone de una suite de pruebas con pytest que cubre las rutas públicas, la administración, los formularios, la autenticación, la gestión de mensajes y las medidas de seguridad.

Para ejecutar todas las pruebas:

```bash
python -m pytest
```

Para obtener un informe de cobertura:

```bash
python -m pytest --cov=app --cov-report=term-missing
```

## 🔧 Scripts auxiliares

El repositorio incluye herramientas opcionales para tareas de mantenimiento y administración:

- **`update_code_stats.py`:** analiza los lenguajes y las líneas de código mediante GitHub Linguist y actualiza las estadísticas almacenadas en SQLite.Para utilizar este script es necesario tener GitHub Linguist instalado y correctamente configurado en el entorno. No es una dependencia necesaria para ejecutar la aplicación.
- **`backup_database.py`:** genera una copia de seguridad de SQLite, comprueba su integridad y la cifra mediante GPG con AES-256.
- **`restore_test.py`:** descifra una copia de seguridad y realiza una restauración independiente para comprobar su integridad y la coincidencia de tablas y registros.

Para utilizar las herramientas de copias de seguridad se necesita tener GPG instalado. También hay que comprobar que la ruta de la base de datos configurada coincide con la que utiliza el script de copia de seguridad.

Estos scripts son independientes de la ejecución habitual de la aplicación y sus requisitos adicionales dependen de las tareas que se quieran realizar.

## 🌍 Despliegue

Estos scripts son independientes de la ejecución habitual de la aplicación y sus requisitos adicionales dependen de las tareas que se quieran realizar.

Estos scripts son independientes de la ejecución habitual de la aplicación y sus requisitos adicionales dependen de las tareas que se quieran realizar.

Entre otros aspectos, se deben configurar:

- Una `SECRET_KEY` privada y segura.
- Una base de datos correctamente configurada.
- HTTPS.
- Cookies seguras.
- Cabeceras de seguridad adaptadas al entorno.
- Variables de entorno independientes de las incluidas en el repositorio.
- Los servicios externos que se deseen utilizar, como el proveedor de correo electrónico.

Algunas funcionalidades auxiliares pueden requerir herramientas adicionales, como GPG para las copias de seguridad cifradas o GitHub Linguist para generar las estadísticas del código fuente.

La configuración de los servicios externos, las dependencias adicionales y las medidas de seguridad debe adaptarse a cada instalación.

## 👨‍💻 Autor

Desarrollado como proyecto personal para presentar trabajos, conocimientos y certificaciones, así como para practicar y demostrar el desarrollo de aplicaciones web con Python y Flask.

## 📄 Licencia

Este proyecto está distribuido bajo los términos de la licencia MIT.
Consulta el archivo [LICENSE](LICENSE) para conocer las condiciones de uso, modificación y distribución.
