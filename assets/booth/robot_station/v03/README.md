# 로봇 스테이션 v03 — 관람 높이 조정

기존 v02 대비 캐비닛 상판과 로봇 받침대의 동일한 400 mm 상승\
바닥에 닿는 구조를 위로 연장한 구성, 로봇·공구·달고나의 상대 배치 유지

| 항목 | v02 | v03 |
|---|---:|---:|
| 캐비닛 상판 높이 | 453.3 mm | 853.3 mm |
| 로봇 받침대 높이 | 60 mm | 460 mm |
| 뒤 패널 높이 | 1150 mm | 1550 mm |
| 고정 ZED 기준 위치 높이 | 700 mm | 1100 mm |

- [station.blend](station.blend): Blender 장면·기존 192프레임 애니메이션
- [station.usdc](station.usdc): USD 장면·애니메이션
- station.cameras.json: 정사영 카메라 복원 정보
- textures/: USD 필수 텍스처
- [asset_info.json](asset_info.json): 실제 높이·원본 해시·제작 설정
- Standing_Visitor: 높이 1.6 m의 관람객 검토 카메라

기존 로봇·달고나 간 상대 위치의 192프레임 검증\
고정 ZED 위치도 400 mm 상승, 기존 촬영 각도와 표면 가시성 유지\
손목 카메라의 로봇 부착 관계 유지\
개념 치수와 기구학 애니메이션, 구조 강도·전도 안정성·물리 접촉 검증 미포함

미리보기와 검증: [outputs/booth/robot_station/v03](../../../../outputs/booth/robot_station/v03)\
설정: [config/booth/robot_station.json](../../../../config/booth/robot_station.json)

```bash
python3 scripts/assets/build_asset.py --asset robot_station --blender /snap/blender/current/blender
```

기존 버전 덮어쓰기 방지, 재생성 시 설정의 새 버전 경로 지정
