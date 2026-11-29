from alembic import context

from app import models
from app.config import Settings
from app.db import make_engine


def run(connection):
    context.configure(connection=connection, target_metadata=models.Base.metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


provided = context.config.attributes.get("connection")
if provided is not None:
    run(provided)
else:
    engine = make_engine(Settings().db_path)
    with engine.connect() as connection:
        run(connection)
    engine.dispose()
