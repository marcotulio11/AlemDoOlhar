@echo off
cd /d "%~dp0"
py -3.12 -m venv .venv || goto erro
.venv\Scripts\python.exe -m pip install --upgrade pip || goto erro
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto erro
.venv\Scripts\python.exe -c "from ultralytics import YOLO; YOLO('yolo11n.pt')" || goto erro
echo Instalacao concluida.
pause
exit /b 0
:erro
echo Falha na instalacao. Verifique Python 3.12 e internet.
pause
exit /b 1
