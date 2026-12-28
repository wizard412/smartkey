# 08. 도어록 통신 (MQTT / CoAP)

아래는 제안 규격입니다. 실제 도어록 펌웨어에 맞춰 조정해야 합니다.

## 보안
- MQTT: TLS 1.2 이상(8883), 기기별 클라이언트 인증서(mTLS)
- CoAP: DTLS(5684)
- Broker ACL: 각 기기는 `locks/{자기 deviceId}/#` 범위만 사용(cmd 구독, 나머지 발행)

## Topic
| Topic | 방향 | 내용 |
|---|---|---|
| `locks/{id}/cmd` | 서버→lock | unlock, lock, sync_time |
| `locks/{id}/result` | lock→서버 | 명령 결과 |
| `locks/{id}/status` | lock→서버 | 배터리, 잠금상태, 펌웨어 |
| `locks/{id}/event` | lock→서버 | 수동 개폐, 저배터리, 조작 감지 |

## 메시지
```json
{"cmd_id":"uuid","type":"unlock","issued_at":"2027-01-01T06:00:00Z","expires_at":"2027-01-01T06:00:10Z"}
{"cmd_id":"uuid","result":"ok","battery":82,"ts":"2027-01-01T06:00:02Z"}
```

## 규칙
- unlock은 retain 사용 금지, 만료 명령은 lock이 거부
- cmd_id 중복 실행 금지
- QoS 1
- 상시 연결, MQTT keep alive(예: 60초, 배터리 시험 후 조정), 끊기면 지수 백오프로 재접속, LWT로 끊김 알림, 상태 보고는 1시간 주기
- 기기 시계 동기화 필수

## 코드 인터페이스
```python
class LockGateway(Protocol):
    async def unlock(self, device_id: str, ttl_seconds: int = 10) -> CommandResult: ...
```

## 오프라인 PIN 요건
- 도어록: 키패드, 배터리 교체 중에도 유지되는 RTC, 비밀키 보안 저장, PIN 검증 펌웨어
- 접속할 때마다 sync_time, 허용 시계 오차 ±5분
- `cmd` 추가: `revoke_pin` (폐기 목록)

## Simulator 시나리오
정상, keep alive 끊김·재접속, 오프라인, 중복 메시지, 만료 명령, 저배터리
