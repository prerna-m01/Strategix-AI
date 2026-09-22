# Strategix AI — Claude Code Instructions

## Repository

`C:\Strategix-AI` is the actual source-code repository for Strategix AI. All code, tests, and configuration live here. Nothing in this file changes how source code is written or reviewed — it only governs how project *memory* is handled.

## External Persistent Memory

This project's persistent, cross-session memory lives outside this repo, in the Obsidian vault:

- Vault root: `C:\AI-Memory-Vault\AI-Memory-Vault`
- Primary project memory folder: `C:\AI-Memory-Vault\AI-Memory-Vault\02-Projects\Strategix-AI`
  - `Overview.md` is the current project-overview note (purpose, architecture, stack, status, decisions, known issues, next steps — all verified against the actual repo).

The vault is the source of truth for durable Strategix AI project knowledge. **Do not create a second, independent memory system for this project** (no separate `MEMORY.md`/notes system inside `C:\Strategix-AI` for project knowledge — this file only points to the vault).

When vault instructions and skills are relevant, follow:
- `C:\AI-Memory-Vault\AI-Memory-Vault\CLAUDE.md` — the vault's own governing rules (read before writing, prefer updating over duplicating, never invent, preserve prior decisions, keep notes concise).
- `C:\AI-Memory-Vault\AI-Memory-Vault\Skills\project-manager\SKILL.md` — the project-manager skill: identify the project → find the existing note → read it → update rather than duplicate → preserve prior decisions → distinguish current status from planned work.

## Working with vault memory

- Before a significant project decision (e.g. choosing an architecture direction, picking a use case, deciding a schema/data convention), check the relevant existing note(s) in `02-Projects\Strategix-AI` first.
- Retrieve only what's relevant to the task at hand — do not read the entire vault, and do not read unrelated projects/folders (`01-Memory`, `03-Learning`, `04-Work`, other `02-Projects\*`, etc.) unless the task actually needs them.
- Never invent project information. If something can't be verified from the repo or existing memory, say so rather than guessing.

## Recognizing durable information automatically

While working in this repo, recognize the following as durable project information, worth persisting to the vault **without waiting for an explicit "save this"**:

- Architectural decisions
- Important implementation decisions
- Major feature changes
- Discovered technical limitations
- Important bugs and their root causes
- Successful solutions/fixes worth remembering
- Project status changes (e.g. a module moving from planned → implemented)
- Important experiments and their results
- Meaningful next steps

Do **not** persist: casual conversation, temporary/in-progress debugging attempts, trivial questions, or one-time calculations.

When durable information is found:
1. Identify which existing vault note it belongs in (usually `02-Projects\Strategix-AI\Overview.md`, or another note in that folder if one is more specific).
2. Read that note first.
3. Update it in place — preserve still-valid prior decisions, and replace outdated information only when a newer explicit decision supersedes it (don't silently drop history that's still useful).
4. Keep entries concise; avoid duplicating the same fact across multiple notes.
5. Create a new note in `02-Projects\Strategix-AI` only when the information doesn't fit an existing note and a new note would genuinely improve organization — don't create files by default.

## Boundaries

- Never modify source code in `C:\Strategix-AI` merely to record or update memory. Memory updates are writes to the vault only.
- The user should not need to manually maintain the Obsidian vault day-to-day — capturing and updating durable project memory during normal work is expected to happen automatically, per the rules above.
