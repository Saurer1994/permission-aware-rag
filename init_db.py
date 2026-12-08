"""One-time privileged bootstrap. Run only locally as the DB administrator."""
import os
from pathlib import Path
import psycopg
from psycopg import sql
from dotenv import load_dotenv
from app.security import hash_password

load_dotenv()
for key in ('ADMIN_DATABASE_URL','APP_DB_PASSWORD','ADMIN_PASSWORD','JWT_SECRET'):
    if not os.getenv(key) or os.environ[key].startswith('replace-'):
        raise SystemExit(f'Set a strong {key} in .env first')
with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
    with conn.cursor() as cur:
        cur.execute(Path('schema.sql').read_text(encoding='utf-8'))
        cur.execute("SELECT 1 FROM pg_roles WHERE rolname='ragapp'")
        if cur.fetchone():
            cur.execute(sql.SQL("ALTER ROLE ragapp WITH LOGIN PASSWORD {}").format(sql.Literal(os.environ['APP_DB_PASSWORD'])))
        else:
            cur.execute(sql.SQL("CREATE ROLE ragapp LOGIN PASSWORD {}").format(sql.Literal(os.environ['APP_DB_PASSWORD'])))
        cur.execute('GRANT CONNECT ON DATABASE ragdb TO ragapp')
        cur.execute('GRANT USAGE ON SCHEMA public TO ragapp')
        cur.execute('GRANT SELECT,INSERT,DELETE ON users,documents,document_access,chunks TO ragapp')
        cur.execute('GRANT USAGE,SELECT ON ALL SEQUENCES IN SCHEMA public TO ragapp')
        cur.execute('INSERT INTO users(username,password_hash,role) VALUES (%s,%s,%s) ON CONFLICT(username) DO NOTHING',
                    (os.getenv('ADMIN_USERNAME','admin'),hash_password(os.environ['ADMIN_PASSWORD']),'admin'))
print('Database initialized. Admin user created if absent.')
