@echo off
setlocal
cd /d "%~dp0"
if not exist "backend\.env" (
  py -3 setup_atlas.py
  if errorlevel 1 goto fail
)
docker compose up --build -d --wait --wait-timeout 120
if errorlevel 1 goto fail
powershell -NoProfile -Command "$ErrorActionPreference='Stop'; $h=Invoke-RestMethod http://127.0.0.1:8127/health; if ($h.database -ne 'connected' -or $h.environment -ne 'atlas') {exit 1}; Write-Output 'MongoDB connected'"
if errorlevel 1 goto fail
start "" "http://localhost:8127/portal/"
exit /b 0
:fail
echo Check Docker Desktop, backend\.env, Atlas IP access and database permissions.
echo For diagnostics run docker compose logs --tail 30 portal locally. Keep credentials private.
pause
exit /b 1
