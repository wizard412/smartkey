"""MQTT 게이트웨이. locks/{id}/status·result 구독, locks/{id}/cmd 발행. MQTT_HOST 등 환경변수로 설정."""
import json, os, secrets, threading
from datetime import datetime, timedelta, timezone
import paho.mqtt.client as mqtt

class Gateway:
    def __init__(self):
        self.client = None
        self.seen: dict[str, str] = {}      # 수신한 기기 id → 마지막 시각 (미등록 기기 검색용)
        self.waiting: dict[str, list] = {}  # cmd_id → [device_id, Event, result]

    def start(self, on_status):
        self.on_status = on_status
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        if os.getenv("MQTT_CA"):  # 운영: TLS
            c.tls_set(os.environ["MQTT_CA"], os.getenv("MQTT_CERT"), os.getenv("MQTT_KEY"))
        if os.getenv("MQTT_USER"):
            c.username_pw_set(os.environ["MQTT_USER"], os.getenv("MQTT_PASSWORD"))
        c.on_connect = lambda cl, *a: cl.subscribe([("locks/+/status", 1), ("locks/+/result", 1)])
        c.on_message = self._message
        c.connect_async(os.getenv("MQTT_HOST", "127.0.0.1"), int(os.getenv("MQTT_PORT", "1883")))
        c.loop_start()  # 끊기면 자동 재접속
        self.client = c

    def _message(self, client, userdata, msg):
        try:
            _, device_id, kind = msg.topic.split("/")
            data = json.loads(msg.payload)
            if kind == "status":
                if data.get("online", True):
                    self.seen[device_id] = datetime.now(timezone.utc).isoformat(timespec="seconds")
                else:
                    self.seen.pop(device_id, None)
                self.on_status(device_id, data)
            else:
                w = self.waiting.get(data.get("cmd_id"))
                if w and w[0] == device_id:
                    w[2] = data.get("result"); w[1].set()
        except Exception as e:  # 잘못된 메시지로 수신이 멈추지 않게 함
            print("MQTT 메시지 무시:", msg.topic, type(e).__name__)

    def command(self, device_id, kind, timeout=5, ttl=10):
        if not self.client or not self.client.is_connected(): return "broker 연결 안 됨"
        cmd_id = secrets.token_hex(8)
        w = self.waiting[cmd_id] = [device_id, threading.Event(), None]
        expires = (datetime.now(timezone.utc) + timedelta(seconds=ttl)).isoformat(timespec="seconds")
        self.client.publish(f"locks/{device_id}/cmd", json.dumps({"cmd_id": cmd_id, "type": kind, "expires_at": expires}), qos=1)
        w[1].wait(timeout)
        self.waiting.pop(cmd_id, None)
        return w[2] or "응답 없음"

gateway = Gateway()
