import os
os.environ.update(DATABASE_URL="sqlite:///./test.db", ADMIN_EMAIL="admin@example.com", TEST_MODE="1", MQTT_DISABLED="1")
if os.path.exists("test.db"): os.remove("test.db")
from fastapi.testclient import TestClient
from main import app

a = TestClient(app)
assert a.get("/owners").status_code == 401
assert a.post("/login", json={"email": "admin@example.com", "password": "1234"}).status_code == 200
def make(n):
    return a.post("/owners", json={"property_name": n, "owner_name": "홍길동", "phone": "010-0000-0000", "email": f"{n}@example.com", "pms": True}).json()
x, y = make("x"), make("y")
rooms = [{"dong": "A", "floor": 2, "ho": "201"}]
assert a.put(f"/owners/{x['id']}/rooms", json=rooms).status_code == 200
assert a.put(f"/owners/{x['id']}/rooms", json=rooms * 2).status_code == 409
o = TestClient(app)
cred = {"email": x["email"], "password": "1234"}
assert o.post("/login", json=cred, headers={"x-tenant": y["slug"]}).status_code == 401
assert o.post("/login", json=cred, headers={"x-tenant": x["slug"]}).status_code == 200
assert len(o.get("/my/rooms", headers={"x-tenant": x["slug"]}).json()["rooms"]) == 1
assert o.get("/my/rooms", headers={"x-tenant": y["slug"]}).status_code == 403
assert o.get("/owners", headers={"x-tenant": x["slug"]}).status_code == 403
h = {"x-tenant": x["slug"]}
ticket = a.post(f"/owners/{x['id']}/view-ticket").json()
v = TestClient(app)
assert v.post("/enter", json=ticket, headers={"x-tenant": y["slug"]}).status_code == 401
assert v.post("/enter", json=ticket, headers=h).status_code == 200
assert v.post("/enter", json=ticket, headers=h).status_code == 401
assert v.post("/my/password", json={"current": "1234", "new": "abcd"}, headers=h).status_code == 403
assert o.post("/my/password", json={"current": "1234", "new": "abcd"}, headers=h).status_code == 200
assert o.post("/login", json=cred, headers=h).status_code == 401
rows = a.get("/logs").json()
assert {r["channel"] for r in rows} == {"이메일", "문자", "관리자 접속"}
assert o.get("/logs", headers=h).status_code == 403
dup = {"property_name": " X ", "owner_name": "홍길동", "phone": "010-0000-0000", "email": "z@example.com"}
assert a.post("/owners", json=dup).status_code == 409
assert a.delete(f"/owners/{x['id']}").status_code == 200
assert a.get(f"/owners/{x['id']}").status_code == 404
assert o.get("/my/rooms", headers=h).status_code == 401
assert any(r["channel"] == "삭제" for r in a.get("/logs").json())
def same(n):
    return a.post("/owners", json={"property_name": n, "owner_name": "K", "phone": "010-0000-0000", "email": "same@example.com", "pms": True}).json()
p, q = same("p"), same("q")
cred2 = {"email": "same@example.com", "password": "1234"}
hp, hq = {"x-tenant": p["slug"]}, {"x-tenant": q["slug"]}
c = TestClient(app)
assert c.post("/login", json=cred2, headers=hp).status_code == 200
assert c.post("/my/password", json={"current": "1234", "new": "pppp"}, headers=hp).status_code == 200
assert c.post("/login", json=cred2, headers=hp).status_code == 401
assert c.post("/login", json=cred2, headers=hq).status_code == 200
assert c.post("/login", json=cred2).status_code == 401
a.put(f"/owners/{q['id']}/rooms", json=rooms)
room = c.get("/my/rooms", headers=hq).json()["rooms"][0]
from main import now
body = {"room_id": room["id"], "guest_name": "김철수", "phone": "010-1234-5678", "check_in": now()[:10] + "T00:00", "check_out": "2099-01-01T11:00"}
assert c.post("/my/reservations", json=body, headers=hq).status_code == 201
assert c.post("/my/reservations", json=body, headers=hq).status_code == 409
assert a.put(f"/owners/{q['id']}/rooms", json=[]).status_code == 409
def state():
    return c.get("/my/rooms", headers=hq).json()["rooms"][0]
rid = state()["reservations"][0]["id"]
assert state()["status"] == "예약"
assert c.post(f"/my/reservations/{rid}/check-out", headers=hq).status_code == 409
assert c.post(f"/my/reservations/{rid}/check-in", headers=hq).status_code == 200 and state()["status"] == "재실"
assert c.post(f"/my/reservations/{rid}/check-out", headers=hq).status_code == 200
assert state()["status"] == "공실" and state()["cleaning"] == "필요"
assert c.put(f"/my/rooms/{room['id']}/cleaning", json={"cleaning": "완료"}, headers=hq).status_code == 200
two = rooms + [{"dong": "A", "floor": 2, "ho": "202"}]
assert a.put(f"/owners/{q['id']}/rooms", json=two).status_code == 200
r2 = [r for r in c.get("/my/rooms", headers=hq).json()["rooms"] if r["ho"] == "202"][0]
assert c.post("/my/reservations", json=body, headers=hq).status_code == 201
rid = state()["reservations"][0]["id"]
assert c.put(f"/my/reservations/{rid}", json=body | {"room_id": r2["id"], "note": "late"}, headers=hq).status_code == 200
assert state()["status"] == "공실"
assert c.get(f"/my/timeline?start={now()[:10]}", headers=hq).json()
assert c.get("/my/guests?q=01012345678", headers=hq).json()[0]["stays"] == 1
assert c.post("/my/types", json={"name": "Double", "capacity": 2}, headers=hq).status_code == 201
tid = c.get("/my/rooms", headers=hq).json()["types"][0]["id"]
assert c.put(f"/my/rooms/{r2['id']}/type", json={"type_id": tid}, headers=hq).status_code == 200
assert c.post("/my/staff", json={"name": "H", "email": "h@example.com", "password": "1234", "role": "housekeeping"}, headers=hq).status_code == 201
k = TestClient(app)
assert k.post("/login", json={"email": "h@example.com", "password": "1234"}, headers=hq).status_code == 200
assert all(not r["reservations"] for r in k.get("/my/rooms", headers=hq).json()["rooms"])
assert k.get("/my/guests", headers=hq).status_code == 403 and k.get("/my/staff", headers=hq).status_code == 403
base = f"/owners/{q['id']}/rooms"
assert a.put(f"{base}/{r2['id']}/lock", json={"device_id": "SL-0001"}).status_code == 200
assert a.put(f"{base}/{room['id']}/lock", json={"device_id": "SL-0001"}).status_code == 409
assert a.put(base, json=rooms).status_code == 409
from main import on_status
on_status("SL-0001", {"battery": 15})
lk = [r for r in c.get("/my/rooms", headers=hq).json()["rooms"] if r["id"] == r2["id"]][0]["lock"]
assert lk["online"] and lk["battery"] == 15 and lk["warnings"] == ["배터리 부족"]
on_status("SL-0001", {"online": False})
assert not a.get(f"/owners/{q['id']}/locks").json()["rooms"][1]["lock"]["online"]
assert a.delete(f"{base}/{r2['id']}/lock").status_code == 200
# 모바일키
from iot import gateway
gateway.command = lambda *a, **k: "ok"
assert a.put(f"{base}/{room['id']}/lock", json={"device_id": "SL-0002"}).status_code == 200
on_status("SL-0002", {"battery": 90})
res = c.post("/my/reservations", json=body, headers=hq).json()
g = {"token": res["link"].split("#")[1], "last4": "5678"}
v = TestClient(app)
assert v.post("/guest/unlock", json=g, headers=hp).status_code == 404
assert v.post("/guest/unlock", json=g | {"last4": "0000"}, headers=hq).status_code == 401
assert v.post("/guest/key", json=g, headers=hq).json()["usable"]
assert v.post("/guest/unlock", json=g, headers=hq).status_code == 200
assert state()["status"] == "재실"
kid = state()["reservations"][0]["id"]
new = c.post(f"/my/keys/{kid}", headers=hq).json()["link"].split("#")[1]
assert v.post("/guest/key", json=g, headers=hq).status_code == 404
g = g | {"token": new}
assert c.post(f"/my/reservations/{kid}/check-out", headers=hq).status_code == 200
assert v.post("/guest/unlock", json=g, headers=hq).status_code == 410
later = body | {"check_in": "2098-01-01T15:00", "check_out": "2098-01-02T11:00"}
g2 = g | {"token": c.post("/my/reservations", json=later | {"check_in": "2099-02-01T15:00", "check_out": "2099-02-02T11:00"}, headers=hq).json()["link"].split("#")[1]}
assert v.post("/guest/unlock", json=g2, headers=hq).status_code == 409
for _ in range(5): v.post("/guest/key", json=g2 | {"last4": "0000"}, headers=hq)
assert v.post("/guest/key", json=g2, headers=hq).status_code == 423
assert a.delete(f"/owners/{q['id']}").status_code == 200
print("API 테스트 통과")
os.remove("test.db")
