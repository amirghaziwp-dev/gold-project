#!/usr/bin/env bash
# راه‌اندازی سریع (لینوکس / مک). در ویندوز دستورات README را دستی بزنید.
set -e
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py makemigrations accounts market settlements orders notifications
python manage.py migrate
python manage.py seed_demo
echo "اجرا:  source venv/bin/activate && python manage.py runserver"
