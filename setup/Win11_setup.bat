@echo off
py -3 "%~dp0..\app_tree\OS_setup\Launch_Project.py" Win11 || (echo Setup did not finish. If no message above says why: install Python 3.11 or newer from https://www.python.org/downloads/ ^(it brings the py command^) and run this again. & pause)
