CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS users (
 id BIGSERIAL PRIMARY KEY, username TEXT UNIQUE NOT NULL,
 password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK (role IN ('admin','reader'))
);
CREATE TABLE IF NOT EXISTS documents (
 id BIGSERIAL PRIMARY KEY, filename TEXT NOT NULL, owner_id BIGINT NOT NULL REFERENCES users(id),
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS document_access (
 document_id BIGINT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
 user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 PRIMARY KEY (document_id,user_id)
);
CREATE TABLE IF NOT EXISTS chunks (
 id BIGSERIAL PRIMARY KEY, document_id BIGINT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
 chunk_index INT NOT NULL, content TEXT NOT NULL, embedding VECTOR(384) NOT NULL,
 metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
 UNIQUE(document_id,chunk_index)
);
CREATE INDEX IF NOT EXISTS chunks_document_idx ON chunks(document_id);
-- RLS is enabled on content tables; owners are also subject to policies.
ALTER TABLE documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE documents FORCE ROW LEVEL SECURITY;
ALTER TABLE chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE chunks FORCE ROW LEVEL SECURITY;
ALTER TABLE document_access ENABLE ROW LEVEL SECURITY;
ALTER TABLE document_access FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS documents_read ON documents;
CREATE POLICY documents_read ON documents FOR SELECT USING (
 current_setting('app.role', true) = 'admin'
 OR owner_id = NULLIF(current_setting('app.user_id', true),'')::BIGINT
 OR EXISTS (SELECT 1 FROM document_access a WHERE a.document_id=id AND a.user_id=NULLIF(current_setting('app.user_id',true),'')::BIGINT)
);
DROP POLICY IF EXISTS documents_admin_insert ON documents;
CREATE POLICY documents_admin_insert ON documents FOR INSERT WITH CHECK (current_setting('app.role',true)='admin');
DROP POLICY IF EXISTS documents_admin_delete ON documents;
CREATE POLICY documents_admin_delete ON documents FOR DELETE USING (current_setting('app.role',true)='admin');
DROP POLICY IF EXISTS access_read ON document_access;
CREATE POLICY access_read ON document_access FOR SELECT USING (
 current_setting('app.role',true)='admin' OR user_id=NULLIF(current_setting('app.user_id',true),'')::BIGINT
);
DROP POLICY IF EXISTS access_admin_insert ON document_access;
CREATE POLICY access_admin_insert ON document_access FOR INSERT WITH CHECK (current_setting('app.role',true)='admin');
DROP POLICY IF EXISTS access_admin_delete ON document_access;
CREATE POLICY access_admin_delete ON document_access FOR DELETE USING (current_setting('app.role',true)='admin');
DROP POLICY IF EXISTS chunks_read ON chunks;
CREATE POLICY chunks_read ON chunks FOR SELECT USING (
 EXISTS (SELECT 1 FROM documents d WHERE d.id=document_id)
);
DROP POLICY IF EXISTS chunks_admin_insert ON chunks;
CREATE POLICY chunks_admin_insert ON chunks FOR INSERT WITH CHECK (current_setting('app.role',true)='admin');
DROP POLICY IF EXISTS chunks_admin_delete ON chunks;
CREATE POLICY chunks_admin_delete ON chunks FOR DELETE USING (current_setting('app.role',true)='admin');
-- For production use a distinct, non-owner, non-BYPASSRLS application DB role.
