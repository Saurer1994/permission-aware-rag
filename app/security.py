import os
from datetime import datetime, timedelta, timezone
import jwt
from pwdlib import PasswordHash
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from .db import connect

password_hash = PasswordHash.recommended()
bearer = HTTPBearer()

def hash_password(value: str) -> str:
    return password_hash.hash(value)

def authenticate(username: str, password: str):
    with connect() as conn:
        row = conn.execute('SELECT id,username,password_hash,role FROM users WHERE username=%s',(username,)).fetchone()
    if not row or not password_hash.verify(password,row[2]):
        raise HTTPException(401,'Ungültige Zugangsdaten')
    return {'id':row[0], 'username':row[1], 'role':row[3]}

def token_for(user):
    payload={'sub':str(user['id']), 'exp':datetime.now(timezone.utc)+timedelta(hours=2)}
    return jwt.encode(payload,os.environ['JWT_SECRET'],algorithm='HS256')

def current_user(credentials: HTTPAuthorizationCredentials=Depends(bearer)):
    try:
        payload=jwt.decode(credentials.credentials,os.environ['JWT_SECRET'],algorithms=['HS256'])
        uid=int(payload['sub'])
    except (jwt.PyJWTError, ValueError, KeyError):
        raise HTTPException(401,'Ungültiger oder abgelaufener Token')
    with connect() as conn:
        row=conn.execute('SELECT id,username,role FROM users WHERE id=%s',(uid,)).fetchone()
    if not row:
        raise HTTPException(401,'Benutzer nicht gefunden')
    return {'id':row[0],'username':row[1],'role':row[2]}

def require_admin(user=Depends(current_user)):
    if user['role']!='admin':
        raise HTTPException(403,'Administratorrechte erforderlich')
    return user
