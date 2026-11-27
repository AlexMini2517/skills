#!/usr/bin/env python3
"""
export_chat.py

Legge il transcript_full.jsonl della conversazione corrente (o specificata) di Antigravity IDE,
lo converte in formato Markdown ottimizzato per Obsidian e lo salva nel Second Brain:
d:/Users/Alex/Documents/MEGA/2-learning/coding/markdown/4. Archive/llm-logs/

Uso:
  uv run python export_chat.py
  uv run python export_chat.py --conversation-id 40688800-5c0c-4c95-b3de-7ae7d47fb549
  uv run python export_chat.py --output-dir "percorso/personalizzato"
"""

import argparse
import datetime
import json
import os
import re
import sys
from pathlib import Path

DEFAULT_BRAIN_DIR = Path(r"C:\Users\Alex\.gemini\antigravity-ide\brain")
DEFAULT_OUTPUT_DIR = Path(r"d:\Users\Alex\Documents\MEGA\2-learning\coding\markdown\4. Archive\llm-logs")


import unicodedata


def slugify(text: str, max_length: int = 45) -> str:
    """Crea uno slug valido per il filesystem da una stringa, normalizzando i caratteri accentati."""
    clean = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    clean = re.sub(r"/[\w-]+(\s+\w+)?", "", clean)
    clean = re.sub(r"@\[.*?\]", "", clean)
    clean = re.sub(r"<.*?>", "", clean)
    clean = clean.replace("\r", " ").replace("\n", " ")
    clean = re.sub(r"[^\w\s-]", "", clean)
    clean = re.sub(r"[\s_-]+", "_", clean).strip("_").lower()
    if not clean:
        clean = "conversazione"
    return clean[:max_length].rstrip("_")


def find_latest_transcript(brain_dir: Path) -> tuple[str, Path]:
    """Trova la conversazione pi recente in Antigravity IDE."""
    candidates = []
    if not brain_dir.exists():
        raise FileNotFoundError(f"Directory brain non trovata: {brain_dir}")

    for entry in brain_dir.iterdir():
        if entry.is_dir() and entry.name != "tempmediaStorage":
            tf = entry / ".system_generated" / "logs" / "transcript_full.jsonl"
            if tf.exists() and tf.stat().st_size > 0:
                candidates.append((tf.stat().st_mtime, entry.name, tf))
            else:
                # Fallback al transcript.jsonl se full non esiste
                t = entry / ".system_generated" / "logs" / "transcript.jsonl"
                if t.exists() and t.stat().st_size > 0:
                    candidates.append((t.stat().st_mtime, entry.name, t))

    if not candidates:
        raise FileNotFoundError(f"Nessun transcript trovato in: {brain_dir}")

    candidates.sort(reverse=True)
    return candidates[0][1], candidates[0][2]


def find_existing_note_for_conversation(output_dir: Path, conv_id: str) -> Path | None:
    """Cerca se esiste gi una nota esportata per questa conversation_id per aggiornarla."""
    if not output_dir.exists():
        return None
    for md_file in output_dir.glob("*.md"):
        try:
            content = md_file.read_text(encoding="utf-8", errors="ignore")
            if f'conversation_id: "{conv_id}"' in content or f"conversation_id: '{conv_id}'" in content or f"conversation_id: {conv_id}" in content:
                return md_file
        except Exception:
            continue
    return None


def format_iso_time(iso_str: str) -> str:
    """Formatta timestamp ISO in orario leggibile HH:MM."""
    if not iso_str:
        return ""
    try:
        dt = datetime.datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        # Converte a fuso orario locale approssimato o mantiene locale
        return dt.strftime("%H:%M")
    except Exception:
        return ""


def clean_user_content(raw: str) -> str:
    """Pulisce il testo del prompt utente rimuovendo wrapper XML e metadati interni."""
    match = re.search(r"<USER_REQUEST>(.*?)</USER_REQUEST>", raw, re.DOTALL)
    text = match.group(1).strip() if match else raw.strip()
    return text


def parse_transcript(transcript_path: Path) -> tuple[list[dict], dict]:
    """Estrae i turni della conversazione e i metadati generali."""
    turns: list[dict] = []
    current_turn: dict | None = None
    meta = {
        "start_time": "",
        "end_time": "",
        "first_user_request": "",
    }

    with open(transcript_path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            try:
                data = json.loads(line)
            except Exception:
                continue

            stype = data.get("type")
            source = data.get("source")
            created_at = data.get("created_at", "")

            if not meta["start_time"] and created_at:
                meta["start_time"] = created_at
            if created_at:
                meta["end_time"] = created_at

            if stype == "USER_INPUT":
                if current_turn:
                    turns.append(current_turn)
                user_text = clean_user_content(data.get("content", ""))
                if not meta["first_user_request"]:
                    meta["first_user_request"] = user_text
                current_turn = {
                    "user": user_text,
                    "user_time": created_at,
                    "tools": [],
                    "assistant": [],
                    "assistant_time": "",
                }
            elif source == "MODEL" and stype == "PLANNER_RESPONSE" and current_turn:
                # Traccia tool calls
                for tc in data.get("tool_calls", []):
                    tname = tc.get("name", "tool")
                    args = tc.get("args", {})
                    summary = args.get("toolSummary") or args.get("toolAction")
                    if not summary:
                        # Fallback a un argomento chiave utile
                        if "AbsolutePath" in args:
                            summary = Path(args["AbsolutePath"]).name
                        elif "TargetFile" in args:
                            summary = Path(args["TargetFile"]).name
                        elif "CommandLine" in args:
                            cmd = args["CommandLine"].strip().replace("\n", " ")
                            summary = cmd[:50] + ("..." if len(cmd) > 50 else "")
                    action_str = f"`{tname}`" + (f": {summary}" if summary else "")
                    current_turn["tools"].append(action_str)

                # Traccia risposte testuali
                content = data.get("content")
                if content and content.strip():
                    current_turn["assistant"].append(content.strip())
                    current_turn["assistant_time"] = created_at

    if current_turn:
        turns.append(current_turn)

    return turns, meta


def build_markdown(conv_id: str, turns: list[dict], meta: dict, custom_title: str | None = None) -> tuple[str, str]:
    """Genera il documento Markdown per Obsidian."""
    # Data formattata
    start_dt_str = meta["start_time"]
    try:
        start_dt = datetime.datetime.fromisoformat(start_dt_str.replace("Z", "+00:00"))
        date_display = start_dt.strftime("%Y-%m-%d %H:%M")
        date_filename = start_dt.strftime("%Y-%m-%d_%H%M")
    except Exception:
        now = datetime.datetime.now()
        date_display = now.strftime("%Y-%m-%d %H:%M")
        date_filename = now.strftime("%Y-%m-%d_%H%M")

    # Titolo
    if custom_title:
        title = custom_title
    else:
        # Ricava un titolo leggibile dal primo messaggio esplorando tutte le righe
        title = ""
        first_req = meta["first_user_request"]
        for line in first_req.split("\n"):
            cleaned = line.strip()
            cleaned = re.sub(r"^/[a-zA-Z0-9_-]+(\s+[a-zA-Z0-9_-]+)?", "", cleaned).strip()
            cleaned = re.sub(r"^@\[.*?\]", "", cleaned).strip()
            if cleaned and len(cleaned) > 3:
                title = cleaned[:70].strip()
                break
        if not title:
            title = "Conversazione Antigravity"

    title_clean = title.replace('"', '\\"')

    lines: list[str] = [
        "---",
        f'title: "{title_clean}"',
        f"date: {date_display}",
        f'conversation_id: "{conv_id}"',
        f"turns: {len(turns)}",
        "tags:",
        "  - ai/antigravity",
        "  - chat-log",
        "  - second-brain",
        "---",
        "",
        f"# {title}",
        "",
        f"> [!info] Metadati Chat",
        f"> **Data**: {date_display}  ",
        f"> **ID Conversazione**: `{conv_id}`  ",
        f"> **Turni di conversazione**: {len(turns)}",
        "",
        "---",
        "",
    ]

    for i, turn in enumerate(turns, 1):
        u_time = format_iso_time(turn["user_time"])
        time_suffix = f" ({u_time})" if u_time else ""
        lines.append(f"### 👤 Utente{time_suffix}")
        lines.append("")
        lines.append(turn["user"])
        lines.append("")

        a_time = format_iso_time(turn["assistant_time"])
        a_suffix = f" ({a_time})" if a_time else ""
        lines.append(f"### 🤖 Assistant{a_suffix}")
        lines.append("")

        if turn["tools"]:
            lines.append(f"> [!abstract]- 🛠️ Azioni eseguite ({len(turn['tools'])})")
            for t in turn["tools"]:
                lines.append(f"> - {t}")
            lines.append("")

        if turn["assistant"]:
            assistant_body = "\n\n".join(turn["assistant"])
            lines.append(assistant_body)
        else:
            lines.append("*(Nessuna risposta testuale - solo esecuzione tool)*")

        lines.append("")
        lines.append("---")
        lines.append("")

    slug = slugify(title)
    default_filename = f"{date_filename}_{slug}.md"
    return "\n".join(lines), default_filename


def main():
    parser = argparse.ArgumentParser(description="Esporta la chat corrente di Antigravity IDE in Obsidian Markdown.")
    parser.add_argument("--conversation-id", "-c", help="ID della conversazione da esportare")
    parser.add_argument("--transcript", "-t", help="Percorso diretto al file transcript_full.jsonl")
    parser.add_argument("--output-dir", "-o", default=str(DEFAULT_OUTPUT_DIR), help="Cartella di destinazione del Second Brain")
    parser.add_argument("--title", help="Titolo personalizzato per la nota")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if args.transcript:
        tf_path = Path(args.transcript)
        conv_id = args.conversation_id or tf_path.parent.parent.name
    elif args.conversation_id:
        conv_id = args.conversation_id
        tf_path = DEFAULT_BRAIN_DIR / conv_id / ".system_generated" / "logs" / "transcript_full.jsonl"
        if not tf_path.exists():
            tf_path = DEFAULT_BRAIN_DIR / conv_id / ".system_generated" / "logs" / "transcript.jsonl"
    else:
        conv_id, tf_path = find_latest_transcript(DEFAULT_BRAIN_DIR)

    if not tf_path.exists():
        print(f"ERRORE: File transcript non trovato: {tf_path}", file=sys.stderr)
        sys.exit(1)

    print(f"Lettura transcript da: {tf_path}")
    print(f"Conversation ID: {conv_id}")

    turns, meta = parse_transcript(tf_path)
    if not turns:
        print("ATTENZIONE: Nessun turno trovato nel transcript.", file=sys.stderr)
        sys.exit(1)

    md_content, default_filename = build_markdown(conv_id, turns, meta, custom_title=args.title)

    # Verifica se esiste gi una nota per questa conversazione
    existing_file = find_existing_note_for_conversation(output_dir, conv_id)
    target_path = existing_file if existing_file else (output_dir / default_filename)

    target_path.write_text(md_content, encoding="utf-8")
    action = "Aggiornata" if existing_file else "Creata"
    print(f"SUCCESSO: {action} nota in Second Brain!")
    print(f"File: {target_path}")
    print(f"Turni esportati: {len(turns)}")


if __name__ == "__main__":
    main()
