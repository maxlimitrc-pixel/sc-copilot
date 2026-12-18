@echo off
setlocal
cd /d "%~dp0"
set "NOVADIR=%~dp0"
powershell.exe -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $w=New-Object -ComObject WScript.Shell; $path=Join-Path ($w.SpecialFolders.Item('Desktop')) 'SC Copilot Nova.lnk'; if(Test-Path -LiteralPath $path){throw 'Shortcut already exists. Delete SC Copilot Nova from the desktop before reinstalling.'}; $s=$w.CreateShortcut($path); $s.TargetPath=Join-Path $env:NOVADIR 'Nova.cmd'; $s.WorkingDirectory=$env:NOVADIR; $s.WindowStyle=7; $s.Hotkey='CTRL+ALT+N'; $s.Description='Start hands-free SC Copilot'; $s.Save(); Write-Host 'Installed. Press Ctrl+Alt+N once and wait for Copilot ready.'"
pause
