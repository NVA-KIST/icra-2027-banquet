# Single robot station — concept v01

사용자가 제공한 정면 개념도의 로봇 시연 한 칸을 모델링.\
로봇 1대와 낮은 받침 상판, 검은 박스형 테이블, 오른쪽 측면 버튼으로 구성.

- `station.blend`: M1013·바늘·D405·고정틀·받침 상판·박스형 테이블을 포함한 통합 장면.
- `asset_info.json`: 원본 경로·치수·좌표계·가정.

테이블의 상판·앞·뒤·왼쪽·오른쪽은 막혀 있으며 밑면은 열려 있음.\
정면은 -Y이며 오른쪽 측면은 +X.\
START·SUCCESS·FAIL·E-STOP 버튼은 +X 측면에 배치.\
버튼은 형상만 구현했으며 실제 제어 신호와 정지 기능은 미구현.

로봇 받침은 380×400×60mm.\
달고나 테이블 상판은 260×240mm이며 높이는 약 453.3mm.\
치수는 이미지 실측값이 아닌 배치 검토용 가정.\
기존 로봇과 고정틀을 함께 60mm 올려 상대 위치와 동작을 유지.\
받침 상판의 실물 체결·강성 검증은 미수행.

기본 장면은 Robot_Station.\
Station_Overview는 전체 사선 시점이며 Station_Front는 정면 시점.\
Cabinet_Right는 테이블의 오른쪽 측면과 버튼을 확인하는 시점.\
Inspection_Left와 Inspection_Right는 기존 D405 촬영 시점.\
192프레임의 상대 TCP 위치와 촬영·재촬영 프레임의 좌우 시야를 검사.\
기존 바늘·카메라 v03 원본은 수정하지 않음.

설정은 config/booth/robot_station.json에서 관리.\
테두리 띠는 전광판 핑크색이며 edge_color_srgb와 edge_emission_strength로 조절.\
구현은 src/assets/build_robot_station.py이며 기존 카메라 제작 코드의 형상 함수를 재사용.\
미리보기는 outputs/booth/robot_station/v01에만 저장.

```bash
python3 scripts/assets/build_asset.py --asset robot_station
python3 scripts/assets/render_asset_previews.py --asset assets/booth/robot_station/v01/station.blend --camera Station_Overview --output outputs/booth/robot_station/v01/overview.jpg
python3 scripts/assets/render_asset_previews.py --asset assets/booth/robot_station/v01/station.blend --camera Cabinet_Right --output outputs/booth/robot_station/v01/right_side.jpg
```

기존 버전 덮어쓰기를 막으므로 재생성에는 새 버전 경로를 지정.
