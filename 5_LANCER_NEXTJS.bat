rem demarre les 2 serveurs
@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "NEXT_TELEMETRY_DISABLED=1"
if not exist venv\Scripts\python.exe (
  echo Lancez d'abord 1_INSTALLER.bat
  pause
  exit /b 1
)
where node >nul 2>nul
if errorlevel 1 (
  echo Node.js est introuvable. Installez la version LTS depuis https://nodejs.org
  echo puis relancez ce fichier.
  pause
  exit /b 1
)

rem Next.js ne fonctionne pas bien sur un disque exFAT ou FAT32, courant sur les disques externes.
rem Dans ce cas, l'interface est copiee puis lancee depuis C:. Le reste du projet ne bouge pas.
set "SYSTEME="
for /f %%F in ('powershell -NoProfile -Command "(Get-Volume -DriveLetter ('%~d0').Substring(0,1)).FileSystem"') do set "SYSTEME=%%F"
set "INTERFACE=%~dp0frontend"
if /i not "%SYSTEME%"=="NTFS" (
  set "INTERFACE=%LOCALAPPDATA%\detection-objets-frontend"
  echo Disque %SYSTEME% : l'interface est copiee sur C:
  robocopy "%~dp0frontend" "%LOCALAPPDATA%\detection-objets-frontend" /MIR /XD node_modules .next /NFL /NDL /NJH /NJS >nul
  if errorlevel 8 goto erreur
)

start "Serveur Python" cmd /k "venv\Scripts\python.exe serveur.py --api"

cd /d "%INTERFACE%"
if not exist node_modules\.package-lock.json (
  echo Installation de Next.js, une seule fois...
  call npm install --fetch-retries=5 --fetch-timeout=120000 --maxsockets=3
  if not exist node_modules\.package-lock.json (
    echo Le telechargement a ete coupe. Verifiez internet puis relancez ce fichier.
    goto erreur
  )
)
echo Preparation de l'interface...
call npm run build
if errorlevel 1 goto erreur
echo.
echo Ouvrez http://127.0.0.1:3000
echo Pour arreter : fermez cette fenetre et la fenetre "Serveur Python".
echo.
start "" cmd /c "timeout /t 3 >nul & start http://127.0.0.1:3000"
call npm start
pause
exit /b 0
:erreur
echo.
echo Une etape a echoue. Copiez le message ci-dessus et envoyez-le a Claude.
pause
exit /b 1
