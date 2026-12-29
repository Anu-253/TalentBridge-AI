"""Explicit, read-only connectivity check. Safe to import during pytest discovery."""
def main():
    from app.config.settings import get_settings
    from app.config.database import create_client, ping
    try:
        cfg = get_settings()
        if not cfg.mongodb_db.strip() or not cfg.mongodb_uri:
            raise SystemExit("Set MONGODB_URI and MONGODB_DB (or MONGO_URI and DATABASE_NAME).")
        with create_client(cfg.mongodb_uri) as client:
            db = client[cfg.mongodb_db]
            if not ping(db):
                raise SystemExit("Ping failed. Check Atlas access, URI and network.")
            print("Ping OK. Selected database:", db.name)
            print("Existing collection count:", len(db.list_collection_names()))
            from index_check import inspect_indexes
            issues = inspect_indexes(db)
            if issues:
                raise SystemExit("\n".join(issues))
            print("No obvious index conflicts. No writes performed.")
    except Exception as exc:
        raise SystemExit("Database check failed (" + type(exc).__name__ + "). Check configuration and permissions.") from None

if __name__ == "__main__":
    main()
