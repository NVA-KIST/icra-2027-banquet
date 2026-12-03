# 채점대 v02 — 패널 부착형 모니터

참고 이미지의 독립형 뒤 패널과 모니터 배치를 반영한 채점대 자산\
모니터 다리·탁상 받침대 없이 뒤 패널의 숨김 브래킷에 부착한 구성

- [scoring_zone.blend](scoring_zone.blend): Blender 장면
- [scoring_zone.usdc](scoring_zone.usdc): USD 장면
- scoring_zone.cameras.json: 정사영 카메라 복원 정보
- textures/: USD 필수 텍스처
- [asset_info.json](asset_info.json): 치수·원본·제작 설정

| 항목 | 치수 |
|---|---:|
| 기존 채점 캐비닛 상판 | 800 mm |
| 촬영 덮개 상단 | 1300 mm |
| 뒤 패널 높이·폭 | 1920 × 660 mm |
| 모니터 중심 높이 | 1550 mm |
| 모니터 폭·높이·두께 | 590 × 340 × 45 mm |

기존 D435 후보 카메라·링 조명·트레이·RFID 배치 유지\
화면의 READY는 시각적 상태 예시, 실제 채점·RFID 연결 미구현\
단위 m·정면 -Y·위쪽 +Z, 제작 도면이나 구조 강도 검증과 구분

미리보기: [outputs/booth/scoring_zone/v02](../../../../outputs/booth/scoring_zone/v02)\
설정: [config/booth/scoring_zone.json](../../../../config/booth/scoring_zone.json)

```bash
python3 scripts/assets/build_asset.py --asset scoring_zone --blender /snap/blender/current/blender
```

기존 버전 덮어쓰기 방지, 재생성 시 설정의 새 버전 경로 지정
