@echo off
rem Windows, inside this set folder (Mock_A01 ...):
rem   judge     judge the whole set (double-click works too)
rem   judge 3   judge problem 3 only        (PowerShell: .\judge 3)
rem   judge progress   show solved problems
rem   judge update   check for a new version now   (judge --update works too)
setlocal
cd /d "%~dp0"
set "ARG=%1"
if /i "%~1"=="update" set "ARG=--update"
where py >nul 2>nul
if errorlevel 1 (
  python "..\Judge\judge.py" %ARG%
) else (
  py -3 "..\Judge\judge.py" %ARG%
)
if "%~1"=="" pause
