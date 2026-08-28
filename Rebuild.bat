@echo off
REM Unreal said the modules must be rebuilt manually. Close the editor, then run this.
cd /d "%~dp0"
set MTL_SKIP_EDITOR=1
call "%~dp0Setup.bat"
