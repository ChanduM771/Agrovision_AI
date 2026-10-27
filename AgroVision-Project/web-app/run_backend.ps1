$ErrorActionPreference = 'Stop'

Set-Location $PSScriptRoot

if (-not (Test-Path '.\venv\Scripts\python.exe')) {
    Write-Host 'Creating virtual environment...'
    py -3.14 -m venv venv
}

Write-Host 'Installing backend requirements...'
.\venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt

Write-Host 'Starting Agro Vision AI backend...'
.\venv\Scripts\python.exe .\backend\app.py
