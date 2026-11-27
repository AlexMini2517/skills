"""
Mirror offline della doc Expo SDK per piu' versioni contemporaneamente.

Scarica docs/pages/versions/<version>/sdk/**/* da github.com/expo/expo dentro
packages/<version>/... per ciascuna versione richiesta, preservando la
struttura relativa (slug.mdx, slug/index.mdx, slug/topic.mdx, ecc.).

Questo script lo lanci TU manualmente quando vuoi (ri)scaricare/aggiornare le
versioni -- non viene mai eseguito dall'agente. Se non vuoi che i file
scaricati (o questo script) finiscano nel repo insieme a SKILL.md, aggiungi
"extractor.py" e "packages/" al tuo .gitignore.

Uso:
  python extractor.py                 # scarica le versioni di default (54,55,56,57)
  python extractor.py 55 57            # scarica solo queste
  python extractor.py 57 unversioned   # "unversioned" = branch di sviluppo, NON stabile

Raccomandato: imposta GITHUB_TOKEN (o GH_TOKEN) nell'ambiente prima di lanciarlo
(basta un Personal Access Token "classic" senza scope) per evitare il limite di
60 richieste/ora non autenticate -- un run completo su 4 versioni fa decine di
chiamate di listing e puo' avvicinarsi a quel tetto.
"""
import json
import os
import shutil
import sys
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError

OWNER = "expo"
REPO = "expo"
BRANCH = "main"
DEFAULT_VERSIONS = ["54", "55", "56", "57"]

BASE_DIR = Path(__file__).resolve().parent
DEST_DIR = BASE_DIR / "packages"

TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
HEADERS = {"User-Agent": "expo-docs-extractor", "Accept": "application/vnd.github+json"}
if TOKEN:
    HEADERS["Authorization"] = f"Bearer {TOKEN}"
else:
    print(
        "ATTENZIONE: nessun GITHUB_TOKEN impostato. Scaricare piu' versioni puo' "
        "superare il limite di 60 richieste/ora per IP. Vedi il commento in testa "
        "allo script per impostarlo.",
        file=sys.stderr,
    )


def normalize_version(v: str) -> str:
    v = v.strip().lower()
    if v == "unversioned":
        return "unversioned"
    v = v.lstrip("v")
    parts = v.split(".")
    while len(parts) < 3:
        parts.append("0")
    return "v" + ".".join(parts[:3])


def api_list(path: str):
    url = f"https://api.github.com/repos/{OWNER}/{REPO}/contents/{path}?ref={BRANCH}"
    req = Request(url, headers=HEADERS)
    try:
        with urlopen(req, timeout=30) as r:
            return json.load(r)
    except HTTPError as e:
        if e.code == 404:
            return None
        if e.code == 403:
            raise SystemExit(
                f"Rate limit (o permessi insufficienti) su {url}. "
                f"Imposta GITHUB_TOKEN e riprova."
            )
        raise


def walk(remote_path: str, local_root: Path, version_root: str):
    items = api_list(remote_path)
    if items is None:
        print(f"  (percorso non trovato: {remote_path}, salto)")
        return
    for item in items:
        rel = Path(item["path"]).relative_to(version_root)
        out_path = local_root / rel
        if item["type"] == "dir":
            walk(item["path"], local_root, version_root)
        elif item["type"] == "file":
            download_url = item.get("download_url")
            if not download_url:
                print(f"  ATTENZIONE: nessun download_url per {item['path']}, salto")
                continue
            out_path.parent.mkdir(parents=True, exist_ok=True)
            req = Request(download_url, headers={"User-Agent": HEADERS["User-Agent"]})
            with urlopen(req, timeout=60) as r:
                out_path.write_bytes(r.read())
            print(f"  {item['path']} -> {out_path.relative_to(BASE_DIR)}")


def fetch_version(raw_version: str):
    version = normalize_version(raw_version)
    version_root = f"docs/pages/versions/{version}/sdk"
    local_dir = DEST_DIR / version
    if local_dir.exists():
        print(f"Rimuovo {local_dir.relative_to(BASE_DIR)} (refresh) ...")
        shutil.rmtree(local_dir)
    local_dir.mkdir(parents=True)
    print(f"Scarico {version} in {local_dir.relative_to(BASE_DIR)} ...")
    walk(version_root, local_dir, version_root)


def main():
    versions = sys.argv[1:] or DEFAULT_VERSIONS
    DEST_DIR.mkdir(exist_ok=True)
    for v in versions:
        fetch_version(v)
    print(f"\nFatto. Versioni scaricate: {', '.join(normalize_version(v) for v in versions)}")
    print(f"In: {DEST_DIR.resolve()}")


if __name__ == "__main__":
    main()