# 03. Smart lock 관리

## 등록 방식
- **수동(P0):** 객실 옆 입력란에 device ID 입력 또는 QR 스캔
- **자동(P1):** 설치 앱/화면에서 객실 선택 → lock이 등록 코드로 접속 → 자동 매핑

## 규칙
- 객실과 lock은 1:1
- 미리 발급(재고 등록)된 device ID만 매핑 가능
- 교체 시 기존 lock 해제 후 새 lock 매핑, 이력 보존, 기존 lock의 인증서 폐기(재사용 시 재발급)
- 객실 키는 객실 예약에 연결되므로 lock을 교체해도 재발급 불필요

## 상태
| 상태 | 판정 (가정) |
|---|---|
| 미등록 | 매핑 없음 |
| 연결 | MQTT 세션 유지(keep alive 정상) |
| 끊김 | keep alive 시간의 1.5배 동안 응답 없음(LWT 발행) |
| 배터리 | 정상 >20%, 경고 20% 이하 |

도어록은 keep alive로 상시 연결됩니다. 화면에는 마지막 확인 시각을 함께 표시합니다.

## API
- `POST /admin/locks` (재고 등록)
- `PUT /admin/rooms/{roomId}/lock`
- `DELETE /admin/rooms/{roomId}/lock`

## 설치 기사 QR 매칭
- 모바일 웹에서 객실 선택 → 도어록 QR(device_uid) 스캔 → 1:1 매칭 → 연결 시험
- installer 권한: 배정된 사업자의 lock 매칭만 가능 (제안)

## 알람
- 배터리 20% 이하, 또는 last_seen_at이 24시간 이상 지나면 대시보드 상단 경고 배너
- keep alive 시간 초과는 즉시 '끊김' 표시
- 24시간 이내 체크인 예정 객실이 끊기면 바로 배너 표시 (제안)

배터리 구간은 이 절이 우선한다: 20% 이하 경고.

## 현재 구현 (위 내용과 다르면 이 절이 우선)
- Admin이 객실별 ID를 직접 입력하거나 검색된 미등록 기기에서 선택. 1:1, 연결 확인(ping), 해제
- MQTT: locks/{id}/status(10초 보고, LWT), cmd, result. 35초 무보고 시 끊김
- 경고: 배터리 20% 이하, 24시간 이상 통신 없음
- 개발용 broker(tools/dev_broker.py, 평문·인증 없음)와 시뮬레이터(tools/lock_simulator.py)
- 미구현: 기기 재고 관리, QR 스캔, 기기별 인증서·ACL, 원격 개방 화면, 오프라인 PIN
