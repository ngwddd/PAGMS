@echo off
call "%~dp0Run_PAGMS.bat" scripts.maintain %*
exit /b %errorlevel%
