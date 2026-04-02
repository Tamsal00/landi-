andAI - Django Server
This project is a system developed with Django that requires configuration through environment variables, virtual environments, and database migrations for correct execution.
Prerequisites
To ensure the project works correctly, the following components must be installed on your system:

Python 3.10+

Instructions for Deployment on Linux
1. Clone the Repository
Bashgit clone <REPOSITORY_URL>
2. Configure the .env file
In the root folder of the project, create a file named .env with the necessary environment variables.
Bashcd APPLANDAI/LandAI
A basic example is shown below:
envSECRET_KEY="41%yiy0l@i0-4s0^xl_u@rbv0i&zz8_&255^p3-cdd)rmthgn"
DEBUG="True"

# Authentication Database
DB_AUTH="Data_auth"
DB_USER="postgres"
PASSWORD="1234"
HOST="localhost"
PORT="5432"

# Projects Database
DB_PROJECT_NAME="Data_project"
DB_PROJECT_USER="postgres"
DB_PROJECT_PASSWORD="1234"
DB_PROJECT_HOST="localhost"
DB_PROJECT_PORT="5432"

# Google OAuth Configuration
GOOGLE_CLIENT_ID=YOUR_CLIENT_ID
GOOGLE_CLIENT_SECRET=YOUR_CLIENT_SECRET

# Email Configuration
EMAIL_HOST="smtp.gmail.com"
EMAIL_PORT="587"
EMAIL_USE_TLS="True"
EMAIL_HOST_USER=""
EMAIL_HOST_PASSWORD=""
3. Create and Activate a Virtual Environment
Bashcd APPLANDAI
python3 -m venv venv
source venv/bin/activate
4. Install Dependencies
With the virtual environment activated, install the dependencies listed in requirements.txt:
Bashpip install -r requirements.txt
5. Database Migrations
Django uses migrations to keep the database schema synchronized.
To generate and apply migrations:
Bashpython manage.py makemigrations
python manage.py migrate
If you want to apply migrations only to the projects database:
Bashpython manage.py migrate --database data_project
6. Load Fixtures
After applying the migrations, it is necessary to load the fixtures located in modules/fixtures/.
Example of loading fixtures:
Bashpython manage.py loaddata modules/fixtures/aditional_variable.yaml --database data_project
python manage.py loaddata modules/fixtures/aoi_methods.yaml --database data_project
7. Run the Development Server
Bashpython manage.py runserver
By default, it will be available at: http://localhost:8000
To run it on a different address/port:
Bashpython manage.py runserver 0.0.0.0:8080
