# Banquet booth v02

로봇 스테이션 v03 3대와 모니터 패널형 채점대 v02를 반영한 통합 부스\
정면 왼쪽부터 우산 로봇 → 대형 세모 달고나 → 별 로봇 → 동그라미 로봇 → 채점대\
독립 LED 장식과 균등 간격 유지, 채점대 패널 폭을 반영한 오른쪽 간격 조정

- 체험 테이블: 상판 높이 75 cm · 지름 150 cm
- 의자: 좌면 높이 45 cm
- 로봇 받침대: 46 cm · 기존 대비 +40 cm
- 로봇 캐비닛: 상판 85.3 cm · 기존 대비 +40 cm
- 로봇 달고나: 하단 86.4 cm · 상단 87.0 cm
- 채점대: 상판 80 cm · 모니터 중심 155 cm · 뒤 패널 192 cm

바닥 Z=0 기준의 모델 치수, 현장 실측이나 제작 도면과 구분\
192프레임·24fps·8초의 촬영 → 접근 → 작업 위치 대기 → 후퇴 → 재촬영 애니메이션\
채점대의 우산·별·동그라미 교체는 표시용 샘플 전환, 실제 이송·점수 계산 미포함\
기구학 애니메이션, 물리 접촉·파손·실로봇 검증 미포함

- banquet.blend: Blender 통합 장면
- banquet.usdc: 메시·재질·카메라·베이크 애니메이션
- banquet_isaac.usda: Isaac Sim 조명·카메라·가시성 보완 장면
- banquet.cameras.json: 정사영 카메라 복원 정보
- textures/: USD 재질 의존 파일
- asset_info.json: 사용 자산·배치·렌더 설정

Blender와 Isaac Sim의 동시 GPU 사용 금지, Blender 완전 종료 후 Isaac Sim 실행\
결과: [outputs/booth/banquet/v02](../../../../outputs/booth/banquet/v02)
