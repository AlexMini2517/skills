---
name: chat-to-second-brain
description: Esporta la chat corrente di Antigravity IDE (da transcript_full.jsonl) convertendola in Markdown pulito compatibile con Obsidian e salvandola in second-brain. Usa questa skill quando l'utente chiede di salvare la chat, archiviare la conversazione nel second brain, esportare la sessione, creare un riepilogo/nota della chat corrente o dice "salva questa chat", "esporta in second brain", "archivia chat".
---

# Chat to Second Brain

Questa skill esporta l'intera cronologia della conversazione attiva in Antigravity IDE convertendola in una nota Markdown formattata per Obsidian, salvandola direttamente in:
`D:\Users\Alex\Documents\MEGA\2-learning\coding\markdown\4. Archive\llm-logs`

## Come funziona

1. Individua il file di log `transcript_full.jsonl` della chat corrente (all'interno di `C:\Users\Alex\.gemini\antigravity-ide\brain\<conversation-id>\.system_generated\logs\`).
2. Estrae tutti i turni di dialogo:
   - **Utente**: prompt puliti (rimuove i tag XML interni come `<USER_REQUEST>`, `<ADDITIONAL_METADATA>`, ecc.).
   - **Strumenti**: riassunti in callout collassabili Obsidian (`> [!abstract]- 🛠️ Azioni eseguite`) con dettagli compatti.
   - **Assistente**: risposte complete con blocchi di codice, tabelle e formattazione markdown intatta.
3. Genera il frontmatter YAML per Obsidian (data, ID conversazione, tag, conteggio turni).
4. Se la chat era già stata esportata in precedenza, **aggiorna la stessa nota** senza creare duplicati.

## Esecuzione

Quando l'utente richiede di esportare o salvare la chat, esegui lo script Python tramite `uv run`:

```powershell
uv run python "d:\Users\Alex\Documents\MEGA\2-learning\coding\markdown\3. Resources\skills\skills\chat-to-second-brain\scripts\export_chat.py"
```

### Parametri opzionali

- `--conversation-id <id>`: Specifica un ID conversazione esplicito (di default rileva automaticamente la conversazione corrente/più recente).
- `--title "<titolo>"`: Assegna un titolo personalizzato alla nota invece di dedurlo automaticamente dal primo prompt.
- `--output-dir "<percorso>"`: Cartella alternativa se l'utente desidera un'altra destinazione.

Esempio con conversation ID corrente e titolo:
```powershell
uv run python "d:\Users\Alex\Documents\MEGA\2-learning\coding\markdown\3. Resources\skills\skills\chat-to-second-brain\scripts\export_chat.py" --conversation-id "40688800-5c0c-4c95-b3de-7ae7d47fb549" --title "Configurazione bash-guard per Pi Agent"
```

## Output atteso

Lo script restituisce il percorso della nota creata o aggiornata in:
`D:\Users\Alex\Documents\MEGA\2-learning\coding\markdown\4. Archive\llm-logs\YYYY-MM-DD_HHmm_slug.md`

Comunica all'utente il percorso del file generato con un link markdown cliccabile.
