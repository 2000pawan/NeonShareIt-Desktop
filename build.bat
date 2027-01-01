@echo off
cd /d "%~dp0"
if not exist me.jpg copy "..\android\app\src\main\res\drawable-nodpi\me.jpg" me.jpg
if not exist me.jpg (echo Put your photo in this folder as me.jpg, then run build.bat again. & pause & exit /b)
taskkill /im NeonShareIt.exe /f >nul 2>&1
py -m pip install pillow pyinstaller || (pause & exit /b)
py make_icon.py || (pause & exit /b)
py -m PyInstaller --noconfirm --onefile --windowed --name NeonShareIt --icon neon.ico --add-data "neon.ico;." --add-data "me.jpg;." --hidden-import PIL._tkinter_finder neonshareit.py || (pause & exit /b)
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\NeonShareIt.lnk'); $s.TargetPath=(Resolve-Path 'dist\NeonShareIt.exe').Path; $s.Save()"
echo Done. NeonShareIt is on your desktop.
pause
