@echo off
setlocal
set "PY=python"
for %%i in (py.exe) do if not "%%~$PATH:i"=="" set "PY=py -3"
%PY% "%~dp0cprun.py" run %*
exit /b %errorlevel%
