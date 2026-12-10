# Semantic Intelligence Studio

**Eine erklärbare, berechtigungsbasierte Plattform für die semantische Suche in PDF-Dokumenten.**

Dieses lokale Portfolio-Projekt zeigt, wie aus PDF-Dokumenten durch Textextraktion, Chunking und Embeddings eine durchsuchbare Wissensbasis entsteht. Eine Weboberfläche mit HTML, CSS und JavaScript ermöglicht die Verwaltung von Dokumenten und Zugriffsrechten sowie die Untersuchung von Suchtreffern und ihren numerischen Vektoren. Das Backend verwendet Python/FastAPI und PostgreSQL mit pgvector.

> **Projektstatus:** Die Anwendung bietet semantische Suche und Embedding-Analyse, aber **keine generierten LLM-Antworten**. Claude und Ollama sind für den aktuellen Funktionsumfang nicht erforderlich. Eine spätere RAG-Erweiterung ist möglich.

## Funktionen und Screenshots

**Hinweis zu den Bildern:** Die folgenden Bildverknüpfungen sind vorbereitet. Die tatsächlichen Screenshots deiner lokal laufenden Anwendung sind noch nicht Bestandteil dieser README-Datei. Erstelle sie mit synthetischen Testdaten und speichere sie unter `docs/screenshots/` mit den angegebenen Namen. Erst danach werden sie auf GitHub angezeigt. Keine Passwörter, Tokens oder vertraulichen Dokumente abbilden.

### 1. Dashboard und Systemkennzahlen

Das rollenabhängige Dashboard bietet einen Überblick über:

- Anzahl der zugänglichen Dokumente
- Anzahl der Chunks und Embeddings
- Dimensionen des verwendeten Embedding-Modells (aktuell 384)
- Benutzeranzahl und PostgreSQL-Datenbankgröße für Administratoren
- Grundlegenden Ablauf von Dokumentverarbeitung und Suche

![Dashboard mit Dokumenten, Chunks, Embeddings und Datenbankkennzahlen](docs/screenshots/01-dashboard.png)

### 2. Dokumentenverwaltung und Chunk Explorer

Administratoren können PDFs hochladen und löschen. Berechtigte Benutzer können die Textabschnitte ihrer Dokumente untersuchen.

- Textextraktion aus PDFs mit PyMuPDF
- Seitenbezogenes Chunking mit Überlappung
- Speicherung von Text, Embeddings und JSONB-Metadaten
- Dokumentenliste unter Berücksichtigung der Leseberechtigungen

![Dokumentenliste, PDF-Upload und Chunk Explorer](docs/screenshots/02-documents-chunks.png)

### 3. Berechtigungsverwaltung

Administratoren können Dokumente für einzelne Benutzer freigeben, Freigaben anzeigen und wieder entziehen. Die Berechtigungen werden unabhängig von den Embeddings gespeichert. Eine Rechteänderung erfordert daher keine neue Vektorberechnung.

- Rollen `admin` und `reader`
- Explizite Lesefreigaben pro Dokument
- Keine Freigabe bedeutet standardmäßig keinen Lesezugriff für Reader
- Prüfung im Backend und durch PostgreSQL Row-Level Security (RLS)

![Berechtigungsverwaltung mit Testbenutzern](docs/screenshots/03-permissions.png)

### 4. Semantische Suche

Eine Benutzerfrage wird in einen Query-Vektor umgewandelt. PostgreSQL/pgvector sucht nach ähnlichen Embeddings in den Dokumenten, auf die der angemeldete Benutzer zugreifen darf.

Die Oberfläche zeigt:

- Gefundene Dokumente und Chunk-Texte
- Cosine Distance und Cosine Similarity
- Suchdauer
- Zuordnung der Treffer zu Dokumenten und Chunks

![Semantische Suche mit Trefferliste und Ähnlichkeitswerten](docs/screenshots/04-semantic-search.png)

### 5. Embedding Explorer

Der Embedding Explorer macht die numerische Funktionsweise der semantischen Suche sichtbar:

- Query-Embedding der Suchanfrage
- Embeddings der gefundenen Dokument-Chunks
- Grafischer Vergleich der ersten 24 Dimensionen
- Vollständige numerische Vektoren in aufklappbaren Bereichen
- Ähnlichkeitsberechnung über `Similarity = 1 - Cosine Distance`

**Wichtig:** Einzelne Embedding-Dimensionen sind keine direkt benannten Themen oder Eigenschaften. Cosine Similarity ist außerdem keine kalibrierte Wahrscheinlichkeit für eine korrekte Antwort.

![Embedding Explorer mit Query-Vektor und Dokument-Vektoren](docs/screenshots/05-embedding-explorer.png)

### 6. Login und benutzerspezifische Ansichten

Die Anmeldung erfolgt mit Benutzername und Passwort. Nach erfolgreicher Authentifizierung stellt das Backend einen signierten, zeitlich begrenzten JWT aus. Die Oberfläche blendet administrative Funktionen für Reader aus. Entscheidend für die Sicherheit sind jedoch die Prüfungen in FastAPI und PostgreSQL.

![Login-Oberfläche des Semantic Intelligence Studio](docs/screenshots/06-login.png)

---

## Technologie-Stack

| Bereich | Technologie | Aufgabe |
|---|---|---|
| Frontend | HTML, CSS, JavaScript | Dashboard, Dokumente, Berechtigungen und Vektorvisualisierung |
| Backend | Python, FastAPI, Uvicorn | REST-API, Validierung und Anwendungslogik |
| Datenbank | PostgreSQL 17 | Benutzer, Dokumente, Freigaben, Chunks und Metadaten |
| Vektorsuche | pgvector | Speicherung und Vergleich von `VECTOR(384)`-Embeddings |
| Datenbankanbindung | psycopg, pgvector für Python | SQL-Zugriff und Vektordatentypen |
| PDF-Verarbeitung | PyMuPDF | Textextraktion aus PDF-Dateien |
| Embeddings | Sentence Transformers | Mehrsprachige Textvektoren |
| Sicherheit | JWT, Argon2, PostgreSQL RLS | Anmeldung, Passwort-Hashing und Zugriffssteuerung |
| Infrastruktur | Docker Compose | Lokaler PostgreSQL-Container mit persistentem Volume |
| Versionsverwaltung | Git, GitHub | Nachvollziehbare Entwicklung |

## Architektur und Datenfluss

### Dokumentverarbeitung (Ingestion)

1. Ein Administrator lädt eine PDF-Datei über die Oberfläche hoch.
2. FastAPI prüft den Upload und PyMuPDF extrahiert den Text seitenweise.
3. Python zerlegt den Text in überlappende Chunks.
4. Sentence Transformers erzeugt pro Chunk einen Embedding-Vektor.
5. psycopg speichert Chunk-Text, Metadaten und Embedding in PostgreSQL.
6. Leseberechtigungen werden separat verwaltet. Ohne zusätzliche Freigabe sind Dokumente für Reader nicht sichtbar.

### Semantische Suche (Retrieval)

1. Der Benutzer meldet sich an und erhält einen JWT.
2. FastAPI prüft den Token und liest die aktuelle Benutzerrolle aus PostgreSQL.
3. Das Embedding-Modell wandelt die Suchfrage in einen Vektor um.
4. PostgreSQL sucht über pgvector nach ähnlichen, **zugänglichen** Chunks.
5. Die API liefert Treffer, Texte, Embeddings und Distanzen zurück.
6. Die Oberfläche stellt Treffer und Vektoren nachvollziehbar dar.

**Sicherheitsprinzip:** Geschützte Dokumentinhalte dürfen weder an den Browser noch an ein später integriertes LLM übergeben werden, wenn der Benutzer keine Leseberechtigung besitzt.

## Datenbankmodell

| Tabelle | Inhalt |
|---|---|
| `users` | Benutzername, Passwort-Hash, Rolle |
| `documents` | Dokumentmetadaten und Besitzer |
| `document_access` | Explizite Lesefreigaben pro Benutzer und Dokument |
| `chunks` | Textabschnitte, Seitenmetadaten und `VECTOR(384)` |

PostgreSQL Row-Level Security schützt die Sichtbarkeit von Dokumenten und Chunks. Die Anwendung nutzt einen eigenen Datenbankbenutzer mit eingeschränkten Rechten statt des administrativen Initialisierungsbenutzers.

**Einschränkung:** Die Original-PDF-Dateien und ihre ursprüngliche Dateigröße werden in der aktuellen Version nicht dauerhaft gespeichert. Die Dashboard-Kennzahl zur Datenbankgröße bezeichnet die **gesamte PostgreSQL-Datenbank**, nicht die Summe der hochgeladenen PDF-Dateigrößen.

## Installation unter Windows

### Voraussetzungen

- Python mit kompatiblen Bibliotheksversionen (ursprünglich für Python 3.12 vorbereitet; andere Versionen testen)
- Git
- Docker Desktop
- Webbrowser

### 1. Repository klonen

```powershell
git clone https://github.com/Saurer1994/permission-aware-rag.git
cd permission-aware-rag
```

Bei einem privaten Repository ist eine GitHub-Anmeldung erforderlich.

### 2. Konfiguration erstellen

```powershell
Copy-Item .env.example .env
notepad .env
```

Sichere, unterschiedliche Werte für `POSTGRES_PASSWORD`, `APP_DB_PASSWORD`, `ADMIN_PASSWORD` und `JWT_SECRET` vergeben. Die Passwörter in `ADMIN_DATABASE_URL` und `DATABASE_URL` müssen mit den jeweiligen Einstellungen übereinstimmen. Sonderzeichen in Verbindungs-URLs müssen korrekt URL-kodiert sein.

**Niemals `.env`, Zugangstokens oder echte Passwörter in Git einchecken.**

### 3. Virtuelle Python-Umgebung einrichten

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
```

### 4. PostgreSQL starten und initialisieren

```powershell
docker compose up -d
docker compose ps
python init_db.py
```

Das Initialisierungsskript richtet beim ersten Start Tabellen, pgvector, den Anwendungs-Datenbankbenutzer und den Administrator ein. **Das Docker-Volume beim Neustart nicht löschen.**

### 5. Anwendung starten

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- **Portfolio-Oberfläche:** [http://127.0.0.1:8000/studio](http://127.0.0.1:8000/studio)
- **API-Dokumentation:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

Ist Port 8000 belegt, kann stattdessen `--port 8001` verwendet werden. Die `/studio`-Route setzt voraus, dass die Portfolio-Erweiterung und ihre Registrierung in `app/main.py` vorhanden sind.

## Demo: Benutzerberechtigungen testen

1. Als Administrator anmelden.
2. Zwei Testbenutzer `alice` und `bob` über die vorhandene API anlegen.
3. Ein PDF mit frei erfundenen Testinformationen hochladen.
4. Alice über **Berechtigungen** den Lesezugriff erteilen.
5. Als Alice anmelden und die Suche testen.
6. Als Bob anmelden und prüfen, dass das Dokument weder in der Dokumentenliste noch in der Suche erscheint.
7. Die Freigabe für Alice entziehen und den Zugriff erneut testen.

## Wichtige API-Endpunkte

| Methode | Endpunkt | Funktion |
|---|---|---|
| `POST` | `/auth/login` | Anmeldung und JWT-Ausgabe |
| `GET`, `POST` | `/users` | Benutzer anzeigen und anlegen (Admin) |
| `GET`, `POST` | `/documents` | Dokumente anzeigen bzw. hochladen (Admin) |
| `DELETE` | `/documents/{id}` | Dokument löschen (Admin) |
| `POST` | `/documents/{id}/access` | Leseberechtigung erteilen (Admin) |
| `DELETE` | `/documents/{id}/access/{user_id}` | Leseberechtigung entziehen (Admin) |
| `GET` | `/api/portfolio/documents/{id}/access` | Explizite Freigaben anzeigen (Admin) |
| `GET` | `/api/portfolio/documents/{id}/chunks` | Zugängliche Chunks anzeigen |
| `GET` | `/api/portfolio/dashboard` | Rollenabhängige Kennzahlen |
| `POST` | `/api/portfolio/explore` | Semantische Suche und Vektorvergleich |
| `POST` | `/search` | Einfache semantische Suche |

## Sicherheit und Architekturentscheidungen

- **Keine externe LLM-Abhängigkeit:** Die semantische Suche funktioniert ohne Claude oder Ollama.
- **Dokumentbezogene Freigaben:** Berechtigungen sind von Embeddings getrennt.
- **Backend-Autorisierung:** Ausgeblendete UI-Elemente ersetzen keine serverseitige Berechtigungsprüfung.
- **Datenbankseitige Zugriffskontrolle:** RLS begrenzt die zurückgegebenen Datensätze.
- **Geheimnisse bleiben lokal:** `.env`, Tokens, private PDFs und Datenbank-Volumes gehören nicht ins Repository.
- **JWT-Lebenszyklus:** Tokens laufen ab; ein Logout entfernt den Token aus der Oberfläche, widerruft einen ausgestellten JWT aber nicht serverseitig.
- **Nur lokale Entwicklung:** Vor einer öffentlichen Bereitstellung wären unter anderem HTTPS, Audit-Logging, Rate Limits, sichere Sessionverwaltung und zusätzliche Sicherheitstests notwendig.

## Teststand und bekannte Einschränkungen

Im lokalen Projekt wurden Anmeldung, Dashboard-Kennzahlen, PDF-Upload, Embedding-Dimensionen, Dokumentfreigaben und eine unberechtigte Suche ohne Treffer manuell überprüft. Diese Tests ersetzen **keine vollständigen automatisierten Integrations- und Sicherheitstests**.

Aktuelle Grenzen:

- Keine Antwortgenerierung durch ein LLM und damit noch kein vollständiger generativer RAG-Chat
- Keine OCR-Verarbeitung für gescannte PDFs
- Keine dauerhafte Original-PDF-Speicherung oder exakte PDF-Größenstatistik
- Keine Gruppenrechte, vollständige Audit-Historie oder serverseitige Token-Sperrliste
- Keine kalibrierten Relevanzwahrscheinlichkeiten
- Noch begrenzte automatisierte Testabdeckung, insbesondere bei parallelen Anfragen und Benutzerwechseln
- Synchrone Dokumentverarbeitung kann bei großen PDFs länger dauern

## Geplante Weiterentwicklung

1. Automatisierte Tests für Authentifizierung, RLS und Retrieval
2. Hybride Suche aus Keywords und Embeddings, Reranking und Retrieval-Evaluation
3. Dokumentversionierung, OCR und asynchrone Ingestion
4. Suchqualitätsmessung, Monitoring und Audit-Protokollierung
5. Optionale lokale LLM-Anbindung für vollständiges RAG
6. Gehärtetes Deployment mit öffentlicher Demo-Umgebung

## Portfolio-Schwerpunkte

Das Projekt demonstriert **End-to-End-Entwicklung einer KI-gestützten Anwendung**: Python-API-Design, PostgreSQL-Datenmodellierung, semantisches Retrieval, dokumentbezogene Autorisierung, interaktive Visualisierung numerischer Embeddings und lokale Docker-Infrastruktur. Der Embedding Explorer macht den Suchprozess technisch nachvollziehbar, statt ihn als Blackbox darzustellen.

## Weiterführende Dokumentation

- [FastAPI](https://fastapi.tiangolo.com/)
- [PostgreSQL Row-Level Security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)
- [pgvector](https://github.com/pgvector/pgvector)
- [Sentence Transformers](https://www.sbert.net/)
- [PyMuPDF](https://pymupdf.readthedocs.io/)

---

**Autor:** Markus Saurer · Portfolio- und Lernprojekt
