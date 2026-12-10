# Semantic Intelligence Studio

**An explainable, permission-aware semantic document search application.**

A local-first AI engineering portfolio project that turns PDFs into searchable text chunks and 384-dimensional embeddings. It combines a Python/FastAPI backend, PostgreSQL with pgvector, and a responsive HTML/CSS/JavaScript interface. Users can inspect retrieval results, compare query and document embeddings, and explore how document-level access controls affect search results.

> **Scope:** This release provides semantic retrieval, **not LLM-generated answers**. No Claude or Ollama service is required. The architecture can be extended with a generative model later.

## Features and screenshots

> **Screenshot status:** The image links below are ready for real screenshots of the running application. The images are **not yet included** in this repository. Capture them locally using synthetic/demo data, save them to `docs/screenshots/` with the filenames below, then commit and push. Do not upload screenshots showing passwords, tokens, private documents, or personal information.

### 1. Dashboard and system metrics

A role-aware dashboard summarizes the searchable dataset:

- Accessible documents, chunks and embeddings
- Embedding dimensions (384 for the configured multilingual model)
- Administrator-only user count and PostgreSQL database size
- A concise explanation of the ingestion-to-retrieval pipeline

![Dashboard showing document, chunk, embedding, and database metrics](docs/screenshots/01-dashboard.png)

### 2. Document management and chunk explorer

Administrators can upload and delete PDF documents. Users can inspect the chunks of documents they are permitted to read, including text, sequence, and metadata.

- PDF text extraction with PyMuPDF
- Page-aware text chunks with overlap
- Embeddings stored alongside text and JSONB metadata
- Document listing filtered by database permissions

![Document list, PDF upload and chunk explorer](docs/screenshots/02-documents-chunks.png)

### 3. Document permissions

An administrator can grant or revoke access to a document for individual users and inspect explicit grants. The UI is not the security boundary: FastAPI authorization and PostgreSQL Row-Level Security protect the underlying data.

- Administrator and reader roles
- Explicit document-to-user grants
- Default-deny access for readers without a grant
- Permission changes without recalculating embeddings

![Document permission management for test users](docs/screenshots/03-permissions.png)

### 4. Semantic search and embedding explorer

Enter a question to generate a query embedding and retrieve the most similar **authorized** document chunks from PostgreSQL/pgvector.

The explorer displays:

- Query embedding and matched document embeddings
- The first 24 vector dimensions as a bar visualization
- Full numerical vectors in expandable sections
- Cosine distance and similarity (`similarity = 1 - cosine_distance`)
- Matched source document, chunk text, and retrieval duration

**Interpretation note:** Vector dimensions are learned numerical features, not independently labeled concepts. Cosine similarity is not a calibrated probability of correctness.

![Semantic search results with similarity scores and source chunks](docs/screenshots/04-semantic-search.png)

![Query and document embedding comparison](docs/screenshots/05-embedding-explorer.png)

### 5. Authentication and user-specific views

Users sign in with a username and password. The backend returns a signed, time-limited JWT; subsequent requests use the token for authentication. Reader-facing navigation excludes administrative functions, while backend and database checks enforce authorization.

![Application login screen](docs/screenshots/06-login.png)

---

## Technology stack

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | HTML, CSS, vanilla JavaScript | Dashboard, permissions, document and vector explorer |
| API | Python, FastAPI, Uvicorn | REST endpoints, validation and orchestration |
| Database | PostgreSQL 17 | Users, documents, grants, chunks and metadata |
| Vector retrieval | pgvector | `VECTOR(384)` and cosine-distance queries |
| Database driver | psycopg + Python pgvector | SQL access and vector type adaptation |
| Document loader | PyMuPDF | Extract text from PDFs |
| Embeddings | Sentence Transformers | Multilingual text vectorization |
| Security | JWT, Argon2, PostgreSQL RLS | Authentication, password hashing and document access |
| Infrastructure | Docker Compose | Local PostgreSQL service and persistent volume |
| Version control | Git and GitHub | Source history and portfolio presentation |

## Architecture and data flow

### Ingestion

1. An authenticated administrator uploads a PDF through the UI.
2. FastAPI validates the upload and PyMuPDF extracts text by page.
3. Python divides text into overlapping chunks.
4. Sentence Transformers generates one embedding per chunk.
5. psycopg stores chunk text, metadata and embeddings in PostgreSQL.
6. Document access is initially restricted to administrators and the document owner until additional grants are created.

### Search

1. A user signs in and receives a short-lived JWT.
2. FastAPI validates the token and resolves the user's current role from PostgreSQL.
3. The same embedding model transforms the question into a query vector.
4. PostgreSQL/pgvector orders permitted chunks by cosine distance.
5. The API returns only accessible chunks and their embeddings.
6. The UI presents source text, similarity metrics and vector comparisons.

**Security principle:** Authorization must happen before any retrieved text or vector is returned to the browser or passed to a future LLM.

## Database model

| Table | Purpose |
|---|---|
| `users` | Usernames, password hashes and roles |
| `documents` | Document metadata and owner |
| `document_access` | Explicit document-to-user read grants |
| `chunks` | Chunk text, page metadata and `VECTOR(384)` embedding |

PostgreSQL Row-Level Security restricts document and chunk visibility. A dedicated application database role is used instead of the privileged bootstrap role.

**Storage caveat:** The current version does not persist the original PDF binary or its original byte size. The dashboard's database-size metric reports the size of the **whole PostgreSQL database**, not uploaded PDF sizes.

## Getting started (Windows)

### Requirements

- Python with compatible installed dependencies (the original project was prepared around Python 3.12; test other versions)
- Git
- Docker Desktop
- A local browser

### 1. Clone the repository

```powershell
git clone https://github.com/Saurer1994/permission-aware-rag.git
cd permission-aware-rag
```

For a private repository, authenticate to GitHub when prompted.

### 2. Configure secrets

```powershell
Copy-Item .env.example .env
notepad .env
```

Set distinct strong values for `POSTGRES_PASSWORD`, `APP_DB_PASSWORD`, `ADMIN_PASSWORD`, and `JWT_SECRET`. Ensure passwords embedded in `ADMIN_DATABASE_URL` and `DATABASE_URL` match their corresponding settings. URL-encode special characters in connection strings.

**Never commit `.env` or paste secrets into issues, screenshots, or the README.**

### 3. Set up Python

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
```

### 4. Start and initialize PostgreSQL

```powershell
docker compose up -d
docker compose ps
python init_db.py
```

On first initialization, the script creates tables, configures the application database role, enables pgvector and creates the administrator. **Do not delete the Docker volume when restarting the application.**

### 5. Start the web application

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- **Portfolio UI:** [http://127.0.0.1:8000/studio](http://127.0.0.1:8000/studio)
- **API documentation:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

If port 8000 is already occupied, use `--port 8001` and open the corresponding URLs. The `/studio` route requires the portfolio extension files and route registration from the project integration instructions.

### 6. Try the demo workflow

1. Sign in as the administrator configured in `.env`.
2. Create two readers, `alice` and `bob`, via the existing API.
3. Upload a synthetic PDF with distinctive test content.
4. Grant Alice access to the document in the **Berechtigungen** screen.
5. Sign in as Alice and search for information in the document.
6. Sign in as Bob and verify that the document is absent from both the document list and search results.
7. Revoke Alice's grant and verify that access is removed on subsequent requests.

## API overview

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/auth/login` | Authenticate and receive JWT |
| `GET`, `POST` | `/users` | List or create users (admin) |
| `GET`, `POST` | `/documents` | List accessible documents / upload (admin) |
| `DELETE` | `/documents/{id}` | Delete a document (admin) |
| `POST` | `/documents/{id}/access` | Grant document access (admin) |
| `DELETE` | `/documents/{id}/access/{user_id}` | Revoke access (admin) |
| `GET` | `/api/portfolio/documents/{id}/access` | Inspect explicit grants (admin) |
| `GET` | `/api/portfolio/documents/{id}/chunks` | Inspect authorized chunks |
| `GET` | `/api/portfolio/dashboard` | Role-aware metrics |
| `POST` | `/api/portfolio/explore` | Semantic search and vector comparison |
| `POST` | `/search` | Basic semantic search |

## Design and security decisions

- **No external LLM dependency:** Search works without Claude or Ollama.
- **Document-level permissions:** Access grants are stored independently of embeddings.
- **Server-side authorization:** Hidden UI controls do not replace API permission checks.
- **Database enforcement:** RLS restricts accessible rows before retrieval results leave PostgreSQL.
- **No secrets in Git:** Local `.env`, tokens, PDFs and database volumes are excluded from version control.
- **Token lifecycle:** JWTs expire; browser logout clears local state but does **not** revoke an issued JWT on the server.
- **Local development only:** This project is not production-hardened. Public deployment requires HTTPS, robust identity management, audit logs, rate limits, secret management, security tests and careful isolation of data.

## Validation and limitations

The local demo has been exercised manually for login, dashboard metrics, document upload, vector dimensions, document grants and unauthorized search returning zero matches. These observations do **not** replace automated security or integration tests.

Known limitations:

- No generative answer synthesis, citations generated by an LLM, or full RAG chat.
- No OCR for scanned PDFs.
- No original-PDF storage or accurate uploaded-file-size analytics.
- No group permissions, comprehensive audit trail or token revocation.
- No calibrated relevance probabilities; vector similarity measures only embedding proximity.
- Limited automated coverage; race conditions and concurrent session transitions need further testing.
- Current ingestion is synchronous and can take time for larger documents.

## Roadmap

1. Automated authentication, RLS and retrieval integration tests
2. Hybrid keyword + vector search, reranking and retrieval evaluation
3. Document versioning, OCR and asynchronous ingestion
4. Search latency/quality monitoring and audit events
5. Optional local LLM adapter for retrieval-augmented generation
6. Hardened deployment and public demo environment

## Portfolio highlights

This project demonstrates **end-to-end AI application engineering**: Python API design, PostgreSQL data modeling, embedding-based information retrieval, document-level authorization, interactive technical visualization, and local Docker deployment. The embedding explorer makes retrieval mechanics visible rather than treating AI search as a black box.

## References

- [FastAPI](https://fastapi.tiangolo.com/)
- [PostgreSQL Row Security Policies](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)
- [pgvector](https://github.com/pgvector/pgvector)
- [Sentence Transformers](https://www.sbert.net/)
- [PyMuPDF](https://pymupdf.readthedocs.io/)

---

**Author:** Markus Saurer · Portfolio / learning project
