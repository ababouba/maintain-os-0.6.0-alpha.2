$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root
$env:PYTHONPATH = Join-Path $Root 'runtime'
$Database = Join-Path $Root 'data\maintain-os.sqlite3'
python -m maintain_os --db $Database
