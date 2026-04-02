# LandAI - Servidor Django

Este proyecto corresponde a un sistema desarrollado con Django que requiere configuración por variables de entorno, entornos virtuales y migraciones de base de datos para su correcta ejecución.

# Requisitos previos

Para garantizar el funcionamiento del proyecto se deben tener instalados los siguientes componentes en el sistema:

Python 3.10+

##  Instrucciones para Desplegar en Linux

### 1. Clonar el repositorio

```bash
git clone <URL_DEL_REPOSITORIO>

### 2. Configuración del archivo .env

En la carpeta raíz del proyecto se debe crear un archivo llamado .env con las variables de entorno necesarias.

```bash
cd APPLANDAI/LandAI

Un ejemplo básico es el siguiente:
SECRET_KEY="41%yiy0l@i0-4s0^xl_u@rbv0i&zz8_&255^p3-cdd)rmthgn"
DEBUG="True"

# Base de datos de autenticación
DB_AUTH="Data_auth"
DB_USER="postgres"
PASSWORD="1234"
HOST="localhost"
PORT="5432"

# Base de datos de proyectos
DB_PROJECT_NAME="Data_project"
DB_PROJECT_USER="postgres"
DB_PROJECT_PASSWORD="1234"
DB_PROJECT_HOST="localhost"
DB_PROJECT_PORT="5432"

# Configuración Google OAuth
GOOGLE_CLIENT_ID=YOUR_CLIENT_ID
GOOGLE_CLIENT_SECRET=YOUR_CLIENT_SECRET

# Configuración de correo
EMAIL_HOST="smtp.gmail.com"
EMAIL_PORT="587"
EMAIL_USE_TLS="True"
EMAIL_HOST_USER="proyectos@landaiapp.com"
EMAIL_HOST_PASSWORD="Land@AIC2025*"


### 3. Crear y activar un entorno virtual

```bash
cd APPLANDAI
python3 -m venv venv
source venv/bin/activate

### 4. Instalación de dependencias

Con el entorno virtual activado, se deben instalar las dependencias listadas en requirements.txt:
```bash
pip install -r requirements.txt

### 5. Migraciones de base de datos

Django utiliza migraciones para mantener sincronizado el esquema de la base de datos.

Para generar y aplicar migraciones:

```bash
python manage.py makemigrations
python manage.py migrate

En caso de querer aplicar migraciones únicamente sobre la base de datos de proyectos:

```bash
python manage.py migrate --database data_project

### 6. Carga de fixtures

Después de aplicar las migraciones, es necesario cargar los fixtures disponibles en modules/fixtures/.

Ejemplo de carga:

```bash
python manage.py loaddata modules/fixtures/aditional_variable.yaml --database data_project
python manage.py loaddata modules/fixtures/aoi_methods.yaml --database data_project

### 7. Ejecutar el servidor de desarrollo

```bash
python manage.py runserver

Por defecto estará disponible en:http://localhost:8000

```bash
python manage.py runserver 0.0.0.0:8080
