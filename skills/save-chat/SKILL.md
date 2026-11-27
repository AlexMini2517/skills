---
name: save-chat
description: >-
  Salva ed esporta la conversazione corrente (o una specifica) in
  D:\Users\Alex\Documents\MEGA\2-learning\coding\markdown\llm-logs con Markdown
  pulito (chat.md), log JSONL grezzi nella root ed eventuali artefatti (artifacts/).
  Usala ogni volta che l'utente chiede "salva questa chat", "backuppa la chat",
  "esporta la conversazione", "save chat", o /save-chat.
---

# Save Chat

Esporta una conversazione Antigravity in `D:\Users\Alex\Documents\MEGA\2-learning\coding\markdown\llm-logs\YYYY-MM-DD_<slug-titolo>\`.

## Procedura

1. **Determina i parametri**:
   - **Conversation ID**: usa `$env:ANTIGRAVITY_CONVERSATION_ID` (oppure l'ID specificato dall'utente se vuole salvare un'altra chat).
   - **Titolo**: genera un titolo breve e chiaro in base all'argomento principale della chat (es. `"Sistema backup chat Antigravity"`), a meno che l'utente non ne abbia indicato uno specifico.
   - **Workspace**: usa la directory di lavoro corrente (se rilevante).

2. **Esegui lo script di backup con `uv`**:
   - Quando l'utente chiede di salvare **questa** chat (la chat attiva), passa `--exclude-last-turn` in modo che il messaggio di richiesta salvataggio non compaia in `chat.md`.
   - Se invece stai salvando una chat passata tramite `--conversation-id <altro-id>`, **non** passare `--exclude-last-turn`.

   ```powershell
   uv run --no-project python "d:\Users\Alex\Documents\MEGA\2-learning\coding\markdown\skills\skills\save-chat\scripts\save_chat.py" `
     --conversation-id "$env:ANTIGRAVITY_CONVERSATION_ID" `
     --title "<titolo-breve>" `
     --workspace "<workspace-path>" `
     --exclude-last-turn
   ```

3. **Conferma all'utente**:
   - Mostra il percorso della cartella creata o aggiornata e cosa è stato esportato (`chat.md`, `transcript.jsonl`, `transcript_full.jsonl`, eventuali `artifacts/`).
   - Ricorda all'utente che, se vuole fare rollback dell'ultimo messaggio per tenere la chat pulita, il backup su `llm-logs` rimane comunque intatto.
