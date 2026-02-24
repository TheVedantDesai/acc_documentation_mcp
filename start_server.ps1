<#
.SYNOPSIS
    Start the Autodesk Documentation MCP Server.
.DESCRIPTION
    Launches the MCP server via uv (preferred) or the local venv.
    This script is mainly for testing — MCP clients launch server.py directly.
.NOTES
    Usage: .\start_server.ps1
#>

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition

Write-Host "Starting Autodesk Docs MCP Server..." -ForegroundColor Cyan

# Try uv first (preferred)
$hasUv = $false
try {
    & uv --version 2>&1 | Out-Null
    $hasUv = $true
}
catch {}

if ($hasUv) {
    Write-Host "Using uv to launch server..." -ForegroundColor DarkGray
    Push-Location $ScriptDir
    try {
        & uv run python src/server.py
    }
    finally {
        Pop-Location
    }
}
else {
    # Fallback: use local venv
    $venvPython = Join-Path $ScriptDir ".venv\Scripts\python.exe"
    if (Test-Path $venvPython) {
        Write-Host "Using local venv..." -ForegroundColor DarkGray
        & $venvPython (Join-Path $ScriptDir "src/server.py")
    }
    else {
        Write-Host "ERROR: Neither uv nor a local .venv found." -ForegroundColor Red
        Write-Host "Run .\setup.ps1 first to install dependencies." -ForegroundColor Red
        exit 1
    }
}
