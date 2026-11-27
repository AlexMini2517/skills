<div align="center">

# skills

**Personal agent skills for deterministic debugging, clean rewrites, and guardrails.**

<p align="center">
  <a href="https://github.com/AlexMini2517/skills/stargazers"><img src="https://img.shields.io/github/stars/AlexMini2517/skills?style=flat&color=yellow" alt="Stars"></a>
  <a href="#install"><img src="https://img.shields.io/badge/works_with-30%2B_agents-orange?style=flat" alt="30+ agents"></a>
  <a href="#skills"><img src="https://img.shields.io/badge/skills-11_curated-blue?style=flat" alt="11 skills"></a>
  <a href="https://skills.sh/AlexMini2517/skills"><img src="https://skills.sh/b/AlexMini2517/skills" alt="skills.sh"></a>
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#skills">Skills</a> ·
  <a href="#usage">Usage</a>
</p>

</div>

---

## Install

Install all skills:

```bash
npx skills add AlexMini2517/skills
```

Or pick a specific skill:

```bash
npx skills add AlexMini2517/skills --skill bisection-debugging
```

Update installed skills anytime:

```bash
npx skills update
```

## Skills

| Skill | Description |
| :--- | :--- |
| [**`bisection-debugging`**](./skills/bisection-debugging/SKILL.md) | Binary search for elusive bugs. Disables half the suspects at a time to isolate the exact cause. |
| [**`chat-to-second-brain`**](./skills/chat-to-second-brain/SKILL.md) | Exports the current Antigravity IDE chat (`transcript_full.jsonl`) into clean Obsidian-compatible Markdown notes. |
| [**`code-polish`**](./skills/code-polish/SKILL.md) | Cleans up naming, style, and idioms while preserving exact behavior and logic. |
| [**`expo-sdk-docs`**](./skills/expo-sdk-docs/SKILL.md) | Offline documentation lookup for Expo SDK packages (pinned to your project's version). |
| [**`flash-list`**](./skills/flash-list/SKILL.md) | Enforces reading local `@shopify/flash-list` docs on recycling and memoization before writing list code. |
| [**`logic-rewrite`**](./skills/logic-rewrite/SKILL.md) | Strategic logic rewrite when the core approach, data structure, or algorithm is wrong (beyond simple refactoring). |
| [**`pdf-surgical-editor`**](./skills/pdf-surgical-editor/SKILL.md) | Surgically edits, removes, replaces, or reflows text in compiled PDFs while preserving vector borders, baselines, and metrics. |
| [**`read-only`**](./skills/read-only/SKILL.md) | Strict read-only guardrail. Disables file creation, edits, and deletions for safe audits and reviews. |
| [**`ricerca-integratori`**](./skills/ricerca-integratori/SKILL.md) | Researches and compares dietary supplements by chemical form, certifications, purity, and normalized cost per dose. |
| [**`save-chat`**](./skills/save-chat/SKILL.md) | Backs up and exports Antigravity conversations with clean Markdown (`chat.md`), raw JSONL logs, and artifacts. |
| [**`single-scope-to-course`**](./skills/single-scope-to-course/SKILL.md) | Explains a single file or folder in-depth without context drift across the rest of the codebase. |

## Usage

Trigger skills directly in your agent session:

```markdown
# Bisect a hard-to-find layout or logic bug
> /bisection-debugging The modal cuts off on mobile screens.

# Audit without risking accidental edits
> /read-only Audit our auth flow for edge cases.

# Rewrite flawed data structures or algorithms
> /logic-rewrite Replace the array-based event queue with a circular buffer.
```
