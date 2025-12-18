@echo off
cd /d %~dp0
(echo y & echo 2) | python manage.py makemigrations
