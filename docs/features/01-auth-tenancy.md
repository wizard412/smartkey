# 01. 인증·권한·멀티테넌시 (현재 구현)
| 구분 | 주소 | 로그인 화면 |
|---|---|---|
| Solution admin | 기본 도메인 | SmartKey Admin 로그인 |
| Property owner | {도메인코드}.기본 도메인 | Property Owner 로그인 |

- 세션: HttpOnly, host 전용 쿠키(8시간). 접속 도메인과 계정의 property가 다르면 차단
- Property의 식별 이름은 Property name(중복 불가, 대소문자 무시). 내부 키는 숫자 id
- 계정은 property + 이메일로 구분. 같은 이메일로 여러 property 가능하며 비밀번호는 property별로 독립
- 테스트 모드: admin@example.com / 1234 자동 입력, owner 임시 비밀번호 1234
- 배포(TEST_MODE=0): owner별 임의 임시 비밀번호, 관리자 바로 접속 차단
- 비밀번호 변경: 객실 현황 → ⚙ 환경설정
- 남은 작업: 로그인 실패 제한, 최초 로그인 시 비밀번호 변경 강제, 비밀번호 재발급
