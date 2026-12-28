# 개발 가이드

## 1. 아키텍처
```mermaid
flowchart LR
  U[Admin / Provider / Guest 브라우저] -->|HTTPS| W[Next.js]
  W --> A[FastAPI]
  P[외부 PMS] <--> A
  A --> D[(SQLite / PostgreSQL)]
  A <-->|MQTT over TLS| B[MQTT Broker]
  B <--> L[Smart Lock]
  L -.->|CoAP over DTLS 선택| A
```

## 2. 기술 스택
| 영역 | 선택 |
|---|---|
| Web | Node.js LTS, Next.js(App Router), React, TypeScript, Tailwind CSS (TS·Tailwind는 가정) |
| API | Python, FastAPI, Pydantic, SQLAlchemy 2, Alembic |
| DB | 개발 SQLite, 운영 PostgreSQL |
| IoT | MQTT broker(Mosquitto 개발용, 운영은 EMQX 등 검토), CoAP(aiocoap) |
| 작업 | 별도 worker 프로세스: MQTT 구독, 키 만료, PMS 동기화 |

**CoAP 참고:** CoAP은 기본이 UDP라 TLS 대신 **DTLS**를 씁니다. TCP/TLS 방식(RFC 8323)도 있으나 도어록 지원 여부를 확인해야 합니다. MVP는 MQTT만 구현하고 CoAP은 어댑터로 추가합니다.

## 3. 프로젝트 구조
```
smartkey/
  apps/web/            # Next.js
    app/(admin)/  app/(provider)/  app/(guest)/
  apps/api/
    app/core/          # 설정, 보안, 테넌트 컨텍스트
    app/modules/       # auth, providers, rooms, locks, reservations, keys, pms
    app/iot/           # LockGateway 인터페이스, mqtt, coap
    app/worker/
    migrations/  tests/
  tools/lock-simulator/
  docs/
  docker-compose.yml   # api, web, broker, postgres
```

## 4. 데이터 모델
```mermaid
erDiagram
  PROPERTY_OWNER ||--o{ USER : has
  PROPERTY_OWNER ||--o{ BUILDING : has
  BUILDING ||--o{ ROOM : has
  ROOM |o--o| SMART_LOCK : maps
  ROOM ||--o{ RESERVATION : has
  RESERVATION ||--o{ MOBILE_KEY : issues
  PROPERTY_OWNER ||--o| PMS_CONNECTION : uses
  SMART_LOCK ||--o{ ACCESS_LOG : records
```

| 테이블 | 주요 필드 |
|---|---|
| property_owner | id, slug(unique), property_name, owner_name, phone, email, monthly_fee, currency, timezone, pms_mode, status |
| user | id, tenant_id(nullable), email, password_hash, role |
| building | id, tenant_id, name, floor_count |
| room | id, tenant_id, building_id, floor, number, cleaning_status |
| smart_lock | id, device_id(unique), tenant_id, room_id(unique, nullable), battery, last_seen_at, fw_version |
| reservation | id, tenant_id, room_id, guest_name, guest_contact, check_in_at, check_out_at, status, source, external_id |
| mobile_key | id, tenant_id, reservation_id, token_hash, valid_from, valid_to, revoked_at |
| pms_connection | id, tenant_id, type, config(암호화), last_synced_at |
| access_log / audit_log | tenant_id, actor, action, target, result, created_at |

## 5. 개발 규칙
- 모든 테넌트 테이블에 `tenant_id`를 두고, 저장소 계층에서 강제로 필터링한다.
- 운영 DB는 PostgreSQL Row-Level Security를 추가한다. SQLite에는 RLS가 없으므로 **테넌트 격리 테스트는 PostgreSQL에서도** 실행한다.
- 스키마 변경은 Alembic만 사용하고 DB 전용 타입은 피한다.
- 시간은 UTC, 예약 구간은 `[check_in, check_out)`.
- API는 `/api/v1`, 오류 형식은 `{code, message, detail}`.
- 비밀값은 환경변수/비밀관리 서비스에 두고 저장소에 올리지 않는다.
- 로그에 토큰, PIN, 전체 전화번호를 남기지 않는다.

## 6. 환경변수 예시
```
DATABASE_URL=sqlite:///./dev.db   # 운영: postgresql+psycopg://...
JWT_SECRET=...
BASE_DOMAIN=smartkey.localhost
MQTT_URL=mqtts://broker:8883
MQTT_CA_FILE=...  MQTT_CERT_FILE=...  MQTT_KEY_FILE=...
```

## 7. 개발 시작 (프로젝트 생성 후 기준)
```bash
docker compose up -d broker
cd apps/api && pip install -e . && alembic upgrade head && uvicorn app.main:app --reload
cd apps/web && npm install && npm run dev
python tools/lock-simulator/main.py --device-id SIM-0001
```

## 8. 테스트
- 단위: 키 유효시간 경계, 예약 중복, 상태 계산
- 통합: lock simulator로 개방·오프라인·재전송 시나리오
- 보안: 타 테넌트 ID 접근, 만료·폐기 키 사용, 토큰 추측
- 화면: 360px, 768px, 1280px

## 9. 개발 단계
| 단계 | 내용 | 완료 기준 |
|---|---|---|
| 0 | 도어록 사양 확인, 실기기 통신·배터리 시험 | 개방 방식 확정 |
| 1 | 인증, 테넌시, 사업자·객실 등록 | 도메인별 로그인 |
| 2 | 예약, 대시보드 | 예약 상태 표시 |
| 3 | Lock simulator, MQTT, 모바일키 | 예약→개방→폐기 통과 |
| 4 | 실기기 연동, 보안 점검 | 파일럿 1개 객실군 |
| 5 | iCal/PMS 연동, CoAP | 외부 예약 자동 반영 |
