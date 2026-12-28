"""도어록 시뮬레이터.  python lock_simulator.py SL-0001 SL-0002 --battery 80"""
import argparse, json, time
from datetime import datetime, timezone
import paho.mqtt.client as mqtt

p = argparse.ArgumentParser()
p.add_argument("ids", nargs="+"); p.add_argument("--battery", type=int, default=90)
p.add_argument("--host", default="127.0.0.1"); p.add_argument("--port", type=int, default=1883)
p.add_argument("--interval", type=int, default=10)
args = p.parse_args()

def make(device_id):
    done = set()
    def publish(c, kind, data):
        return c.publish(f"locks/{device_id}/{kind}", json.dumps(data), qos=1)
    def on_connect(c, *a):
        c.subscribe(f"locks/{device_id}/cmd", 1)
        publish(c, "status", {"online": True, "battery": args.battery})
        print(f"[{device_id}] 접속")
    def on_message(c, u, msg):
        cmd = json.loads(msg.payload)
        if cmd["cmd_id"] in done: return                      # 중복 실행 금지
        done.add(cmd["cmd_id"])
        if datetime.fromisoformat(cmd["expires_at"]) < datetime.now(timezone.utc):
            result = "만료"                                    # 지난 명령은 실행하지 않음
        else:
            result = "ok"
            if cmd["type"] == "unlock": print(f"[{device_id}] 문 열림")
        publish(c, "result", {"cmd_id": cmd["cmd_id"], "result": result})
        print(f"[{device_id}] {cmd['type']} → {result}")
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    c.on_connect, c.on_message = on_connect, on_message
    c.will_set(f"locks/{device_id}/status", json.dumps({"online": False}), qos=1)
    c.connect_async(args.host, args.port, keepalive=60)
    c.loop_start()
    return c, publish

locks = [make(i) for i in args.ids]
try:
    while True:
        time.sleep(args.interval)
        for c, publish in locks:
            if c.is_connected(): publish(c, "status", {"online": True, "battery": args.battery})
except KeyboardInterrupt:
    for c, publish in locks:
        if c.is_connected(): publish(c, "status", {"online": False}).wait_for_publish(2)
        c.disconnect(); c.loop_stop()
