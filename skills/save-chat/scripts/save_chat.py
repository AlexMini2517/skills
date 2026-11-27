"""Export an Antigravity conversation to Markdown + raw JSONL + artifacts."""

from __future__ import annotations

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import sys


DEFAULT_OUTPUT_DIR = Path(r"D:\Users\Alex\Documents\MEGA\2-learning\coding\markdown\llm-logs")
DEFAULT_BRAIN_ROOT = Path.home() / ".gemini" / "antigravity" / "brain"
EXCLUDED_BRAIN_DIRS = {".system_generated", ".user_uploaded", "scratch"}

USER_REQUEST_RE = re.compile(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", re.DOTALL)
ASK_ANSWER_RE = re.compile(r"^A\d+:\s*(.+)$", re.MULTILINE)
FRONTMATTER_ID_RE = re.compile(r'^conversation_id:\s*["\']?([^"\'\r\n]+)["\']?\s*$', re.MULTILINE)


def slugify(text: str, max_len: int = 60) -> str:
    """Convert text into a filesystem-safe lowercase slug."""
    cleaned = text.lower().strip()
    cleaned = re.sub(r"[^\w\s-]", "", cleaned, flags=re.UNICODE)
    cleaned = re.sub(r"[-\s_]+", "-", cleaned).strip("-")
    if not cleaned:
        return "chat"
    return cleaned[:max_len].rstrip("-")


def parse_iso_date(iso_str: str | None) -> str:
    """Extract YYYY-MM-DD from an ISO timestamp string, falling back to today."""
    if iso_str:
        try:
            return datetime.fromisoformat(iso_str.replace("Z", "+00:00")).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return datetime.now().strftime("%Y-%m-%d")


def load_jsonl(path: Path) -> list[dict]:
    """Read a JSONL file into a list of dicts, skipping blank or malformed lines."""
    records: list[dict] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return records


def extract_user_text(raw_content: str) -> str:
    """Strip Antigravity wrapper tags from USER_INPUT content."""
    match = USER_REQUEST_RE.search(raw_content)
    if match:
        return match.group(1).strip()
    return raw_content.strip()


def extract_ask_answers(raw_content: str) -> str | None:
    """Extract user answers from ask_question GENERIC tool output records."""
    if "Created At:" not in raw_content or "\nA1:" not in raw_content:
        return None
    answers = ASK_ANSWER_RE.findall(raw_content)
    if not answers:
        return None
    if len(answers) == 1:
        return answers[0].strip()
    return "\n".join(f"- {ans.strip()}" for ans in answers)


def find_existing_backup_dir(output_dir: Path, conversation_id: str) -> Path | None:
    """Find an existing chat backup folder matching conversation_id."""
    if not output_dir.exists():
        return None
    for entry in output_dir.iterdir():
        if not entry.is_dir():
            continue
        chat_md = entry / "chat.md"
        if not chat_md.is_file():
            continue
        try:
            head = chat_md.read_text(encoding="utf-8")[:1500]
        except OSError:
            continue
        match = FRONTMATTER_ID_RE.search(head)
        if match and match.group(1).strip() == conversation_id:
            return entry
    return None


def resolve_target_dir(
    output_dir: Path,
    conversation_id: str,
    date_str: str,
    title: str,
) -> tuple[Path, bool]:
    """Return (target_dir, is_update)."""
    existing = find_existing_backup_dir(output_dir, conversation_id)
    if existing is not None:
        return existing, True

    base_name = f"{date_str}_{slugify(title)}"
    candidate = output_dir / base_name
    if candidate.exists():
        candidate = output_dir / f"{base_name}_{conversation_id[:8]}"
    return candidate, False


def copy_raw_logs(logs_dir: Path, target_dir: Path) -> list[str]:
    """Copy transcript.jsonl and transcript_full.jsonl to the backup root."""
    target_dir.mkdir(parents=True, exist_ok=True)
    copied: list[str] = []
    for filename in ("transcript.jsonl", "transcript_full.jsonl"):
        src = logs_dir / filename
        if src.is_file():
            shutil.copy2(src, target_dir / filename)
            copied.append(filename)
    return copied


def copy_artifacts(brain_dir: Path, artifacts_target_dir: Path) -> list[str]:
    """Copy user-facing artifacts from brain/<id>/ excluding internal folders."""
    artifact_items = [
        item
        for item in brain_dir.iterdir()
        if item.name not in EXCLUDED_BRAIN_DIRS
    ]
    if not artifact_items:
        if artifacts_target_dir.exists():
            shutil.rmtree(artifacts_target_dir)
        return []

    if artifacts_target_dir.exists():
        shutil.rmtree(artifacts_target_dir)
    artifacts_target_dir.mkdir(parents=True, exist_ok=True)

    copied: list[str] = []
    for item in sorted(artifact_items, key=lambda p: p.name.lower()):
        dest = artifacts_target_dir / item.name
        if item.is_dir():
            shutil.copytree(item, dest)
            for sub in sorted(dest.rglob("*")):
                if sub.is_file():
                    copied.append(sub.relative_to(artifacts_target_dir).as_posix())
        elif item.is_file():
            shutil.copy2(item, dest)
            copied.append(item.name)
    return copied


def build_dialogue(records: list[dict], exclude_last_turn: bool) -> tuple[list[tuple[str, str]], list[str], str | None, str | None]:
    """Extract clean (role, text) turns, models, first_ts, last_ts."""
    if exclude_last_turn:
        last_user_idx = None
        for idx, rec in enumerate(records):
            if rec.get("type") == "USER_INPUT" and rec.get("source") == "USER_EXPLICIT":
                last_user_idx = idx
        if last_user_idx is not None:
            records = records[:last_user_idx]

    turns: list[tuple[str, str]] = []
    models: list[str] = []
    first_ts: str | None = None
    last_ts: str | None = None

    for rec in records:
        ts = rec.get("created_at")
        if ts:
            if first_ts is None:
                first_ts = ts
            last_ts = ts

        model = rec.get("model")
        if model and model not in models:
            models.append(model)

        rec_type = rec.get("type")
        if rec_type == "USER_INPUT":
            text = extract_user_text(rec.get("content", ""))
            if text:
                turns.append(("User", text))
        elif rec_type == "PLANNER_RESPONSE":
            text = (rec.get("content") or "").strip()
            if text:
                turns.append(("Assistant", text))
        elif rec_type == "GENERIC":
            answer_text = extract_ask_answers(rec.get("content", ""))
            if answer_text:
                turns.append(("User (Answer)", answer_text))

    return turns, models, first_ts, last_ts


def yaml_escape(value: str) -> str:
    """Safely quote a string for YAML frontmatter."""
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def render_markdown(
    title: str,
    conversation_id: str,
    date_str: str,
    updated_at: str,
    workspace: str,
    models: list[str],
    artifacts: list[str],
    turns: list[tuple[str, str]],
) -> str:
    """Render the clean chat.md document."""
    lines: list[str] = [
        "---",
        f"title: {yaml_escape(title)}",
        f"conversation_id: {yaml_escape(conversation_id)}",
        f"date: {date_str}",
        f"updated_at: {yaml_escape(updated_at)}",
    ]
    if workspace:
        lines.append(f"workspace: {yaml_escape(workspace)}")
    if models:
        lines.append("models:")
        for m in models:
            lines.append(f"  - {yaml_escape(m)}")
    if artifacts:
        lines.append("artifacts:")
        for art in artifacts:
            lines.append(f"  - {yaml_escape(f'artifacts/{art}')}")
    lines.extend(["---", "", f"# {title}", ""])

    if artifacts:
        lines.append("## Artifacts")
        lines.append("")
        for art in artifacts:
            lines.append(f"- [{art}](artifacts/{art})")
        lines.append("")

    lines.append("## Conversation")
    lines.append("")
    for role, text in turns:
        lines.append(f"### {role}")
        lines.append("")
        lines.append(text)
        lines.append("")

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Backup an Antigravity chat to llm-logs.")
    parser.add_argument(
        "--conversation-id",
        default=os.environ.get("ANTIGRAVITY_CONVERSATION_ID", "").strip(),
        help="Conversation UUID (defaults to ANTIGRAVITY_CONVERSATION_ID).",
    )
    parser.add_argument("--title", default="", help="Short descriptive title for the chat.")
    parser.add_argument("--workspace", default="", help="Workspace path associated with the chat.")
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="Destination root directory for chat backups.",
    )
    parser.add_argument(
        "--brain-root",
        default=str(DEFAULT_BRAIN_ROOT),
        help="Antigravity brain root directory.",
    )
    parser.add_argument(
        "--exclude-last-turn",
        action="store_true",
        help="Exclude the last USER_INPUT and subsequent records from chat.md.",
    )
    args = parser.parse_args()

    if not args.conversation_id:
        print("Error: --conversation-id is required (or set ANTIGRAVITY_CONVERSATION_ID).", file=sys.stderr)
        return 1

    brain_dir = Path(args.brain_root) / args.conversation_id
    logs_dir = brain_dir / ".system_generated" / "logs"
    if not logs_dir.is_dir():
        print(f"Error: Logs directory not found: {logs_dir}", file=sys.stderr)
        return 1

    primary_jsonl = logs_dir / "transcript_full.jsonl"
    if not primary_jsonl.is_file():
        primary_jsonl = logs_dir / "transcript.jsonl"
    if not primary_jsonl.is_file():
        print(f"Error: No transcript JSONL found in {logs_dir}", file=sys.stderr)
        return 1

    records = load_jsonl(primary_jsonl)
    turns, models, first_ts, last_ts = build_dialogue(records, args.exclude_last_turn)

    title = args.title.strip()
    if not title:
        first_user = next((text for role, text in turns if role == "User"), "")
        title = (first_user.splitlines()[0][:60].strip() if first_user else f"chat-{args.conversation_id[:8]}")

    date_str = parse_iso_date(first_ts)
    updated_at = datetime.now().astimezone().isoformat(timespec="seconds")

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    target_dir, is_update = resolve_target_dir(output_dir, args.conversation_id, date_str, title)
    target_dir.mkdir(parents=True, exist_ok=True)

    copied_raw = copy_raw_logs(logs_dir, target_dir)
    copied_artifacts = copy_artifacts(brain_dir, target_dir / "artifacts")

    markdown = render_markdown(
        title=title,
        conversation_id=args.conversation_id,
        date_str=date_str,
        updated_at=updated_at,
        workspace=args.workspace.strip(),
        models=models,
        artifacts=copied_artifacts,
        turns=turns,
    )
    chat_md_path = target_dir / "chat.md"
    chat_md_path.write_text(markdown, encoding="utf-8")

    action = "Updated" if is_update else "Created"
    print(f"{action} backup: {target_dir}")
    print(f"- chat.md: {len(turns)} turns")
    print(f"- raw: {', '.join(copied_raw) if copied_raw else 'none'}")
    print(f"- artifacts/: {len(copied_artifacts)} file(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
