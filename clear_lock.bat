@echo off
echo ========================================
echo   VoiceInput - Clear Lock File
echo ========================================
echo.

echo Clearing lock file...
del /f /q "%TEMP%\voiceinput.pid" 2>nul

if exist "%TEMP%\voiceinput.pid" (
    echo ERROR: Could not delete lock file
    echo Try running as Administrator
) else (
    echo SUCCESS: Lock file cleared
)

echo.
echo You can now start VoiceInput
echo.
pause
