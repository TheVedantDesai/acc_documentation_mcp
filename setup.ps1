<#
.SYNOPSIS
    One-time setup for the Autodesk Documentation MCP Server.
.DESCRIPTION
    Checks prerequisites, installs dependencies, verifies the vector database,
    and prints MCP client configuration snippets.
.NOTES
    Run this script once on a new machine after cloning/copying the project.
    Usage: .\setup.ps1
#>

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$ProjectRoot = Split-Path -Parent $ScriptDir

Write-Host ""
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host "  Autodesk Docs MCP Server — Setup" -ForegroundColor Cyan
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host ""

# ── Step 1: Check Python ──────────────────────────────────────────────────────
Write-Host "[1/4] Checking Python..." -ForegroundColor Yellow

$pythonCmd = $null
foreach ($cmd in @("python", "python3", "py")) {
    try {
        $ver = & $cmd --version 2>&1
        if ($ver -match 'Python (\d+)\.(\d+)') {
            $major = [int]$Matches[1]
            $minor = [int]$Matches[2]
            if ($major -ge 3 -and $minor -ge 11) {
                $pythonCmd = $cmd
                Write-Host "  Found: $ver" -ForegroundColor Green
                break
            }
            else {
                Write-Host "  Found $ver but need 3.11+, trying next..." -ForegroundColor DarkYellow
            }
        }
    }
    catch {
        continue
    }
}

if (-not $pythonCmd) {
    Write-Host "  ERROR: Python 3.11+ not found!" -ForegroundColor Red
    Write-Host "  Download from: https://www.python.org/downloads/" -ForegroundColor Red
    Write-Host "  Make sure to check 'Add Python to PATH' during installation." -ForegroundColor Red
    exit 1
}

# ── Step 2: Check/Install uv ─────────────────────────────────────────────────
Write-Host ""
Write-Host "[2/4] Checking uv package manager..." -ForegroundColor Yellow

$hasUv = $false
try {
    $uvVer = & uv --version 2>&1
    Write-Host "  Found: uv $uvVer" -ForegroundColor Green
    $hasUv = $true
}
catch {
    Write-Host "  uv not found. Installing..." -ForegroundColor DarkYellow
    try {
        Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression
        $hasUv = $true
        Write-Host "  uv installed successfully!" -ForegroundColor Green
        Write-Host "  NOTE: You may need to restart your terminal for uv to be on PATH." -ForegroundColor DarkYellow
    }
    catch {
        Write-Host "  WARNING: Could not install uv automatically." -ForegroundColor Red
        Write-Host "  Install manually: https://docs.astral.sh/uv/getting-started/installation/" -ForegroundColor Red
        Write-Host "  Falling back to pip..." -ForegroundColor DarkYellow
    }
}

# ── Step 3: Install dependencies ─────────────────────────────────────────────
Write-Host ""
Write-Host "[3/4] Installing Python dependencies..." -ForegroundColor Yellow

Push-Location $ScriptDir
try {
    if ($hasUv) {
        Write-Host "  Running: uv sync" -ForegroundColor DarkGray
        & uv sync
        if ($LASTEXITCODE -ne 0) { throw "uv sync failed" }
        Write-Host "  Dependencies installed via uv!" -ForegroundColor Green
    }
    else {
        Write-Host "  Creating virtual environment..." -ForegroundColor DarkGray
        & $pythonCmd -m venv .venv
        
        $activateScript = Join-Path $ScriptDir ".venv\Scripts\Activate.ps1"
        if (Test-Path $activateScript) {
            & $activateScript
        }

        Write-Host "  Installing packages via pip..." -ForegroundColor DarkGray
        & $pythonCmd -m pip install --upgrade pip | Out-Null
        & $pythonCmd -m pip install chromadb mcp tqdm beautifulsoup4 markdownify
        if ($LASTEXITCODE -ne 0) { throw "pip install failed" }
        Write-Host "  Dependencies installed via pip!" -ForegroundColor Green
    }
}
finally {
    Pop-Location
}

# ── Step 4: Check Vector Database ────────────────────────────────────────────
Write-Host ""
Write-Host "[4/4] Checking vector database..." -ForegroundColor Yellow

$dbPath = Join-Path $ProjectRoot "autodesk_vectordb"
$dbFile = Join-Path $dbPath "chroma.sqlite3"

if (Test-Path $dbFile) {
    $sizeMB = [math]::Round((Get-Item $dbFile).Length / 1MB, 1)
    Write-Host "  Vector DB found: $dbFile ($sizeMB MB)" -ForegroundColor Green
}
else {
    Write-Host "  WARNING: Vector database not found at '$dbPath'" -ForegroundColor Red
    Write-Host ""
    
    $docsPath = Join-Path $ProjectRoot "_autodesk_docs"
    if (Test-Path $docsPath) {
        Write-Host "  Markdown docs found. You can rebuild the database by running:" -ForegroundColor DarkYellow
        Write-Host "    cd $ScriptDir" -ForegroundColor White
        Write-Host "    uv run python main.py" -ForegroundColor White
    }
    else {
        Write-Host "  No markdown docs found either. You need to either:" -ForegroundColor Red
        Write-Host "    1. Copy 'autodesk_vectordb/' folder from the source machine, OR" -ForegroundColor White
        Write-Host "    2. Copy 'chm_docs/' folder (HTML files) and run 'uv run python main.py'" -ForegroundColor White
    }
}

# ── Done: Print MCP config snippets ──────────────────────────────────────────
Write-Host ""
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host "  Setup Complete!" -ForegroundColor Green
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host ""

# $serverPath = (Join-Path $ScriptDir "server.py").Replace("\", "/")
$scriptDirUnix = $ScriptDir.Replace("\", "/")

Write-Host "To start the server manually:" -ForegroundColor Yellow
Write-Host "  .\start_server.ps1" -ForegroundColor White
Write-Host ""
Write-Host "Add this to your MCP client config:" -ForegroundColor Yellow
Write-Host ""

Write-Host "── Claude Desktop (~/.claude/claude_desktop_config.json) ──" -ForegroundColor DarkCyan
Write-Host @"
{
  "mcpServers": {
    "inventor-docs": {
      "command": "uv",
      "args": ["run", "--directory", "$scriptDirUnix", "python", "server.py"]
    }
  }
}
"@ -ForegroundColor White

Write-Host ""
Write-Host "── Cursor (.cursor/mcp.json) ──" -ForegroundColor DarkCyan
Write-Host @"
{
  "mcpServers": {
    "inventor-docs": {
      "command": "uv",
      "args": ["run", "--directory", "$scriptDirUnix", "python", "server.py"]
    }
  }
}
"@ -ForegroundColor White

Write-Host ""
Write-Host "── Gemini CLI (.gemini/settings.json) ──" -ForegroundColor DarkCyan
Write-Host @"
{
  "mcpServers": {
    "inventor-docs": {
      "command": "uv",
      "args": ["run", "--directory", "$scriptDirUnix", "python", "server.py"]
    }
  }
}
"@ -ForegroundColor White

Write-Host ""
Write-Host "── VS Code (.vscode/mcp.json) ──" -ForegroundColor DarkCyan
Write-Host @"
{
  "servers": {
    "inventor-docs": {
      "command": "uv",
      "args": ["run", "--directory", "$scriptDirUnix", "python", "server.py"]
    }
  }
}
"@ -ForegroundColor White
Write-Host ""

# Wait for User Input to Close
Write-Host "Press any key to continue..."
[void][System.Console]::ReadKey($true)