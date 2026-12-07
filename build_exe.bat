@echo off
REM Builds both variants. Output: dist\HunarSetu\HunarSetu.exe (onedir, preferred) and dist\HunarSetu-onefile.exe
if not exist .venv (python -m venv .venv)
call .venv\Scripts\activate
pip install -q -r requirements.txt

pyinstaller --noconfirm --clean --onedir --console --name HunarSetu ^
  --add-data "static;static" --add-data "data;data" app.py

pyinstaller --noconfirm --onefile --console --name HunarSetu-onefile ^
  --add-data "static;static" --add-data "data;data" app.py

echo.
echo Done. Run dist\HunarSetu\HunarSetu.exe (faster start) or dist\HunarSetu-onefile.exe
