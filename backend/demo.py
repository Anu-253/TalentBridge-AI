"""Local in-memory API. Run on loopback only. No Atlas or remote AI."""
import secrets
import tempfile
import mongomock
from app.factory import create_app
from app.config.settings import Settings
from app.services.ai.ml_service import MLProvider

_temp = tempfile.TemporaryDirectory(prefix="tb-demo-")
settings = Settings(_env_file=None, environment="demo", jwt_secret=secrets.token_urlsafe(48),
                    upload_dir=_temp.name, ai_provider="ml", groq_enabled=False, mongodb_db="demo")
app = create_app(db=mongomock.MongoClient(tz_aware=True)["demo"],
                 settings=settings, ai=MLProvider(settings))

# Only this isolated mongomock instance gets fictional demo records.
from app.scripts.seed import seed
seed(app.state.db)
