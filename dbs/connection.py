from flask_sqlalchemy import SQLAlchemy

# Single shared db instance — imported everywhere via `from dbs.connection import db`
db = SQLAlchemy()

def get_db():
    """Yield a raw SQLAlchemy session (used by FastAPI; Flask uses db.session directly)."""
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy import create_engine
    import os
    from urllib.parse import quote_plus

    db_user = os.getenv("DB_USER", "root")
    db_pass = os.getenv("DB_PASSWORD", "")
    db_host = os.getenv("DB_HOST", "localhost")
    db_port = os.getenv("DB_PORT", "3306")
    db_name = os.getenv("DB_NAME", "mbti")

    url = f"mysql+pymysql://{db_user}:{quote_plus(db_pass)}@{db_host}:{db_port}/{db_name}"
    engine = create_engine(url, pool_pre_ping=True)
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = Session()
    try:
        yield session
    finally:
        session.close()