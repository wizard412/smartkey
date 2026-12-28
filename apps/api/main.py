import hashlib, hmac, os, secrets, time
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from threading import Lock
from db_upgrade import upgrade
from iot import gateway
from notify import send_email, send_sms
import jwt
from fastapi import FastAPI, HTTPException, Depends, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, func, inspect, select, ForeignKey, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session

engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///./dev.db"))
SECRET = os.getenv("JWT_SECRET") or secrets.token_hex(32)

class Base(DeclarativeBase): pass
class Owner(Base):
    __tablename__ = "owners"
    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(unique=True)
    property_name: Mapped[str]; owner_name: Mapped[str]; phone: Mapped[str]
    email: Mapped[str]
    pms: Mapped[bool]
class User(Base):
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("owner_id", "email"),)  # property별로 구분
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str]
    password: Mapped[str]; role: Mapped[str]  # solution_admin, property_owner, front, housekeeping
    name: Mapped[str | None]
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("owners.id"))
class Room(Base):
    __tablename__ = "rooms"
    __table_args__ = (UniqueConstraint("owner_id", "dong", "floor", "ho"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("owners.id"), index=True)
    dong: Mapped[str]; floor: Mapped[int]; ho: Mapped[str]
    type_id: Mapped[int | None]

class RoomType(Base):
    __tablename__ = "room_types"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("owners.id"), index=True)
    name: Mapped[str]; capacity: Mapped[int]

class Reservation(Base):
    __tablename__ = "reservations"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("owners.id"), index=True)
    room_id: Mapped[int] = mapped_column(ForeignKey("rooms.id"), index=True)
    guest_name: Mapped[str]; phone: Mapped[str]
    check_in: Mapped[str]; check_out: Mapped[str]  # 한국시간 YYYY-MM-DDTHH:MM
    status: Mapped[str]  # confirmed, checked_in, checked_out, cancelled, no_show
    note: Mapped[str] = mapped_column(default="", server_default="")

class RoomState(Base):
    __tablename__ = "room_states"
    room_id: Mapped[int] = mapped_column(ForeignKey("rooms.id"), primary_key=True)
    cleaning: Mapped[str]

class SmartLock(Base):
    __tablename__ = "smart_locks"
    id: Mapped[int] = mapped_column(primary_key=True)
    device_id: Mapped[str] = mapped_column(unique=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("owners.id"))
    room_id: Mapped[int] = mapped_column(ForeignKey("rooms.id"), unique=True)
    battery: Mapped[int | None]; last_seen: Mapped[str | None]
    online: Mapped[bool] = mapped_column(default=False)

class MobileKey(Base):
    __tablename__ = "mobile_keys"
    id: Mapped[int] = mapped_column(primary_key=True)
    reservation_id: Mapped[int] = mapped_column(ForeignKey("reservations.id"), unique=True)
    token_hash: Mapped[str] = mapped_column(unique=True)
    revoked: Mapped[bool]; fails: Mapped[int]

class Log(Base):
    __tablename__ = "logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[str]; property_name: Mapped[str]; channel: Mapped[str]
    target: Mapped[str]; status: Mapped[str]; detail: Mapped[str]

def add_log(s, o, channel, target, status, detail=""):
    s.add(Log(created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"), property_name=o.property_name, channel=channel, target=target, status=status, detail=detail))

def hash_pw(pw, salt=None):
    salt = salt or secrets.token_hex(16)
    return salt + ":" + hashlib.scrypt(pw.encode(), salt=salt.encode(), n=2**14, r=8, p=1).hex()

upgrade(engine, Base.metadata)
if not os.getenv("MIGRATING") and any(c["column_names"] == ["email"] for c in inspect(engine).get_unique_constraints("users")):
    raise RuntimeError("이전 DB 구조입니다. 'python migrate.py'를 먼저 실행하세요")
if os.getenv("ADMIN_EMAIL") and os.getenv("ADMIN_PASSWORD"):
    with Session(engine) as s:
        if not s.scalar(select(User).where(User.role == "solution_admin")):
            s.add(User(email=os.environ["ADMIN_EMAIL"].lower(), password=hash_pw(os.environ["ADMIN_PASSWORD"]), role="solution_admin"))
            s.commit()

TEST_MODE = os.getenv("TEST_MODE", "1") == "1"
TEMP_PASSWORD = os.getenv("OWNER_TEMP_PASSWORD", "1234")
if TEST_MODE:  # 테스트 버전: 관리자 계정을 매 시작 시 고정값으로 맞춤
    with Session(engine) as s:
        a = s.scalar(select(User).where(User.role == "solution_admin")) or User(role="solution_admin")
        a.email, a.password = "admin@example.com", hash_pw("1234")
        s.add(a); s.commit()

OFFLINE_AFTER = int(os.getenv("LOCK_OFFLINE_AFTER", "35"))  # 초. 시뮬레이터 보고 주기 10초 기준

def on_status(device_id, data):
    with Session(engine) as s:
        lock = s.scalar(select(SmartLock).where(SmartLock.device_id == device_id))
        if not lock: return
        lock.online = data.get("online", True) is True
        if lock.online:
            lock.last_seen = datetime.now(timezone.utc).isoformat(timespec="seconds")
            if isinstance(data.get("battery"), int): lock.battery = max(0, min(100, data["battery"]))
        s.commit()

def lock_view(x):
    if not x: return None
    age = (datetime.now(timezone.utc) - datetime.fromisoformat(x.last_seen)).total_seconds() if x.last_seen else None
    online = bool(x.online and age is not None and age <= OFFLINE_AFTER)
    warnings = (["배터리 부족"] if x.battery is not None and x.battery <= 20 else []) + (["24시간 이상 통신 없음"] if age is not None and age >= 86400 else [])
    return {"device_id": x.device_id, "online": online, "battery": x.battery, "last_seen": x.last_seen, "warnings": warnings}

@asynccontextmanager
async def lifespan(app):
    if os.getenv("MQTT_DISABLED") != "1": gateway.start(on_status)
    yield
    if gateway.client: gateway.client.loop_stop(); gateway.client.disconnect()

app = FastAPI(lifespan=lifespan)
used_tickets: set[str] = set()
ADMIN_VIEW = TEST_MODE  # 관리자 바로 접속은 개발 단계 전용
def dev_only():
    if not ADMIN_VIEW: raise HTTPException(404, "Not Found")
OWNER_URL = os.getenv("OWNER_URL_TEMPLATE", "http://{slug}.localhost:3000")
def db():
    with Session(engine) as s:
        yield s
def tenant(req: Request):
    return req.headers.get("x-tenant", "")

def current(req: Request, s: Session = Depends(db)):
    try:
        uid = int(jwt.decode(req.cookies.get("session", ""), SECRET, algorithms=["HS256"])["sub"])
    except (jwt.PyJWTError, KeyError):
        raise HTTPException(401, "로그인이 필요합니다")
    u = s.get(User, uid)
    if not u: raise HTTPException(401, "로그인이 필요합니다")
    slug = s.get(Owner, u.owner_id).slug if u.owner_id else ""
    if slug != tenant(req): raise HTTPException(403, "접속 도메인이 다릅니다")
    return u
def admin(u: User = Depends(current)):
    if u.role != "solution_admin": raise HTTPException(403, "권한이 없습니다")
    return u

class Login(BaseModel):
    email: str; password: str
@app.post("/login")
def login(body: Login, req: Request, res: Response, s: Session = Depends(db)):
    slug = tenant(req)  # 접속 도메인의 property 안에서만 계정을 찾음
    oid = s.scalar(select(Owner.id).where(Owner.slug == slug)) if slug else None
    u = s.scalar(select(User).where(User.email == body.email.strip().lower(), User.owner_id == oid)) if oid or not slug else None
    ok = u and hmac.compare_digest(u.password, hash_pw(body.password, u.password.split(":")[0]))
    if not ok:
        raise HTTPException(401, "이메일 또는 비밀번호를 확인하세요")
    token = jwt.encode({"sub": str(u.id), "exp": int(time.time()) + 8 * 3600}, SECRET, algorithm="HS256")
    res.set_cookie("session", token, httponly=True, samesite="lax", secure=os.getenv("COOKIE_SECURE") == "1", max_age=8 * 3600)
    return {"role": u.role}
@app.post("/logout")
def logout(res: Response):
    res.delete_cookie("session"); return {}

class OwnerIn(BaseModel):
    model_config = {"str_strip_whitespace": True}
    property_name: str = Field(min_length=1, max_length=100)
    owner_name: str = Field(min_length=1, max_length=50)
    phone: str = Field(pattern=r"^\+?[0-9\- ]{8,20}$")
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    pms: bool = False

def view(s, o):
    n = len(s.scalars(select(Room.id).where(Room.owner_id == o.id)).all())
    return {k: getattr(o, k) for k in ("id", "slug", "property_name", "owner_name", "phone", "email", "pms")} | {"rooms": n, "locks": len(s.scalars(select(SmartLock.id).where(SmartLock.owner_id == o.id)).all())}
def get_owner(s, oid):
    o = s.get(Owner, oid)
    if not o: raise HTTPException(404, "없는 property owner입니다")
    return o
def check_name(s, name, owner_id=None):
    found = s.scalar(select(Owner.id).where(func.lower(Owner.property_name) == name.lower()))
    if found and found != owner_id: raise HTTPException(409, "이미 등록된 Property name입니다")

@app.get("/owners", dependencies=[Depends(admin)])
def owners(s: Session = Depends(db)):
    return [view(s, o) for o in s.scalars(select(Owner).order_by(Owner.id))]
@app.get("/owners/{oid}", dependencies=[Depends(admin)])
def owner(oid: int, s: Session = Depends(db)):
    return view(s, get_owner(s, oid))
@app.post("/owners", dependencies=[Depends(admin)], status_code=201)
def create(body: OwnerIn, s: Session = Depends(db)):
    data = body.model_dump() | {"email": body.email.lower()}
    check_name(s, data["property_name"])
    o = Owner(slug="p" + secrets.token_hex(3), **data); s.add(o); s.flush()
    pw = TEMP_PASSWORD if TEST_MODE else secrets.token_urlsafe(9)
    s.add(User(email=o.email, password=hash_pw(pw), role="property_owner", owner_id=o.id)); s.commit()
    text = f"[SmartKey] {o.property_name} 계정이 등록되었습니다.\n접속: {OWNER_URL.format(slug=o.slug)}\n이메일: {o.email}\n임시 비밀번호: {pw}\n로그인 후 환경설정에서 변경해 주세요."
    add_log(s, o, "이메일", o.email, *send_email(o.email, "[SmartKey] 계정 안내", text))
    add_log(s, o, "문자", o.phone, *send_sms(o.phone, text))
    s.commit()
    return view(s, o)
@app.put("/owners/{oid}", dependencies=[Depends(admin)])
def update(oid: int, body: OwnerIn, s: Session = Depends(db)):
    o = get_owner(s, oid); u = s.scalar(select(User).where(User.owner_id == oid, User.role == "property_owner"))
    if s.scalar(select(User.id).where(User.owner_id == oid, User.email == body.email.lower(), User.id != u.id)):
        raise HTTPException(409, "직원 계정에서 사용 중인 이메일입니다")
    data = body.model_dump() | {"email": body.email.lower()}
    check_name(s, data["property_name"], oid)
    for k, v in data.items(): setattr(o, k, v)
    u.email = o.email; s.commit()
    return view(s, o)

def set_session(res, user_id, by_admin=False):
    token = jwt.encode({"sub": str(user_id), "adm": by_admin, "exp": int(time.time()) + 8 * 3600}, SECRET, algorithm="HS256")
    res.set_cookie("session", token, httponly=True, samesite="lax", secure=os.getenv("COOKIE_SECURE") == "1", max_age=8 * 3600)

@app.post("/owners/{oid}/view-ticket", dependencies=[Depends(dev_only), Depends(admin)])
def view_ticket(oid: int, s: Session = Depends(db)):
    add_log(s, get_owner(s, oid), "관리자 접속", "-", "발급"); s.commit()
    return {"ticket": jwt.encode({"view": oid, "jti": secrets.token_hex(8), "exp": int(time.time()) + 60}, SECRET, algorithm="HS256")}

class Ticket(BaseModel):
    ticket: str
@app.post("/enter", dependencies=[Depends(dev_only)])
def enter(body: Ticket, req: Request, res: Response, s: Session = Depends(db)):
    try:
        t = jwt.decode(body.ticket, SECRET, algorithms=["HS256"])
        o, jti = s.get(Owner, t["view"]), t["jti"]
    except (jwt.PyJWTError, KeyError):
        raise HTTPException(401, "접속 링크가 만료되었습니다")
    if not o or o.slug != tenant(req) or jti in used_tickets:
        raise HTTPException(401, "사용할 수 없는 접속 링크입니다")
    used_tickets.add(jti)
    set_session(res, s.scalar(select(User).where(User.owner_id == o.id, User.role == "property_owner")).id, True)
    return {}

class PasswordIn(BaseModel):
    current: str
    new: str = Field(min_length=4, max_length=100)
@app.post("/my/password")
def change_password(body: PasswordIn, req: Request, u: User = Depends(current), s: Session = Depends(db)):
    if jwt.decode(req.cookies["session"], SECRET, algorithms=["HS256"]).get("adm"):
        raise HTTPException(403, "관리자 접속에서는 비밀번호를 바꿀 수 없습니다")
    if not hmac.compare_digest(u.password, hash_pw(body.current, u.password.split(":")[0])):
        raise HTTPException(400, "현재 비밀번호가 다릅니다")
    u.password = hash_pw(body.new); s.commit()
    return {}

@app.delete("/owners/{oid}", dependencies=[Depends(admin)])
def delete_owner(oid: int, s: Session = Depends(db)):
    o = get_owner(s, oid)
    for r in s.scalars(select(Room).where(Room.owner_id == oid)): purge_room(s, r.id)
    for model in (SmartLock, Room, RoomType, User):
        for row in s.scalars(select(model).where(model.owner_id == oid)): s.delete(row)
    s.flush()
    add_log(s, o, "삭제", "-", "성공")
    s.delete(o); s.commit()
    return {}

@app.get("/owners/{oid}/locks", dependencies=[Depends(admin)])
def locks(oid: int, s: Session = Depends(db)):
    get_owner(s, oid)
    mine = {x.room_id: x for x in s.scalars(select(SmartLock).where(SmartLock.owner_id == oid))}
    used = set(s.scalars(select(SmartLock.device_id)))
    return {"rooms": [r | {"lock": lock_view(mine.get(r["id"]))} for r in room_list(s, oid)],
            "discovered": sorted(set(gateway.seen) - used), "broker": bool(gateway.client and gateway.client.is_connected())}

class LockIn(BaseModel):
    device_id: str = Field(pattern=r"^[A-Za-z0-9_-]{4,40}$")
def room_of(s, oid, rid):
    r = s.get(Room, rid)
    if not r or r.owner_id != oid: raise HTTPException(404, "없는 객실입니다")
    return r
@app.put("/owners/{oid}/rooms/{rid}/lock", dependencies=[Depends(admin)])
def set_lock(oid: int, rid: int, body: LockIn, s: Session = Depends(db)):
    room_of(s, oid, rid)
    if s.scalar(select(SmartLock.id).where(SmartLock.room_id == rid)): raise HTTPException(409, "먼저 기존 스마트락을 해제하세요")
    if s.scalar(select(SmartLock.id).where(SmartLock.device_id == body.device_id)): raise HTTPException(409, "이미 다른 객실에 등록된 ID입니다")
    s.add(SmartLock(device_id=body.device_id, owner_id=oid, room_id=rid, online=False))
    add_log(s, get_owner(s, oid), "스마트락 등록", body.device_id, "성공"); s.commit()
    return {}
def lock_of(s, oid, rid):
    x = s.scalar(select(SmartLock).where(SmartLock.owner_id == oid, SmartLock.room_id == rid))
    if not x: raise HTTPException(404, "등록된 스마트락이 없습니다")
    return x
@app.delete("/owners/{oid}/rooms/{rid}/lock", dependencies=[Depends(admin)])
def unset_lock(oid: int, rid: int, s: Session = Depends(db)):
    x = lock_of(s, oid, rid)
    add_log(s, get_owner(s, oid), "스마트락 해제", x.device_id, "성공"); s.delete(x); s.commit()
    return {}
@app.post("/owners/{oid}/rooms/{rid}/lock/test", dependencies=[Depends(admin)])
def test_lock(oid: int, rid: int, s: Session = Depends(db)):
    return {"result": gateway.command(lock_of(s, oid, rid).device_id, "ping")}

class RoomIn(BaseModel):
    dong: str = Field(min_length=1, max_length=20)
    floor: int = Field(ge=-10, le=200)
    ho: str = Field(min_length=1, max_length=10)

def room_list(s, oid):
    q = select(Room).where(Room.owner_id == oid).order_by(Room.dong, Room.floor, Room.ho)
    return [{"id": r.id, "dong": r.dong, "floor": r.floor, "ho": r.ho, "type_id": r.type_id} for r in s.scalars(q)]
@app.get("/owners/{oid}/rooms", dependencies=[Depends(admin)])
def rooms(oid: int, s: Session = Depends(db)):
    get_owner(s, oid); return room_list(s, oid)
@app.put("/owners/{oid}/rooms", dependencies=[Depends(admin)])
def save_rooms(oid: int, body: list[RoomIn], s: Session = Depends(db)):
    get_owner(s, oid)
    wanted = [(r.dong.strip(), r.floor, r.ho.strip()) for r in body]
    if len(set(wanted)) != len(wanted): raise HTTPException(409, "중복된 호수가 있습니다")
    old = {(r.dong, r.floor, r.ho): r for r in s.scalars(select(Room).where(Room.owner_id == oid))}
    for key, r in old.items():
        if key in wanted: continue
        if s.scalar(select(SmartLock.id).where(SmartLock.room_id == r.id)):
            raise HTTPException(409, f"{r.ho}호는 스마트락을 해제한 뒤 삭제하세요")
        if any(x.status == "checked_in" or (x.status == "confirmed" and x.check_out > now()) for x in s.scalars(select(Reservation).where(Reservation.room_id == r.id))):
            raise HTTPException(409, f"{r.ho}호는 예약 또는 투숙 중이라 삭제할 수 없습니다")
        purge_room(s, r.id); s.delete(r)
    for d, f, h in wanted:
        if (d, f, h) not in old: s.add(Room(owner_id=oid, dong=d, floor=f, ho=h))
    s.commit(); return room_list(s, oid)

@app.get("/logs", dependencies=[Depends(admin)])
def logs(s: Session = Depends(db)):
    q = select(Log).order_by(Log.id.desc()).limit(200)
    return [{k: getattr(x, k) for k in ("id", "created_at", "property_name", "channel", "target", "status", "detail")} for x in s.scalars(q)]

KST = timezone(timedelta(hours=9))
def now():
    return datetime.now(KST).strftime("%Y-%m-%dT%H:%M")
booking_lock = Lock()

def purge_room(s, room_id):
    ids = select(Reservation.id).where(Reservation.room_id == room_id)
    for k in s.scalars(select(MobileKey).where(MobileKey.reservation_id.in_(ids))): s.delete(k)
    s.flush()
    for model in (Reservation, RoomState):
        for row in s.scalars(select(model).where(model.room_id == room_id)): s.delete(row)
    s.flush()

def my_owner(u: User = Depends(current), s: Session = Depends(db)):
    if not u.owner_id: raise HTTPException(403, "권한이 없습니다")
    return s.get(Owner, u.owner_id)
def boss(u: User = Depends(current), o: Owner = Depends(my_owner)):
    if u.role != "property_owner": raise HTTPException(403, "대표 계정만 가능합니다")
    return o
def pms_owner(u: User = Depends(current), o: Owner = Depends(my_owner)):
    if u.role == "housekeeping": raise HTTPException(403, "권한이 없습니다")
    if not o.pms: raise HTTPException(403, "예약은 외부 PMS에서 관리합니다")
    return o
def own(s, model, rid, o):
    row = s.get(model, rid)
    if not row or row.owner_id != o.id: raise HTTPException(404, "찾을 수 없습니다")
    return row

@app.get("/my/rooms")
def my_rooms(u: User = Depends(current), o: Owner = Depends(my_owner), s: Session = Depends(db)):
    t = now()
    active = [x for x in s.scalars(select(Reservation).where(Reservation.owner_id == o.id).order_by(Reservation.check_in))
              if x.status == "checked_in" or (x.status == "confirmed" and x.check_out > t)]
    cleaning = {c.room_id: c.cleaning for c in s.scalars(select(RoomState))}
    rooms = []
    for r in room_list(s, o.id):
        mine = sorted((x for x in active if x.room_id == r["id"]), key=lambda x: (x.status != "checked_in", x.check_in))
        status = "공실" if not mine else "재실" if mine[0].status == "checked_in" else "예약"
        lock = s.scalar(select(SmartLock).where(SmartLock.room_id == r["id"]))
        rooms.append(r | {"lock": lock_view(lock), "status": status, "cleaning": cleaning.get(r["id"], "완료"),
                          "reservations": [] if u.role == "housekeeping" else [res_view(x) | {"key": key_state(s, x.id)} for x in mine]})
    types = [{"id": x.id, "name": x.name, "capacity": x.capacity} for x in s.scalars(select(RoomType).where(RoomType.owner_id == o.id))]
    return {"property_name": o.property_name, "pms": o.pms, "role": u.role, "today": t[:10], "rooms": rooms, "types": types}

class ReservationIn(BaseModel):
    model_config = {"str_strip_whitespace": True}
    room_id: int
    guest_name: str = Field(min_length=1, max_length=50)
    phone: str = Field(pattern=r"^\+?[0-9\- ]{8,20}$")
    check_in: datetime
    check_out: datetime
    note: str = Field(default="", max_length=200)

def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()

def issue_key(s, o, r):
    """새 링크 발급(이전 링크는 무효) 후 문자 발송. 유효기간·객실은 예약을 따름."""
    token = secrets.token_urlsafe(24)
    k = s.scalar(select(MobileKey).where(MobileKey.reservation_id == r.id))
    if not k:
        k = MobileKey(reservation_id=r.id); s.add(k)
    k.token_hash, k.revoked, k.fails = digest(token), False, 0
    link = f"{OWNER_URL.format(slug=o.slug)}/k#{token}"
    text = f"[{o.property_name}] 모바일키 {link}\n이용: {r.check_in.replace('T', ' ')} ~ {r.check_out.replace('T', ' ')}\n휴대폰 뒤 4자리로 확인합니다."
    add_log(s, o, "키 발송", r.phone, *send_sms(r.phone, text))
    return link

def key_state(s, rid):
    k = s.scalar(select(MobileKey).where(MobileKey.reservation_id == rid))
    return "미발급" if not k else "폐기" if k.revoked else "잠김" if k.fails >= 5 else "발급"

def res_view(x):
    return {k: getattr(x, k) for k in ("id", "room_id", "guest_name", "phone", "check_in", "check_out", "status", "note")}

def checked_times(s, o, body, keep_start=None):
    own(s, Room, body.room_id, o)
    start = keep_start or body.check_in.strftime("%Y-%m-%dT%H:%M")
    end = body.check_out.strftime("%Y-%m-%dT%H:%M")
    if end <= start or end <= now(): raise HTTPException(422, "체크인·체크아웃 일시를 확인하세요")
    return start, end

def check_clash(s, room_id, start, end, skip=0):
    if s.scalar(select(Reservation.id).where(Reservation.room_id == room_id, Reservation.id != skip,
            Reservation.status.in_(["confirmed", "checked_in"]), Reservation.check_in < end, Reservation.check_out > start)):
        raise HTTPException(409, "해당 기간에 이미 예약이 있습니다")

@app.post("/my/reservations", status_code=201)
def reserve(body: ReservationIn, o: Owner = Depends(pms_owner), s: Session = Depends(db)):
    start, end = checked_times(s, o, body)
    with booking_lock:
        check_clash(s, body.room_id, start, end)
        r = Reservation(owner_id=o.id, room_id=body.room_id, guest_name=body.guest_name, phone=body.phone, note=body.note, check_in=start, check_out=end, status="confirmed")
        s.add(r); s.flush()
        s.commit()
    link = issue_key(s, o, r); s.commit()
    return {"link": link} if TEST_MODE else {}

@app.put("/my/reservations/{rid}")
def change(rid: int, body: ReservationIn, o: Owner = Depends(pms_owner), s: Session = Depends(db)):
    r = own(s, Reservation, rid, o)
    if r.status not in ("confirmed", "checked_in"): raise HTTPException(409, "종료된 예약은 수정할 수 없습니다")
    start, end = checked_times(s, o, body, r.check_in if r.status == "checked_in" else None)
    with booking_lock:
        check_clash(s, body.room_id, start, end, r.id)
        if r.status == "checked_in" and body.room_id != r.room_id:
            if s.scalar(select(Reservation.id).where(Reservation.room_id == body.room_id, Reservation.status == "checked_in")):
                raise HTTPException(409, "투숙 중인 객실로는 옮길 수 없습니다")
            set_cleaning(s, r.room_id, "필요")
        new_phone = r.phone != body.phone
        r.room_id, r.guest_name, r.phone, r.note, r.check_in, r.check_out = body.room_id, body.guest_name, body.phone, body.note, start, end
        if new_phone: issue_key(s, o, r)
        s.commit()
    return {}

@app.get("/my/timeline")
def timeline(start: date, o: Owner = Depends(pms_owner), s: Session = Depends(db)):
    first, last = start.isoformat(), (start + timedelta(days=14)).isoformat()
    q = select(Reservation).where(Reservation.owner_id == o.id, Reservation.status.in_(["confirmed", "checked_in", "checked_out"]),
                                  Reservation.check_in < last, Reservation.check_out >= first)
    return [res_view(x) | {"key": key_state(s, x.id)} for x in s.scalars(q)]

@app.get("/my/guests")
def guests(q: str = "", o: Owner = Depends(pms_owner), s: Session = Depends(db)):
    found = {}
    rooms = {r["id"]: r["ho"] for r in room_list(s, o.id)}
    for x in s.scalars(select(Reservation).where(Reservation.owner_id == o.id).order_by(Reservation.check_in.desc())):
        g = found.setdefault(x.phone.replace("-", "").replace(" ", ""), {"name": x.guest_name, "phone": x.phone, "stays": 0, "history": []})
        g["stays"] += x.status in ("checked_in", "checked_out")
        g["history"].append(res_view(x) | {"ho": rooms.get(x.room_id, "")})
    return [g for k, g in found.items() if q in g["name"] or q.replace("-", "") in k][:100]

@app.post("/my/keys/{rid}")
def resend_key(rid: int, o: Owner = Depends(pms_owner), s: Session = Depends(db)):
    r = own(s, Reservation, rid, o)
    if r.status not in ("confirmed", "checked_in") or r.check_out <= now(): raise HTTPException(409, "종료된 예약입니다")
    link = issue_key(s, o, r); s.commit()
    return {"link": link} if TEST_MODE else {}
@app.delete("/my/keys/{rid}")
def revoke_key(rid: int, o: Owner = Depends(pms_owner), s: Session = Depends(db)):
    own(s, Reservation, rid, o)
    k = s.scalar(select(MobileKey).where(MobileKey.reservation_id == rid))
    if not k: raise HTTPException(404, "발급된 키가 없습니다")
    k.revoked = True; add_log(s, o, "키 폐기", "-", "성공"); s.commit()
    return {}

# 고객용: 로그인 없이 링크 토큰 + 휴대폰 뒤 4자리로 확인
class GuestIn(BaseModel):
    token: str = Field(max_length=100)
    last4: str = Field(pattern=r"^[0-9]{4}$")

def guest_access(body, req, s):
    k = s.scalar(select(MobileKey).where(MobileKey.token_hash == digest(body.token)))
    r = s.get(Reservation, k.reservation_id) if k else None
    o = s.get(Owner, r.owner_id) if r else None
    if not o or o.slug != tenant(req): raise HTTPException(404, "유효하지 않은 링크입니다")
    if k.revoked or r.status not in ("confirmed", "checked_in") or r.check_out <= now():
        raise HTTPException(410, "사용이 종료된 키입니다")
    if k.fails >= 5: raise HTTPException(423, "확인 실패가 많아 잠겼습니다. 숙소에 문의하세요")
    if "".join(c for c in r.phone if c.isdigit())[-4:] != body.last4:
        k.fails += 1; s.commit()
        raise HTTPException(401, "번호가 일치하지 않습니다")
    return o, r, s.get(Room, r.room_id), s.scalar(select(SmartLock).where(SmartLock.room_id == r.room_id))

@app.post("/guest/key")
def guest_key(body: GuestIn, req: Request, s: Session = Depends(db)):
    o, r, room, lock = guest_access(body, req, s)
    return {"property_name": o.property_name, "dong": room.dong, "floor": room.floor, "ho": room.ho,
            "check_in": r.check_in, "check_out": r.check_out, "usable": r.check_in <= now(),
            "online": bool(lock and lock_view(lock)["online"])}

@app.post("/guest/unlock")
def guest_unlock(body: GuestIn, req: Request, s: Session = Depends(db)):
    o, r, room, lock = guest_access(body, req, s)
    if r.check_in > now(): raise HTTPException(409, "체크인 시각 전입니다")
    if not lock or not lock_view(lock)["online"]: raise HTTPException(503, "도어록이 연결되어 있지 않습니다. 숙소에 연락하세요")
    result = gateway.command(lock.device_id, "unlock")
    add_log(s, o, "문열기", f"{room.dong} {room.ho}호", "성공" if result == "ok" else "실패", "" if result == "ok" else result)
    if result == "ok" and r.status == "confirmed" and not s.scalar(select(Reservation.id).where(Reservation.room_id == r.room_id, Reservation.status == "checked_in")):
        r.status = "checked_in"  # 첫 개방 = 체크인
    s.commit()
    if result != "ok": raise HTTPException(503, "문을 열지 못했습니다. 다시 시도하세요")
    return {}

class TypeIn(BaseModel):
    model_config = {"str_strip_whitespace": True}
    name: str = Field(min_length=1, max_length=30)
    capacity: int = Field(ge=1, le=30)
@app.post("/my/types", status_code=201)
def add_type(body: TypeIn, o: Owner = Depends(boss), s: Session = Depends(db)):
    s.add(RoomType(owner_id=o.id, **body.model_dump())); s.commit()
    return {}
class AssignIn(BaseModel):
    type_id: int | None
@app.put("/my/rooms/{room_id}/type")
def assign_type(room_id: int, body: AssignIn, o: Owner = Depends(boss), s: Session = Depends(db)):
    if body.type_id: own(s, RoomType, body.type_id, o)
    own(s, Room, room_id, o).type_id = body.type_id; s.commit()
    return {}

class StaffIn(BaseModel):
    model_config = {"str_strip_whitespace": True}
    name: str = Field(min_length=1, max_length=30)
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=4, max_length=100)
    role: str = Field(pattern="^(front|housekeeping)$")
@app.get("/my/staff")
def staff(o: Owner = Depends(boss), s: Session = Depends(db)):
    q = select(User).where(User.owner_id == o.id, User.role != "property_owner")
    return [{"id": u.id, "name": u.name, "email": u.email, "role": u.role} for u in s.scalars(q)]
@app.post("/my/staff", status_code=201)
def add_staff(body: StaffIn, o: Owner = Depends(boss), s: Session = Depends(db)):
    email = body.email.lower()
    if s.scalar(select(User.id).where(User.owner_id == o.id, User.email == email)): raise HTTPException(409, "이미 사용 중인 이메일입니다")
    s.add(User(owner_id=o.id, name=body.name, email=email, password=hash_pw(body.password), role=body.role)); s.commit()
    return {}
@app.delete("/my/staff/{uid}")
def remove_staff(uid: int, o: Owner = Depends(boss), s: Session = Depends(db)):
    u = own(s, User, uid, o)
    if u.role == "property_owner": raise HTTPException(403, "대표 계정은 삭제할 수 없습니다")
    s.delete(u); s.commit()
    return {}

def set_cleaning(s, room_id, value):
    s.merge(RoomState(room_id=room_id, cleaning=value))

@app.post("/my/reservations/{rid}/{action}")
def act(rid: int, action: str, o: Owner = Depends(pms_owner), s: Session = Depends(db)):
    r = own(s, Reservation, rid, o)
    need, after = {"no-show": ("confirmed", "no_show"), "check-in": ("confirmed", "checked_in"), "check-out": ("checked_in", "checked_out"), "cancel": ("confirmed", "cancelled")}.get(action, (None, None))
    if r.status != need: raise HTTPException(409, "처리할 수 없는 상태입니다")
    if action == "check-in":
        if r.check_in[:10] > now()[:10]: raise HTTPException(409, "체크인 날짜 전입니다")
        if s.scalar(select(Reservation.id).where(Reservation.room_id == r.room_id, Reservation.status == "checked_in")):
            raise HTTPException(409, "이전 투숙객의 체크아웃이 필요합니다")
    if action == "no-show" and r.check_in[:10] > now()[:10]: raise HTTPException(409, "체크인 날짜 전입니다")
    if action == "check-out": set_cleaning(s, r.room_id, "필요")
    r.status = after; s.commit()
    return {}

class CleaningIn(BaseModel):
    cleaning: str = Field(pattern="^(완료|필요|진행중)$")
@app.put("/my/rooms/{room_id}/cleaning")
def cleaning(room_id: int, body: CleaningIn, o: Owner = Depends(my_owner), s: Session = Depends(db)):
    own(s, Room, room_id, o); set_cleaning(s, room_id, body.cleaning); s.commit()
    return {}
