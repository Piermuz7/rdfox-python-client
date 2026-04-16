# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Setup

```bash
python -m venv .venv
source .venv/Scripts/activate   # Windows Git Bash
pip install requests
```

## Running the demo

A running RDFox instance is required (default: `http://localhost:12110`). Execute the end-to-end example from the README directly in a Python REPL or script:

```python
from rdfox_client import RDFoxClient
client = RDFoxClient(base_url="http://localhost:12110", data_store="family")
```

Sample data lives in `data.ttl` (Turtle RDF, Griffin family) and `hasChild.dlog` (a single Datalog rule deriving `:hasChild` from `:hasParent`).

## Architecture

The entire library is a single file: `rdfox_client.py`. `RDFoxClient` wraps the RDFox REST API with one method per operation:

| Method | HTTP verb | Endpoint |
|---|---|---|
| `create_data_store` | `POST` | `/datastores/{store}` |
| `import_data` | `PATCH` | `/datastores/{store}/content` |
| `run_query` | `GET` | `/datastores/{store}/sparql` |
| `insert_data_via_sparql` | `POST` | `/datastores/{store}/sparql` |
| `add_rules` | `POST` | `/datastores/{store}/content` |
| `delete_facts` | `PATCH` | `/datastores/{store}/content` |

All public methods raise `RuntimeError` on non-2xx responses via the `_check` helper. `_ds_url` builds the per-store URL prefix.

## MCP / secrets

`.mcp.json` is gitignored — it contains a GitHub PAT for the GitHub MCP server. Do not commit it.
