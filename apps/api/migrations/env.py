from alembic import context
with context.config.attributes["engine"].begin() as conn:
    context.configure(connection=conn, target_metadata=context.config.attributes["metadata"], render_as_batch=True)
    context.run_migrations()
