# SmartKey 1단계

```bash
# API (터미널 1)
cd apps/api
python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
ADMIN_EMAIL=admin@example.com ADMIN_PASSWORD='8자 이상으로 변경' JWT_SECRET='긴 임의 문자열' uvicorn main:app --reload
# 테스트: python test_api.py

# Web (터미널 2)
cd apps/web && npm install && npm run dev
```
Windows PowerShell은 `$env:ADMIN_EMAIL="..."` 처럼 환경변수를 먼저 설정합니다.

- 관리자: http://localhost:3000
- Property owner: http://{도메인코드}.localhost:3000 (등록 완료 화면에 표시, Chrome 권장)

## 1단계 범위
로그인, 테넌트 분리, owner 대시보드·등록·수정, 객실 구성.
## 아직 없는 것
스마트락, 예약, 모바일키, 초대 메일(초기 비밀번호 화면 표시로 대체), 비밀번호 변경, 로그인 횟수 제한, DB 마이그레이션(Alembic).
운영 전에는 COOKIE_SECURE=1, HTTPS, PostgreSQL(DATABASE_URL, psycopg 설치) 필요.

## 테스트 모드 (기본값)
- 관리자: admin@example.com / 1234 (API 시작 때마다 이 값으로 맞춤)
- Property owner 임시 비밀번호: 1234 (로그인 후 변경)
- 운영 전: API는 TEST_MODE=0, 웹은 NEXT_PUBLIC_TEST_MODE=0, OWNER_TEMP_PASSWORD 방식 교체

## 계정 안내 발송
API 환경변수: OWNER_URL_TEMPLATE(예: https://{slug}.yourdomain.com), SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM, SMS_WEBHOOK_URL, SMS_WEBHOOK_AUTH
- SMS_WEBHOOK_URL은 {"to","text"}를 받는 형식. 문자 업체 API에 맞춰 notify.py 수정 필요
- 설정이 없으면 발송하지 않고 로그에 '모의'로 기록

## 배포 시
API TEST_MODE=0 → 관리자 바로 접속 API 차단, owner별 임의 임시 비밀번호. 웹은 NEXT_PUBLIC_TEST_MODE=0으로 빌드.

## 이전 DB를 쓰는 경우
API를 끈 뒤 apps/api에서 `python migrate.py` (자동 백업)

## 스마트락 시험 (터미널 4개: broker, API, 웹, 시뮬레이터)
1. `python tools/dev_broker.py` (API 라이브러리 설치 후, smartkey 폴더에서)
2. API와 웹 실행
3. `python tools/lock_simulator.py SL-0001 SL-0002` (경고 시험: `--battery 15`)
4. Admin → 스마트락 등록에서 ID 선택 → 연결 확인
