@echo off
rem Double-click: export every .html in this folder to PDF (same name, next to it).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0export_pdf.ps1" %*
pause
