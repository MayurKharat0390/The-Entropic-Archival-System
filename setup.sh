#!/bin/bash
echo "Setting up TEAS..."
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py fetch_climate_data
python manage.py runserver
