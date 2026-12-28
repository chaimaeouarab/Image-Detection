rem cree lenvironment python de projet et install les biblio et verifier les modeles
@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul && (set "PY=py -3") || (set "PY=python")
%PY% --version >nul 2>nul
if errorlevel 1 (
  echo Python est introuvable. Installez-le depuis https://www.python.org/downloads/
  echo et cochez "Add python.exe to PATH", puis relancez ce fichier.
  pause
  exit /b 1
)
if not exist venv\Scripts\python.exe %PY% -m venv venv
if errorlevel 1 goto erreur
venv\Scripts\python.exe -m pip install --no-cache-dir -r requirements.txt
if errorlevel 1 goto erreur
venv\Scripts\python.exe verifier.py
if errorlevel 1 goto erreur
echo.
echo Installation terminee. Double-cliquez sur 2_LANCER.bat
pause
exit /b 0
:erreur
echo.
echo Une etape a echoue. Copiez le message ci-dessus et donnez-le a Claude Code.
pause
exit /b 1
