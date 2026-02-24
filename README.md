# Autodesk Inventor & Vault API — MCP Documentation Server

An MCP (Model Context Protocol) server that gives AI coding assistants (Claude, Cursor, Gemini, etc.) instant access to Autodesk Inventor and Vault API documentation via semantic search.

## How It Works

```
CHM Docs (raw HTML)  →  Markdown files (28K+)  →  ChromaDB Vector DB  →  MCP Server
   create_markdowns.py     create_vector_db.py          server.py
```

The server exposes **2 tools** to your AI assistant:

| Tool | Description |
|------|-------------|
| `search_inventor_docs` | Semantic search across all API documentation |
| `lookup_inventor_class` | Look up all docs for a specific class by name |

---

## Quick Start (New PC Setup)

### Prerequisites
- **Python 3.11+** — [Download](https://www.python.org/downloads/) (check "Add to PATH")
- **Vector database** — copy the `autodesk_vectordb/` folder from the source machine

### 1. Copy the project

Copy the folders to the target machine. We recommend placing your CHM files into `data/chm_docs/` if you don't have the vector database built yet.
```
AutodeskDocumentationMCP/
├── data/
│   ├── autodesk_vectordb/     ← pre-built vector DB (~273MB)
│   ├── _autodesk_docs/        ← (optional, markdown files)
│   └── chm_docs/              ← (optional, raw HTML help files)
├── src/                       
├── scripts/
├── setup.ps1
└── ...
```

### 2. Run setup

```powershell
.\setup.ps1
```

This will:
- ✅ Check Python 3.11+ is installed
- ✅ Install `uv` package manager (if missing)
- ✅ Install all Python dependencies
- ✅ Verify the vector database exists
- ✅ Print MCP client configuration snippets

### 3. Configure your MCP client

Add the following to your MCP client config (the setup script will print the exact paths for your machine):

**Claude Desktop** (`~/.claude/claude_desktop_config.json`):
```json
{
  "mcpServers": {
    "inventor-docs": {
      "command": "uv",
      "args": ["run", "--directory", "C:/path/to/acc_documentation_mcp", "python", "src/server.py"]
    }
  }
}
```

**Cursor** (`.cursor/mcp.json`):
```json
{
  "mcpServers": {
    "inventor-docs": {
      "command": "uv",
      "args": ["run", "--directory", "C:/path/to/acc_documentation_mcp", "python", "src/server.py"]
    }
  }
}
```

**Gemini CLI** (`.gemini/settings.json`):
```json
{
  "mcpServers": {
    "inventor-docs": {
      "command": "uv",
      "args": ["run", "--directory", "C:/path/to/acc_documentation_mcp", "python", "src/server.py"]
    }
  }
}
```

**VS Code** (`.vscode/mcp.json` in your workspace, or global User Settings):
```json
{
  "servers": {
    "inventor-docs": {
      "command": "uv",
      "args": ["run", "--directory", "C:/path/to/acc_documentation_mcp", "python", "src/server.py"]
    }
  }
}
```

> **Note:** Replace `C:/path/to/acc_documentation_mcp` with the actual path on your machine. The setup script will output the correct value.

### 4. Test the server manually (optional)

```powershell
.\start_server.ps1
```

---

### Rebuilding the Vector Database

If you need to rebuild the database from scratch (e.g., after receiving updated Autodesk documentation HTML files):

1. Extract the Autodesk CHM HTML contents into `data/chm_docs/`.
2. Run the interactive setup wizard:

```powershell
uv run python src/install_wizard.py
```

The script will detect missing files and automatically guide you through generating the Markdown files and building the final Vector Database.

---

## Project Structure

```
acc_documentation_mcp/
├── data/                        ← All data consolidated here
│   ├── chm_docs/                ← Raw HTML files extracted from CHM
│   ├── _autodesk_docs/          ← Cleaned Markdown files (28K+)
│   └── autodesk_vectordb/       ← ChromaDB vector database (~273MB)
├── src/                         ← Core application code
│   ├── server.py                ← MCP server (2 tools: search + class lookup)
│   └── install_wizard.py        ← Interactive CLI for building data
├── scripts/                     ← Data pipeline and utility scripts
│   ├── create_markdowns.py      ← Converts CHM HTML → clean Markdown
│   ├── create_vector_db.py      ← Ingests Markdown into ChromaDB
│   └── check_sizes.py           ← Utility to audit file sizes
├── setup.ps1                    ← One-time setup script (Windows)
├── start_server.ps1             ← Quick server launch script (Windows)
├── pyproject.toml               ← Python dependencies
└── uv.lock                      ← Locked dependency versions
```

---

## Dependencies

| Package | Purpose |
|---------|---------|
| `mcp` | Model Context Protocol server framework |
| `chromadb` | Vector database for semantic search |
| `beautifulsoup4` | HTML parsing (for CHM conversion) |
| `markdownify` | HTML → Markdown conversion |
| `tqdm` | Progress bars for ingestion scripts |
