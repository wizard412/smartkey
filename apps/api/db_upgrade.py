import shutil, time
from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from pathlib import Path
from sqlalchemy import inspect

def upgrade(engine, metadata):
    cfg = Config()
    cfg.set_main_option("script_location", str(Path(__file__).parent / "migrations"))
    cfg.attributes.update(engine=engine, metadata=metadata)
    with engine.connect() as c:
        current = MigrationContext.configure(c).get_current_revision()
    path = engine.url.database
    if current != ScriptDirectory.from_config(cfg).get_current_head() and engine.url.get_backend_name() == "sqlite" and inspect(engine).get_table_names():
        shutil.copy(path, f"{path}.{int(time.time())}.bak")  # 변경 전 자동 백업
    command.upgrade(cfg, "head")
