import sqlite3
import os
from cryptography.fernet import Fernet
from dotenv import load_dotenv

load_dotenv()
fernet = Fernet(os.getenv("ENCRYPTION_KEY"))



db = sqlite3.connect("tarklink.db")
db.execute("CREATE TABLE IF NOT EXISTS links (user_id INTEGER PRIMARY KEY, token TEXT)")

def saves(user_id, token):
    lockedFN = fernet.encrypt(token.encode()).decode()
    with db:
        db.execute("INSERT OR REPLACE INTO links VALUES (?, ?)", (user_id, lockedFN))

def get(user_id):
    row = db.execute("SELECT token FROM links WHERE user_id = ?", (user_id,)).fetchone()
    if row is None:
        return None
    return fernet.decrypt(row[0].encode()).decode()

def delete(user_id):
    with db:
        db.execute("DELETE FROM links WHERE user_id = ?", (user_id,))
