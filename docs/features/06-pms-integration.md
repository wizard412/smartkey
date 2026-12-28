# 06. 외부 PMS 연동

## 방식
| 방식 | 특징 | 단계 |
|---|---|---|
| iCal 가져오기 | 구현이 쉬움. 주로 예약된 날짜만 공유, 반영 지연 가능 | P1 |
| PMS API/Webhook | 상세 정보, 빠른 반영. PMS별 계약·개발 필요 | P1 |
| Airbnb 직접 API | 승인된 파트너만 가능 | 장기 검토 |

Airbnb는 엄밀히는 OTA(예약 플랫폼)입니다. 직접 API 대신 Airbnb 승인을 받은 PMS를 경유하는 방법도 있습니다.

## iCal 사용 시 보완
고객 연락처와 정확한 입·퇴실 시각이 부족할 수 있으므로, 가져온 예약에 사업자가 연락처를 입력하거나 키 링크를 복사해 예약 메시지로 전달합니다. 시각은 숙소 기본값을 적용합니다.

## 어댑터
```python
class PmsAdapter(Protocol):
    async def fetch_changes(self, since) -> list[ExternalReservation]: ...
    async def handle_webhook(self, headers, body) -> list[ExternalReservation]: ...
```

## 규칙
- `(tenant_id, source, external_id)` unique로 중복 처리 방지
- 외부 객실 ↔ 내부 객실 매핑 화면 제공, 미매핑 예약은 경고
- PMS가 원본이므로 화면에서 예약 수정 불가
- Webhook 서명 검증, 동기화 실패 시 재시도·알림
- 동기화 실패만으로 기존 키를 폐기하지 않음

## 수용 기준
외부 예약의 생성·변경·취소가 키에 반영되고, 마지막 동기화 시각이 표시된다.

## 이벤트 기반 처리
`Webhook/폴링 → 서명 검증 → 원본 저장 → Adapter 변환 → Reservation 갱신 + outbox 이벤트(한 트랜잭션) → Worker가 키 생성·변경·폐기`

- 이벤트: reservation.created / updated / cancelled
- 중복 방지(event id), 순서 역전 방지(원본 수정시각 비교), 재시도 후 실패 목록
- 대상: Airbnb, 야놀자·여기어때(채널매니저), Opera 등. 각 사의 연동 방식과 계약 조건은 확인 필요
