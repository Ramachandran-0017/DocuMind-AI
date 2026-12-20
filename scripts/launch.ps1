param([switch]$Setup)
$ErrorActionPreference='Stop'
Set-Location (Join-Path $PSScriptRoot '..')
function Check-DocuMindCommand {if ($LASTEXITCODE -ne 0){ throw "Command failed with exit code $LASTEXITCODE" }}
if (!(Test-Path '.venv\Scripts\python.exe')) {
    py -3.11 -m venv .venv
    Check-DocuMindCommand
    $Setup=$true
}
$python=(Resolve-Path .venv\Scripts\python.exe).Path
& $python scripts/init_env.py
Check-DocuMindCommand
. .\scripts\ocr.ps1
$env:HF_HOME=Join-Path (Get-Location) '.runtime\hf'
$env:PYTHONPATH="backend;."
$env:PYTHONUTF8="1"
if ($Setup -or !(Test-Path 'frontend\dist\index.html')) {
    & $python -m pip install -r backend/dev.txt -r backend/semantic.txt
    Check-DocuMindCommand
    npm.cmd --prefix frontend ci
    Check-DocuMindCommand
    npm.cmd --prefix frontend run build
    Check-DocuMindCommand
    & $python -c "from app.rag.index import embed;print('Embedding dimensions:',len(embed(['ready'])[0]))"
    Check-DocuMindCommand
}
& $python -m alembic -c backend/alembic.ini upgrade head
Check-DocuMindCommand
Write-Host 'Open http://localhost:5173 in your browser. Press Ctrl+C to stop.'
& $python scripts/serve.py
