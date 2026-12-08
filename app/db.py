import os
from contextlib import contextmanager
import psycopg
from pgvector.psycopg import register_vector

@contextmanager
def connect():
    with psycopg.connect(os.environ['DATABASE_URL']) as conn:
        register_vector(conn)
        yield conn

def set_identity(conn, user_id: int, role: str):
    # Transaction-local settings, never sourced from arbitrary request headers.
    with conn.cursor() as cur:
        cur.execute("SELECT set_config('app.user_id', %s, true)", (str(user_id),))
        cur.execute("SELECT set_config('app.role', %s, true)", (role,))
