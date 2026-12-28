"""개발용 MQTT broker (127.0.0.1:1883, 인증·TLS 없음). 운영에는 Mosquitto/EMQX를 TLS로 사용."""
import asyncio, logging
from amqtt.broker import Broker

async def main():
    broker = Broker({"listeners": {"default": {"type": "tcp", "bind": "127.0.0.1:1883"}},
                     "plugins": {"amqtt.plugins.authentication.AnonymousAuthPlugin": {"allow_anonymous": True}}})
    await broker.start()
    print("MQTT broker: 127.0.0.1:1883 (Ctrl+C 종료)")
    await asyncio.Event().wait()

logging.basicConfig(level=logging.WARNING)
try:
    asyncio.run(main())
except KeyboardInterrupt:
    pass
