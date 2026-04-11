# StockPilot Roadmap

> Phase 완료 시 체크하고, 주요 결정사항이나 변경이 있으면 메모합니다.

## Phases

- [x] **Phase 0**: 프로젝트 스켈레톤 (Backend + Frontend + Docker + Agents)
- [ ] **Phase 1**: 데이터 수집 파이프라인 구현 — **현재**
- [ ] **Phase 2**: 인증 + 종목 대시보드
- [ ] **Phase 3**: 워치리스트 + 실시간 시세
- [ ] **Phase 4**: Agent 오케스트레이션 구현
- [ ] **Phase 5**: AI 리포트 생성/조회
- [ ] **Phase 6**: AI 채팅
- [ ] **Phase 7**: 폴리시 (i18n, 다크모드, 성능 최적화)
- [ ] **Phase 8**: 배포

## Phase Notes

### Phase 0 (완료)
- 전체 스켈레톤 구성 완료
- QA 결과 CRITICAL 이슈 4건 발견 → Phase 2 진입 전 해결 필요 (ISSUES.md 참조)

### Phase 1 (진행 중)
- 브랜치: `feature/phase1-completion`
- DART, 뉴스, 시세, 증권사 리포트 수집 파이프라인 코드 존재
- DB에 실제 데이터 없음 (시드 스크립트 미실행 상태)
