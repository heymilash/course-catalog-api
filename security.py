"""Passwords and tokens without HTTP. Demo credentials live only in seed_users.py."""
from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()
DUMMY_HASH = password_hash.hash("not-a-real-password")
