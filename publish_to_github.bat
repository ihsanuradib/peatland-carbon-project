@echo off
REM ====================================================================
REM  Publish the Tropical Peatland Carbon Project to GitHub + GitHub Pages
REM  Run this from:  E:\Portofolio\Carbon Project\
REM  Prereq: git installed and logged in (GitHub CLI `gh` optional).
REM
REM  First time only - create the EMPTY repo  peatland-carbon-project  (no README):
REM    Option A - GitHub CLI:  gh repo create peatland-carbon-project --public --source=. --push
REM    Option B - browser:     https://github.com/new
REM  Before that, run once: git init -b main  and  git remote add origin (see README).
REM ====================================================================
cd /d "%~dp0"
git add -A
git commit -m "Update peatland carbon project"
git push -u origin main

echo.
echo Done. First time: enable Pages - GitHub repo - Settings - Pages - Source: main / (root)
echo Live URL: https://ihsanuradib.github.io/peatland-carbon-project/
pause
