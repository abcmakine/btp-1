@echo off
REM EvaluationLogViewer: GA degerlendirme kayitlarini inceleyen uygulama
cd /d "%~dp0"
py -3.12 02_kodvaluation_log_viewer.py %*
