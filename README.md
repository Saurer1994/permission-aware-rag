# Permission-aware RAG Starter

Lernprojekt: Python + FastAPI + PostgreSQL/pgvector + PDF-Chunking + lokales Embedding-Modell + dokumentbezogene Leserechte (RLS) + optional Ollama.

**Status:** MVP für lokale Entwicklung, **nicht produktionsgehärtet**. Keine echten vertraulichen Unternehmensdokumente hochladen, bevor Authentifizierung, Betrieb, Auditierung und Sicherheitsprüfung abgeschlossen sind.

## Voraussetzungen (Windows)
- Python 3.12 (bereits installiert, wenn `python --version` funktioniert)
- Docker Desktop mit laufender Docker Engine
- Git und optional GitHub CLI (`gh`)
- Optional: Ollama mit lokal heruntergeladenem Sprachmodell

## Start in PowerShell

```powershell
Copy-Item .env.example .env
notepad .env
```

In `.env` **alle** `replace-with-...`-Werte durch eigene starke, unterschiedliche Geheimnisse ersetzen. In `ADMIN_DATABASE_URL` und `DATABASE_URL` die zugehörigen Passwörter identisch zu `POSTGRES_PASSWORD` bzw. `APP_DB_PASSWORD` eintragen. Bei Sonderzeichen in URLs: URL-encoding beachten.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
docker compose up -d
python init_db.py
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API-Dokumentation im Browser: http://127.0.0.1:8000/docs

**Hinweis:** Das erste Laden des Embedding-Modells benötigt Internet und lädt Modellgewichte. Danach ist das Modell lokal nutzbar. Die Modellgewichte dürfen nicht in Git eingecheckt werden.

## Erste Schritte in Swagger UI

1. `POST /auth/login` mit `ADMIN_USERNAME` und `ADMIN_PASSWORD` aus `.env` aufrufen.
2. `access_token` aus der Antwort kopieren. Oben **Authorize** anklicken und Token eingeben (gegebenenfalls `Bearer ` voranstellen, abhängig von der UI).
3. `POST /users` mit `{"username":"alice","password":"a-very-long-test-password","role":"reader"}` aufrufen.
4. `POST /documents` mit einer PDF-Datei ausführen. Antwort enthält `document_id`.
5. `POST /documents/{document_id}/access` mit `{"user_id":2}` aufrufen (tatsächliche ID zuvor mit `GET /users` prüfen).
6. Mit Alice neu anmelden, Token austauschen, `GET /documents` und `POST /search` testen.
7. Dokumentrechte widerrufen und erneut suchen: kein Zugriff mehr.

**Rollen:** `admin` darf Nutzer anlegen, PDFs importieren und Freigaben verwalten. `reader` darf ausschließlich ausdrücklich freigegebene Dokumente lesen und durchsuchen. Dokumentbesitzer dürfen ebenfalls lesen. Admin hat globalen Zugriff. Neue PDFs sind für Reader zunächst unsichtbar (Default Deny).

## Optional: echtes lokales LLM

1. Ollama separat installieren und starten.
2. In einer PowerShell `ollama pull llama3.2` ausführen.
3. In `.env` `OLLAMA_URL=http://localhost:11434/api/generate` setzen.
4. API neu starten und `POST /ask` verwenden.

Ohne Ollama gibt `/ask` einen **Prompt-Vorschau-Modus** zurück: Retrieval funktioniert, aber es wird keine generierte Antwort behauptet.

## Technischer Datenfluss

**Ingestion:** PDF-Upload → PyMuPDF → Text pro Seite → Zeichen-Chunks (1100 Zeichen, 150 Überlappung) → lokales 384-dimensionales Embedding → `chunks`-Tabelle in PostgreSQL.

**Retrieval:** Benutzer-JWT → Identität aus Datenbank → transaktionslokaler DB-Kontext → PostgreSQL RLS → pgvector Cosine Distance → erlaubte Chunks → Prompt → optional Ollama.

**Datenbank:** `users`, `documents`, `document_access`, `chunks`. Embeddings liegen als `VECTOR(384)`, Metadaten als `JSONB`, Text als `TEXT` in PostgreSQL. PDFs werden im MVP nicht dauerhaft als Originaldatei gespeichert. PostgreSQL-Daten liegen im Docker-Volume `postgres_data`, **nicht** in GitHub.

## Warum Row-Level Security?

Die Datenbank prüft bei SELECT auf `documents` und `chunks`, ob ein Benutzer Admin, Besitzer oder explizit freigegeben ist. Die Anwendung verwendet einen getrennten `ragapp`-DB-Login ohne Superuser-/BYPASSRLS-Rechte. Der Datenbankadministrator `ragowner` wird nur für die Initialisierung verwendet.

**Sicherheitsgrenze:** Die Anwendung setzt die Identität über `set_config` im Transaktionskontext. Diese Variablen sind kein eigenständiger Identitätsnachweis gegenüber einem kompromittierten SQL-Client. Deshalb DB-Zugangsdaten niemals an Endbenutzer verteilen und den DB-Port nur lokal freigeben. Für Produktion sind gehärtete DB-Funktionen, Identity-Provider/SSO und eine Bedrohungsanalyse erforderlich.

## GitHub-Veröffentlichung

Projekt als **privates Repository** veröffentlichen, damit keine unbeabsichtigte Freigabe entsteht. `.env`, Dokumente und lokale Daten werden durch `.gitignore` ausgeschlossen.

```powershell
git init
git add .
git commit -m "Initial permission-aware RAG MVP"
gh auth login
gh repo create permission-aware-rag --private --source=. --remote=origin --push
```

Falls `gh` fehlt: GitHub CLI installieren oder ein leeres privates Repository im Browser erstellen und `git remote add origin ...` sowie `git push -u origin main` verwenden.

## Grenzen / nächste Sicherheitsarbeiten

- Kein SSO/Entra ID; lokale Passwort-Authentifizierung nur für den Lernbetrieb.
- Keine Produktionsfreigabe: HTTPS, Rate Limits, Auditing, Secret-Management, Backups, Passwort-Rotation, DB-Migrationsmanagement und Tests fehlen.
- Noch keine OCR, Dateispeicherung, Mehrfach-Tenants, Gruppenrollen, Dokumentversionierung oder Hintergrundjobs.
- JWT ist signiert, nicht verschlüsselt. Tokens vertraulich behandeln.
- Retrieval-Filterung erfolgt in PostgreSQL vor LLM-Übergabe; LLM darf niemals selbst ACLs entscheiden.
- Prompt Injection in Dokumenten bleibt ein Risiko; Dokumentinhalt ist untrusted.
- Für große Datenbestände: HNSW/Hybrid Search/Reranking und Performance-Tests ergänzen.
- Für echten Unternehmenseinsatz: Freigabe der Datenverarbeitung und Lizenz-/Compliance-Prüfung.

## Lizenz / Quellen

Keine Lizenz festgelegt. Vor öffentlicher Veröffentlichung Lizenzentscheidung treffen.

- PostgreSQL RLS: https://www.postgresql.org/docs/current/ddl-rowsecurity.html
- pgvector: https://github.com/pgvector/pgvector
- FastAPI Security: https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/
- GitHub CLI: https://docs.github.com/en/repositories/creating-and-managing-repositories/quickstart-for-repositories
