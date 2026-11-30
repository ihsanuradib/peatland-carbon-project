@echo off
REM ====================================================================
REM  Cache the queryable map layers (clipped to boundary) for the viewer.
REM  Double-click this from:  E:\Portofolio\Carbon Project\
REM  Needs Python + internet. Only the `requests` package is required.
REM  Sources: Kemenhut Geoportal Planologi + BIG Satu Peta (data\layers.js).
REM ====================================================================
cd /d "%~dp0"
echo Installing the one dependency (requests)...
python -m pip install --quiet requests
echo.
echo Downloading + clipping layers (this can take a few minutes)...
python scripts\05_download_sigap_layers.py
echo.
echo Done. Now open overlay_viewer.html in your browser.
pause
