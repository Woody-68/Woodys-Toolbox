@echo off
chcp 65001 >nul
setlocal EnableExtensions
rem ------------------------------------------------------------------
rem  Installation von Woodys-Toolbox (Windows)
rem  Plugins  -> %APPDATA%\gramps\gramps60\plugins  (ebenso gramps52, gramps61)
rem  Themen   -> %LOCALAPPDATA%\themes
rem  Gramps vorher schliessen!
rem ------------------------------------------------------------------
set "HIER=%~dp0"
set "BASIS=%APPDATA%\gramps"
set "GEFUNDEN="

echo.
echo  Woodys-Toolbox wird installiert ...
echo  (Gramps muss geschlossen sein.)
echo.

for %%V in (gramps52 gramps60 gramps61 gramps62) do (
    if exist "%BASIS%\%%V\" (
        set "GEFUNDEN=1"
        call :plugins "%BASIS%\%%V\plugins"
    )
)
if not defined GEFUNDEN (
    echo  Kein Gramps-Ordner gefunden - lege gramps60 an.
    call :plugins "%BASIS%\gramps60\plugins"
)

echo  Themen nach %LOCALAPPDATA%\themes
if not exist "%LOCALAPPDATA%\themes" mkdir "%LOCALAPPDATA%\themes"
for /D %%T in ("%HIER%themes\*") do (
    xcopy "%%T\*" "%LOCALAPPDATA%\themes\%%~nxT\" /E /I /Y /Q >nul
)

echo.
echo  Fertig. Gramps jetzt starten.
echo  Beziehungen ^> Ansicht "Modern view"
echo  Werkzeuge ^> Woodys Toolbox ^> Themen-Werkstatt
echo  Werkzeuge ^> Woodys Toolbox ^> Kirchenbuch Assistent
echo  Werkzeuge ^> Woodys Toolbox ^> Ortshierarchie
echo.
pause
exit /b 0

:plugins
set "ZIEL=%~1"
echo  Plugins nach %ZIEL%
if not exist "%ZIEL%" mkdir "%ZIEL%"
for %%P in (Beziehungsansicht_Modern Gramplet_Ereigniskarte Themen_Werkstatt Werkzeug_Patenverbindungen Diagramm_Eichenstammbaum Kirchenbuch_Assistent Ortshierarchie) do (
    xcopy "%HIER%plugins\%%P\*" "%ZIEL%\%%P\" /E /I /Y /Q >nul
)
rem Einstellungen aus den alten Ordnern uebernehmen
if exist "%ZIEL%\GrampsModern\einstellungen.json" if not exist "%ZIEL%\Beziehungsansicht_Modern\einstellungen.json" copy /Y "%ZIEL%\GrampsModern\einstellungen.json" "%ZIEL%\Beziehungsansicht_Modern\" >nul
if exist "%ZIEL%\GrampsModern\ereigniskarte_eingerichtet.txt" copy /Y "%ZIEL%\GrampsModern\ereigniskarte_eingerichtet.txt" "%ZIEL%\Beziehungsansicht_Modern\" >nul
if exist "%ZIEL%\ThemenWerkstatt\einstellungen.json" if not exist "%ZIEL%\Themen_Werkstatt\einstellungen.json" copy /Y "%ZIEL%\ThemenWerkstatt\einstellungen.json" "%ZIEL%\Themen_Werkstatt\" >nul
if exist "%ZIEL%\ThemenWerkstatt\etikettfarben_*.json" copy /Y "%ZIEL%\ThemenWerkstatt\etikettfarben_*.json" "%ZIEL%\Themen_Werkstatt\" >nul
rem Alte bzw. ersetzte Plugins entfernen
for %%A in (GrampsModern ThemenWerkstatt KirchenbuchWerkzeuge ThemenSchrift ModerneBeziehungen ModernesAussehen) do (
    if exist "%ZIEL%\%%A\" (
        rmdir /S /Q "%ZIEL%\%%A"
        echo    alter Ordner %%A entfernt
    )
)
exit /b 0
