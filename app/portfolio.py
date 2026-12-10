"""Additive portfolio endpoints for the existing permission-aware RAG FastAPI app."""
import os
import time
from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field
from .db import connect, set_identity
from .security import current_user, require_admin

class Query(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    k: int = Field(default=5, ge=1, le=10)

# Avoid importing main.py at module import time; existing embedding function is passed in.
def register_portfolio(app, embed):
    @app.get('/api/portfolio/dashboard')
    def dashboard(user=Depends(current_user)):
        with connect() as conn:
            set_identity(conn, user['id'], user['role'])
            docs = conn.execute('SELECT count(*) FROM documents').fetchone()[0]
            chunks = conn.execute('SELECT count(*) FROM chunks').fetchone()[0]
            dimensions = conn.execute('SELECT vector_dims(embedding) FROM chunks LIMIT 1').fetchone()
            # DB size is an admin-only operational metric, not per-user storage.
            users = None
            db_bytes = None
            if user['role'] == 'admin':
                users = conn.execute('SELECT count(*) FROM users').fetchone()[0]
                db_bytes = conn.execute('SELECT pg_database_size(current_database())').fetchone()[0]
        return {'documents':docs,'chunks':chunks,'embeddings':chunks,
                'dimensions':dimensions[0] if dimensions else None,
                'users':users,'database_bytes':db_bytes,'role':user['role'],
                'note':'Original-PDF-Größen werden im aktuellen Schema nicht gespeichert.'}

    @app.get('/api/portfolio/documents/{document_id}/chunks')
    def document_chunks(document_id:int, user=Depends(current_user)):
        with connect() as conn:
            set_identity(conn,user['id'],user['role'])
            doc = conn.execute('SELECT id,filename FROM documents WHERE id=%s',(document_id,)).fetchone()
            if not doc:
                raise HTTPException(404,'Dokument nicht gefunden oder kein Zugriff')
            rows=conn.execute('SELECT id,chunk_index,content,metadata,vector_dims(embedding) FROM chunks WHERE document_id=%s ORDER BY chunk_index',(document_id,)).fetchall()
        return {'document_id':doc[0],'filename':doc[1], 'chunks':[
            {'id':r[0],'index':r[1],'text':r[2],'metadata':r[3],'dimensions':r[4]} for r in rows]}

    @app.get('/api/portfolio/documents/{document_id}/access')
    def access_list(document_id:int,admin=Depends(require_admin)):
        with connect() as conn:
            set_identity(conn,admin['id'],admin['role'])
            if not conn.execute('SELECT 1 FROM documents WHERE id=%s',(document_id,)).fetchone():
                raise HTTPException(404,'Dokument nicht gefunden')
            rows=conn.execute('''SELECT u.id,u.username FROM document_access a JOIN users u ON u.id=a.user_id
                                 WHERE a.document_id=%s ORDER BY u.username''',(document_id,)).fetchall()
        return {'users':[{'id':r[0],'username':r[1]} for r in rows]}

    @app.post('/api/portfolio/explore')
    def explore(query:Query,user=Depends(current_user)):
        start=time.perf_counter()
        vector=embed([query.question])[0]
        with connect() as conn:
            set_identity(conn,user['id'],user['role'])
            rows=conn.execute('''SELECT c.id,c.document_id,d.filename,c.chunk_index,c.content,c.metadata,
                                       c.embedding <=> %s AS distance,c.embedding::text
                                FROM chunks c JOIN documents d ON d.id=c.document_id
                                ORDER BY c.embedding <=> %s LIMIT %s''',(vector,vector,query.k)).fetchall()
        import numpy as np
        q=np.asarray(vector,dtype=float).tolist()
        results=[]
        for r in rows:
            # PostgreSQL's vector text representation is [a,b,c,...].
            dv=[float(x) for x in r[7].strip('[]').split(',')]
            results.append({'chunk_id':r[0],'document_id':r[1],'filename':r[2],
                            'index':r[3],'text':r[4],'metadata':r[5],
                            'distance':float(r[6]),'similarity':1-float(r[6]),'embedding':dv})
        return {'query':query.question,'query_embedding':q,'dimensions':len(q),
                'matches':results,'elapsed_ms':round((time.perf_counter()-start)*1000,1),
                'metric':'cosine distance; similarity = 1 - distance'}
