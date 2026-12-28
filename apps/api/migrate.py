"""이메일 전체 중복 금지였던 SQLite DB를 property별 구조로 변환. API를 끄고 한 번만 실행."""
import os, shutil, time
os.environ["MIGRATING"] = "1"
from sqlalchemy import inspect, select, insert
from main import engine, Base, Owner, User

path = engine.url.database
if engine.url.get_backend_name() != "sqlite":
    raise SystemExit("SQLite 전용입니다")
if not any(c["column_names"] == ["email"] for c in inspect(engine).get_unique_constraints("users")):
    raise SystemExit("변환할 필요가 없습니다")
backup = f"{path}.{int(time.time())}.bak"
shutil.copy(path, backup)
tables = [Owner.__table__, User.__table__]
with engine.connect() as c:
    data = [[dict(r._mapping) for r in c.execute(select(t))] for t in tables]
with engine.begin() as c:
    Base.metadata.drop_all(c, tables=tables[::-1])
    Base.metadata.create_all(c, tables=tables)
    for t, rows in zip(tables, data):
        if rows: c.execute(insert(t), rows)
print(f"변환 완료. 백업: {backup}")
