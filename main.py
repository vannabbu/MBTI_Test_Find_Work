import logging
import os

from dotenv import load_dotenv
from flask import Flask

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)


def create_app() -> Flask:
    app = Flask(__name__)

    # ── Secret key ──
    app.secret_key = os.getenv("FLASK_SECRET_KEY", "change-me-in-production")

    # ── Database ──
    db_user = os.getenv("DB_USER", "root")
    db_pass = os.getenv("DB_PASSWORD", "")
    db_host = os.getenv("DB_HOST", "localhost")
    db_port = os.getenv("DB_PORT", "3306")
    db_name = os.getenv("DB_NAME", "mbti")

    from urllib.parse import quote_plus
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"mysql+pymysql://{db_user}:{quote_plus(db_pass)}@{db_host}:{db_port}/{db_name}"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # ── Init extensions ──
    from dbs.connection import db
    db.init_app(app)

    # ── Register blueprints ──
    from controller.auth_controller import auth
    from view import views

    app.register_blueprint(auth)
    app.register_blueprint(views)

    # ── Contact controller also uses the views blueprint name; skip re-register ──
    # controller/contact_controller.py defines another `views` blueprint — we
    # use view.py's version which already has the /submit route.

    # ── Auto-create tables ──
    with app.app_context():
        # Import all models so SQLAlchemy knows about them
        import models.answers          # noqa: F401
        import models.personality_info # noqa: F401
        import models.questions        # noqa: F401
        import models.result           # noqa: F401
        import models.submit           # noqa: F401
        import models.user             # noqa: F401
        import models.user_test_history # noqa: F401

        try:
            db.create_all()
            logger.info("Database tables verified / created.")
        except Exception as exc:
            logger.error("db.create_all() failed: %s", exc)

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("FLASK_PORT", 5000))
    app.run(debug=os.getenv("FLASK_DEBUG", "true").lower() == "true", port=port)