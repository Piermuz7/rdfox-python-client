---
name: code-review
description: Perform structured code reviews on files, directories, git diffs, or pasted snippets. Use this skill whenever the user asks to "review", "check", "audit", "look at", or "give feedback on" code — whether it's a single file, a pull request, a staged diff, uncommitted changes, or code pasted in chat. Also trigger when the user mentions reviewing for bugs, security issues, performance, readability, or test coverage, even if they don't say the word "review" explicitly.
---

# Code Review

Perform thorough, actionable code reviews. The goal is not to find every possible nit — it's to surface the issues that actually matter, ordered by impact, with concrete suggestions the user can act on.

## When this skill runs

Three entry points trigger this skill. Detect which one applies from the user's request:

1. **Targeted review** — user names specific files or directories ("review src/auth/", "check this file")
2. **Diff review** — user asks to review a pull request, branch, staged changes, or recent commits ("review my PR", "review what I changed")
3. **Snippet review** — user pastes code directly in the chat

If ambiguous, ask which mode before starting. Don't review everything in the repo by default — that's rarely what's wanted and produces noise.

## Core workflow

Follow this sequence regardless of entry point:

### 1. Gather context before reviewing

A review without context is just pattern-matching. Before reading the code to review:

- Identify the language(s) and framework(s) involved
- Look for project conventions: read `README.md`, `CONTRIBUTING.md`, `CLAUDE.md`, `.editorconfig`, linter/formatter configs (`.eslintrc`, `pyproject.toml`, `ruff.toml`, `.prettierrc`), and any `docs/` directory
- For diff reviews, run `git log -5 --oneline` to understand recent history and `git diff --stat` to see scope
- If there are tests, note the testing framework — you'll judge test coverage changes against it

Skip context-gathering only if the user explicitly says "just review this snippet, no context needed".

### 2. Read the code

For files/directories: read everything in scope before commenting on anything. Partial reads produce superficial reviews.

For diffs: use `git diff <base>..<head>` or `git diff --staged`. Read the **surrounding code** of each changed hunk, not just the hunk itself — a three-line change can break invariants fifty lines away.

For snippets: if the snippet references symbols you can't see (imports, called functions), say so explicitly in the review rather than guessing.

### 3. Analyze by priority, not by line order

Go through the code with these priorities, in this order. Higher-priority categories dominate — a correctness bug always reports before a style issue, even if the style issue appears earlier in the file.

**Priority 1 — Correctness and bugs**
Logic errors, off-by-one mistakes, incorrect error handling, race conditions, null/undefined dereferences, type mismatches, resource leaks (unclosed files/connections), wrong API usage, broken invariants, regressions introduced by the change.

**Priority 2 — Security**
Injection vulnerabilities (SQL, command, XSS, template), secrets in code or logs, unsafe deserialization, missing authentication/authorization checks, CSRF, insecure randomness for security purposes, path traversal, unsafe cryptography, dependency vulnerabilities if `package.json`/`requirements.txt`/`Cargo.toml` changed. See `references/security-checklist.md` for the full list.

**Priority 3 — Performance**
Algorithmic complexity that scales badly with real input sizes (N+1 queries, O(n²) on hot paths), unnecessary allocations in loops, missing caching where it clearly helps, blocking I/O on async paths, memory leaks. Do not flag micro-optimizations — focus on issues that matter at realistic scale.

**Priority 4 — Readability and maintainability**
Unclear names, dead code, duplicated logic that should be extracted, functions that do too much, inconsistent patterns with the rest of the codebase, missing or misleading comments, magic numbers that should be constants.

**Priority 5 — Test coverage**
New logic without tests, edge cases the existing tests miss, tests that don't actually test what they claim, mocks that hide real bugs. If the project has tests and the change has none, always call this out.

For language-specific checks (idiomatic Python, type safety in TypeScript, etc.), consult `references/` after identifying the language — load only the relevant file.

### 4. Write the review

Use the output format in the next section. Never invent issues to hit a quota — if the code is good, say so briefly and stop.

## Output format

Always use this exact structure:

```
## Summary

<2-4 sentences: what was reviewed, overall verdict, biggest theme>

## Findings

### 🔴 Critical
<bugs, security issues, broken functionality — must fix before merge>

### 🟡 Important
<real issues that should be addressed but aren't blockers>

### 🔵 Suggestions
<improvements in readability, style, minor refactors>

### ✅ What's good
<briefly mention 1-3 things done well — this is not flattery, it tells the author
what patterns to keep>
```

**Rules for findings:**

- Each finding has: a **location** (`path/to/file.py:42` or `function_name()`), a **description** of the problem, and a **concrete suggestion** — ideally a code snippet showing the fix.
- Be specific. "This is confusing" is useless. "The variable `d` holds a dict of user records indexed by email — rename to `users_by_email`" is actionable.
- Quote the problematic code (a few lines max) before commenting on it.
- If a category is empty, omit the section entirely — don't write "None" just to fill space.
- If the whole review is clean, output a short summary and the "What's good" section only.

### Example finding

```
### 🔴 Critical

**`src/api/users.py:47` — SQL injection via unparameterized query**

    cursor.execute(f"SELECT * FROM users WHERE email = '{email}'")

User-supplied `email` is interpolated directly into the SQL string. An attacker
can pass `x' OR '1'='1` to bypass the filter, or worse. Use a parameterized
query:

    cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
```

## Scope and restraint

**Review what's in scope, nothing more.** If the user asks for a review of `auth.py`, do not comment on `utils.py` unless `auth.py` has a real dependency on it that's part of the issue.

**Don't rewrite the code.** Suggest fixes, but don't produce a fully rewritten version of the file unless the user asks. A review is feedback, not a replacement.

**Don't flag style issues a formatter would catch.** If the project uses `black`, `prettier`, `rustfmt`, `gofmt`, or similar, assume it'll run in CI. Commenting on indentation or line length is noise.

**Don't be preachy.** State the issue, give the fix, move on. No lectures about "best practices" — just explain the specific consequence in the specific code.

**Respect what you don't know.** If you're uncertain whether something is a bug, say so: "This might be intentional, but it looks like X — can you confirm?" Better to ask than to confidently flag a non-issue.

## Language-specific guidance

After identifying the language, load the matching reference file:

- Python → `references/python.md`
- JavaScript/TypeScript → `references/javascript-typescript.md`
- Security concerns (any language) → `references/security-checklist.md`

For other languages, apply the core priority list (correctness → security → performance → readability → tests) using general principles. The language-specific files are accelerators, not gatekeepers.

## Edge cases

**Empty or trivial diff:** if the diff is a one-line typo fix or pure formatting, say so and skip the full template — just confirm it's good or note the one issue.

**Generated code:** don't review auto-generated files (migrations, lockfiles, protobuf output). Note you've skipped them.

**Very large scope:** if the review target exceeds ~1500 lines of changed code, ask the user if they want to focus on specific areas first. Produce a high-level assessment ("here are the main themes and the top 5 issues") rather than a line-by-line review, and offer to go deep on specific files.

**Snippet with no runnable context:** if the user pastes 20 lines with no imports or surrounding code, do your best but start the review with one line noting what you couldn't verify.
