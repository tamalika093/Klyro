import base64, hashlib, hmac, json, secrets, sqlite3, time
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4
from fastapi import HTTPException, status

class AuthService:
    def __init__(self, database_path: str, secret: str):
        self.path = database_path
        self.secret = secret.encode()
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
              id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL,
              name TEXT NOT NULL, password_hash TEXT NOT NULL,
              created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS projects (
              id TEXT PRIMARY KEY, name TEXT NOT NULL, slug TEXT UNIQUE NOT NULL,
              invite_code TEXT UNIQUE NOT NULL, owner_id TEXT NOT NULL REFERENCES users(id),
              created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS memberships (
              user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
              project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
              role TEXT NOT NULL DEFAULT 'member',
              created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
              PRIMARY KEY(user_id, project_id)
            );
            """)
    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
    @staticmethod
    def _hash(password, salt=None):
        salt=salt or secrets.token_bytes(16)
        digest=hashlib.pbkdf2_hmac("sha256",password.encode(),salt,310000)
        return base64.urlsafe_b64encode(salt).decode()+"$"+base64.urlsafe_b64encode(digest).decode()
    @classmethod
    def _verify(cls,password,stored):
        try:
            salt_s,digest_s=stored.split("$",1)
            salt=base64.urlsafe_b64decode(salt_s); expected=base64.urlsafe_b64decode(digest_s)
            actual=hashlib.pbkdf2_hmac("sha256",password.encode(),salt,310000)
            return hmac.compare_digest(actual,expected)
        except Exception: return False
    def _token(self,user):
        header={"alg":"HS256","typ":"JWT"}
        payload={"sub":user["id"],"email":user["email"],"exp":int(time.time())+86400*7}
        enc=lambda obj:base64.urlsafe_b64encode(json.dumps(obj,separators=(",",":")).encode()).rstrip(b"=").decode()
        body=enc(header)+"."+enc(payload)
        sig=base64.urlsafe_b64encode(hmac.new(self.secret,body.encode(),hashlib.sha256).digest()).rstrip(b"=").decode()
        return body+"."+sig
    def decode(self,token):
        try:
            body,sig=token.rsplit(".",1)
            expected=base64.urlsafe_b64encode(hmac.new(self.secret,body.encode(),hashlib.sha256).digest()).rstrip(b"=").decode()
            if not hmac.compare_digest(sig,expected): raise ValueError()
            payload=json.loads(base64.urlsafe_b64decode(body.split(".")[1]+"==="))
            if payload["exp"] < time.time(): raise ValueError()
            with self.connect() as db: user=db.execute("SELECT id,email,name FROM users WHERE id=?",(payload["sub"],)).fetchone()
            if not user: raise ValueError()
            return dict(user)
        except Exception:
            raise HTTPException(status_code=401,detail="Invalid or expired access token.")
    def register(self,name,email,password):
        email=email.strip().lower()
        if len(password)<10: raise HTTPException(422,"Password must contain at least 10 characters.")
        uid=str(uuid4())
        try:
            with self.connect() as db:
                db.execute("INSERT INTO users(id,email,name,password_hash) VALUES(?,?,?,?)",(uid,email,name.strip(),self._hash(password)))
                row=db.execute("SELECT id,email,name FROM users WHERE id=?",(uid,)).fetchone()
        except sqlite3.IntegrityError: raise HTTPException(409,"An account with this email already exists.")
        user=dict(row)
        return {"access_token":self._token(user),"token_type":"bearer","user":user}
    def login(self,email,password):
        with self.connect() as db: row=db.execute("SELECT * FROM users WHERE email=?",(email.strip().lower(),)).fetchone()
        if not row or not self._verify(password,row["password_hash"]):
            raise HTTPException(401,"Email or password is incorrect.")
        user={"id":row["id"],"email":row["email"],"name":row["name"]}
        return {"access_token":self._token(user),"token_type":"bearer","user":user}
    def create_project(self,user,name):
        slug=re_slug(name); pid=str(uuid4()); invite=secrets.token_urlsafe(9)
        with self.connect() as db:
            try:
                db.execute("INSERT INTO projects(id,name,slug,invite_code,owner_id) VALUES(?,?,?,?,?)",(pid,name.strip(),slug+"-"+pid[:8],invite,user["id"]))
                db.execute("INSERT INTO memberships(user_id,project_id,role) VALUES(?,?,?)",(user["id"],pid,"owner"))
            except sqlite3.IntegrityError: raise HTTPException(409,"Could not create project.")
            return self._project(db,pid,user["id"])
    def join_project(self,user,invite):
        with self.connect() as db:
            row=db.execute("SELECT id FROM projects WHERE invite_code=?",(invite.strip(),)).fetchone()
            if not row: raise HTTPException(404,"Invitation code not found.")
            db.execute("INSERT OR IGNORE INTO memberships(user_id,project_id,role) VALUES(?,?,?)",(user["id"],row["id"],"member"))
            return self._project(db,row["id"],user["id"])
    def _project(self,db,pid,uid):
        row=db.execute("""SELECT p.id,p.name,p.slug,p.invite_code,m.role FROM projects p JOIN memberships m ON m.project_id=p.id WHERE p.id=? AND m.user_id=?""",(pid,uid)).fetchone()
        if not row:
            return None
        result = dict(row)
        if result["role"] != "owner":
            result["invite_code"] = None
        return result
    def projects(self,user):
        with self.connect() as db:
            rows=db.execute("""SELECT p.id,p.name,p.slug,p.invite_code,m.role FROM projects p JOIN memberships m ON m.project_id=p.id WHERE m.user_id=? ORDER BY p.created_at""",(user["id"],)).fetchall()
            result = [dict(r) for r in rows]
            for item in result:
                if item["role"] != "owner":
                    item["invite_code"] = None
            return result
    def require_project(self,user,project):
        with self.connect() as db:
            row=db.execute("""SELECT p.id,p.name,p.slug,p.invite_code,m.role FROM projects p JOIN memberships m ON m.project_id=p.id WHERE m.user_id=? AND (p.id=? OR p.slug=?)""",(user["id"],project,project)).fetchone()
        if not row: raise HTTPException(404,"Project not found or you are not a member.")
        return dict(row)

def re_slug(value):
    import re
    return re.sub(r"[^a-z0-9]+","-",value.lower()).strip("-")[:45] or "project"
