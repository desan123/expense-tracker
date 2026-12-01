import os
import secrets

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./expenses.db")
# Hosting providers give "postgres://..." or "postgresql://...". SQLAlchemy needs the driver name.
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql://" + DATABASE_URL[len("postgres://"):]
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len("postgresql://"):]
ACCESS_TOKEN_MINUTES = int(os.getenv("ACCESS_TOKEN_MINUTES", "60"))
JWT_ALGORITHM = "HS256"

# If SECRET_KEY is not set, a random key is generated at startup.
# Tokens then become invalid on restart. Always set SECRET_KEY in production.
SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_urlsafe(48)
