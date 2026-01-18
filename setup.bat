@echo off
echo Setting up TEAS...
python -m venv venv
call venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py fetch_climate_data
echo Setup Complete. Running server...
python manage.py runserver
