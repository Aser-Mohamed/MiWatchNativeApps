@echo off
rem deploy_mb10p_app.cmd -- sync app/lua, repack Calculator.face, upload
rem to face.miwatch.de (Face.id 27947 via tools\deploy.yaml).
rem
rem Any extra args are passed to deploy.py, e.g.:
rem     deploy_mb10p_app.cmd --no-build     (skip repack)
rem     deploy_mb10p_app.cmd --id 1234      (update a different Face.id)

setlocal
set "REPO=%~dp0.."
set "WF=C:\Xiaomi\watchfaces\mb10pro\native_calculator"

rem Sync the repo working copy of app/lua into the watchface project so
rem the pack picks up freshly built ELF files and the current main.lua.
robocopy "%REPO%\mb10pro\wf_native_calculator\app\lua" "%WF%\app\lua" /S /XO /NFL /NDL /NJH /NJS >nul
if errorlevel 8 (
    echo [deploy] robocopy failed ^(rc=%errorlevel%^)
    exit /b 1
)

python "%~dp0deploy.py" %*
exit /b %ERRORLEVEL%
