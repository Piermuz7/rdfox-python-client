# rdfox-gs

A lightweight Python wrapper around the [RDFox](https://www.oxfordsemantic.tech/rdfox) REST API.

> **Reference docs:** [docs.oxfordsemantic.tech](https://docs.oxfordsemantic.tech/)

## Requirements

- Python 3.8+
- A running RDFox endpoint (default: `http://localhost:12110`)
- [`requests`](https://pypi.org/project/requests/) library

```bash
pip install requests
```

## Usage

```python
from rdfox_client import RDFoxClient

client = RDFoxClient(base_url="http://localhost:12110", data_store="family")
```

### Create a data store

```python
client.create_data_store()
```

### Import Turtle data

```python
turtle_data = """
@prefix : <https://rdfox.com/getting-started/> .

:peter a :Person ; :forename "Peter" ; :marriedTo :lois .
:lois  a :Person ; :forename "Lois" .
"""
client.import_data(turtle_data)
```

### Run a SPARQL SELECT query

```python
response = client.run_query("SELECT ?p ?n WHERE { ?p a :Person . ?p :forename ?n }")
print(response.json())
```

By default the response is `application/sparql-results+json`. Pass a different `accept` string for other formats.

### Insert data via SPARQL UPDATE

```python
client.insert_data_via_sparql(
    "INSERT { ?x :marriedTo ?y } WHERE { ?y :marriedTo ?x }"
)
```

### Add Datalog reasoning rules

```python
client.add_rules("[?p, :hasChild, ?c] :- [?c, :hasParent, ?p] .")
```

Rules are materialised immediately — derived facts become queryable right away.

### Delete facts

```python
client.delete_facts("[:stewie, :hasParent, :lois] .")
```

Deleting an explicit fact also retracts any derived facts that depended on it.

## Example: family knowledge graph

The following end-to-end example uses the included `data.ttl` and `hasChild.dlog` files.

**`data.ttl`** — six members of the Griffin family with `:hasParent`, `:marriedTo`, and `:gender` relationships (21 triples total).  
**`hasChild.dlog`** — a single Datalog rule that derives `:hasChild` from `:hasParent`:

```
[?p, :hasChild, ?c] :- [?c, :hasParent, ?p] .
```

```python
from rdfox_client import RDFoxClient

client = RDFoxClient(base_url="http://localhost:12110", data_store="family")

# 1. Create the data store
client.create_data_store()

# 2. Load the family triples from data.ttl
with open("data.ttl") as f:
    client.import_data(f.read())

# 3. Query all persons and their forenames
response = client.run_query(
    "SELECT ?p ?n WHERE { ?p a :Person . ?p :forename ?n }"
)
print(response.json())

# 4. Make :marriedTo symmetric
client.insert_data_via_sparql(
    "INSERT { ?x :marriedTo ?y } WHERE { ?y :marriedTo ?x }"
)

# 5. Add the :hasChild reasoning rule from hasChild.dlog
with open("hasChild.dlog") as f:
    client.add_rules(f.read())

# 6. Query derived :hasChild relationships (4 results expected)
response = client.run_query("SELECT ?p ?c WHERE { ?p :hasChild ?c }")
print(response.json())

# 7. Delete one fact — derived facts that depended on it are also retracted
client.delete_facts("[:stewie, :hasParent, :lois] .")

# 8. Requery — :lois :hasChild :stewie no longer appears
response = client.run_query("SELECT ?p ?c WHERE { ?p :hasChild ?c }")
print(response.json())
```

## Claude Code

This repo is set up for use with [Claude Code](https://claude.ai/code), Anthropic's CLI coding assistant. Claude Code supports **skills** — reusable prompt files stored in `.claude/skills/` that define how Claude should handle specific tasks.

### What is a skill?

A skill is a Markdown file in `.claude/skills/`. When you invoke `/skill-name` in Claude Code, Claude loads that file as a system prompt and follows its instructions. Skills let you encode project-specific workflows once and reuse them across sessions.

### Creating a skill

Create a new file in `.claude/skills/`:

```bash
touch .claude/skills/my-skill.md
```

Start the file with a YAML frontmatter block, then write instructions in plain Markdown:

```markdown
---
name: my-skill
description: One-line description of what this skill does and when to trigger it.
---

# My Skill

Instructions for Claude...
```

The `description` field tells Claude Code when to auto-trigger the skill based on the user's message.

### Using a skill

Type the skill name as a slash command in Claude Code:

```
/code-review
```

Or just describe what you want — if Claude Code recognises the intent from the `description` field, it triggers the skill automatically (e.g. "review this file" triggers `/code-review`).

### Example: `/code-review`

This repo includes a `code-review` skill at `.claude/skills/code-review.md`. It performs structured, prioritised code reviews across five dimensions: correctness, security, performance, readability, and test coverage.

**Usage:**

```
/code-review            # review the current diff or ask which mode to use
review rdfox_client.py  # auto-triggers the skill from natural language
```

**What it produces:**

```
## Summary
<overall verdict>

## Findings
### 🔴 Critical   — bugs, security issues
### 🟡 Important  — real issues, not blockers
### 🔵 Suggestions — style, minor refactors
### ✅ What's good
```

Each finding includes a file location (`rdfox_client.py:42`), a description, and a concrete fix.

## GitHub MCP Server (Claude Code integration)

This repo is set up to work with the [GitHub MCP Server](https://github.com/github/github-mcp-server), which lets Claude Code interact with GitHub (issues, PRs, code search, etc.) directly from your session.

### 1. Generate a Personal Access Token

1. Go to **GitHub → Settings → Developer settings → Personal access tokens → Fine-grained tokens**
2. Click **Generate new token**
3. Set the required repository permissions (e.g. Contents, Pull requests, Issues)
4. Copy the token — you will not see it again

### 2. Register the MCP server with Claude Code

```bash
claude mcp add-json github '{"type":"http","url":"https://api.githubcopilot.com/mcp","headers":{"Authorization":"Bearer YOUR_GITHUB_PAT"}}'
```

Replace `YOUR_GITHUB_PAT` with the token you just generated. The server is registered globally and available in every Claude Code session.

> Full installation guide: [github.com/github/github-mcp-server](https://github.com/github/github-mcp-server/blob/main/docs/installation-guides/install-claude.md)

## API reference

| Method | Description |
|---|---|
| `create_data_store()` | Create the data store (raises on conflict) |
| `import_data(turtle)` | Import Turtle-formatted RDF; also imports prefix declarations |
| `run_query(sparql, accept?)` | Execute a SPARQL SELECT/ASK; returns raw `requests.Response` |
| `insert_data_via_sparql(update)` | Execute a SPARQL INSERT/DELETE/UPDATE |
| `add_rules(datalog)` | Add Datalog rules and trigger re-materialisation |
| `delete_facts(datalog)` | Delete explicit facts (cascades to derived facts) |
