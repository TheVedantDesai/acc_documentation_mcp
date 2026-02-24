"""
Autodesk Inventor & Vault API Documentation MCP Server
------------------------------------------------------
Provides AI tools with accurate context from local ChromaDB vector store.

Quick start:
    1. Run setup.ps1 to install dependencies
    2. Run start_server.ps1 to launch the server
    3. Configure your MCP client (see README.md)
"""

import os
import sys
import logging
import chromadb
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
import mcp.types as types

# ── Logging (MUST go to stderr — stdout is the MCP stdio transport) ──────────
logging.basicConfig(
    level=logging.INFO,
    format="[MCP] %(message)s",
    stream=sys.stderr,
)
log = logging.getLogger(__name__)

# ── Configuration ────────────────────────────────────────────────────────────
_SCRIPT_DIR     = os.path.dirname(os.path.abspath(__file__))
DB_PATH         = os.path.join(_SCRIPT_DIR, "..", "data", "autodesk_vectordb")
COLLECTION      = "vault_inventor_api"     # same collection name
DEFAULT_RESULTS = 5                        # chunks returned per query
MAX_RESULTS     = 10                       # hard cap so context window isn't blown

# ── Init ChromaDB ─────────────────────────────────────────────────────────────
try:
    log.info("Connecting to ChromaDB at: %s", os.path.abspath(DB_PATH))
    chroma_client = chromadb.PersistentClient(path=DB_PATH)
    collection = chroma_client.get_collection(name=COLLECTION)
    log.info("Collection loaded — %d chunks ready", collection.count())
except Exception as exc:
    log.error("Failed to load ChromaDB: %s", exc)
    log.error("Make sure the vector DB exists at: %s", os.path.abspath(DB_PATH))
    log.error("Run 'python create_vector_db.py' to build it, or see README.md.")
    sys.exit(1)

# ── MCP Server ────────────────────────────────────────────────────────────────
server = Server("inventor-docs")


@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="search_inventor_docs",
            description=(
                "Search Autodesk Inventor and Vault API documentation. "
                "Use this whenever writing code that uses the Inventor API, Vault API, "
                "iLogic, or any Autodesk desktop plugin. "
                "Returns relevant API reference chunks including method signatures, "
                "properties, parameters, return types, and remarks."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": (
                            "Natural language or API-specific query. Examples: "
                            "'How to save a PartDocument', "
                            "'AddByDefinition parameters', "
                            "'Vault CheckOut method'"
                        )
                    },
                    "n_results": {
                        "type": "integer",
                        "description": f"Number of results to return (default {DEFAULT_RESULTS}, max {MAX_RESULTS})",
                        "default": DEFAULT_RESULTS
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="lookup_inventor_class",
            description=(
                "Look up all documentation chunks for a specific Inventor or Vault class. "
                "Use when you know the exact class name and want complete API coverage. "
                "More precise than search for known class names."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "class_name": {
                        "type": "string",
                        "description": "Exact class name, e.g. 'PartDocument', 'AssemblyDocument', 'VaultServer'"
                    }
                },
                "required": ["class_name"]
            }
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:

    # ── Tool 1: Semantic search ───────────────────────────────────────────────
    if name == "search_inventor_docs":
        query = arguments.get("query", "").strip()
        if not query:
            return [TextContent(type="text", text="Error: query cannot be empty.")]

        n = min(int(arguments.get("n_results", DEFAULT_RESULTS)), MAX_RESULTS)

        results = collection.query(
            query_texts=[query],
            n_results=n,
            include=["documents", "metadatas", "distances"]
        )

        return [TextContent(type="text", text=_format_results(results, query))]

    # ── Tool 2: Exact class lookup via metadata filter ────────────────────────
    elif name == "lookup_inventor_class":
        class_name = arguments.get("class_name", "").strip()
        if not class_name:
            return [TextContent(type="text", text="Error: class_name cannot be empty.")]

        # Use ChromaDB's where filter to match source filename containing class name
        # Works because your filenames are like "Inventor.PartDocument.Method.md"
        results = collection.query(
            query_texts=[class_name],
            n_results=MAX_RESULTS,
            where={"source": {"$contains": class_name}},
            include=["documents", "metadatas", "distances"]
        )

        # Fallback: if $contains isn't supported in your ChromaDB version, use semantic search
        if not results["documents"][0]:
            results = collection.query(
                query_texts=[f"{class_name} class methods properties"],
                n_results=MAX_RESULTS,
                include=["documents", "metadatas", "distances"]
            )

        return [TextContent(type="text", text=_format_results(results, class_name))]

    else:
        return [TextContent(type="text", text=f"Unknown tool: {name}")]


def _format_results(results: dict, query: str) -> str:
    """
    Format ChromaDB query results into clean markdown for the AI.
    Each chunk is clearly separated with its source file and similarity score.
    """
    docs      = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]

    if not docs:
        return f"No documentation found for: '{query}'"

    output = [f"## Inventor/Vault API Docs — Results for: `{query}`\n"]

    for i, (doc, meta, dist) in enumerate(zip(docs, metadatas, distances), 1):
        source     = meta.get("source", "unknown")
        similarity = round((1 - dist) * 100, 1)   # cosine distance → similarity %

        output.append(f"### Result {i} — `{source}` (similarity: {similarity}%)")
        output.append(doc.strip())
        output.append("---")

    return "\n\n".join(output)


# ── Entry point ───────────────────────────────────────────────────────────────
async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())