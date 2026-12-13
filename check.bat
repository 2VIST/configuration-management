@echo off
cd /d "%~dp0"
if not exist examples\minimal mkdir examples\minimal
for %%D in (minimal files deep) do (
    call run.bat --vfs "examples/%%D" --script scripts/start.txt
)
call run.bat --vfs examples/files --script missing.txt
call run.bat --script scripts/reset.txt
