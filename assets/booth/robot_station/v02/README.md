# Single robot station with rear ZED — concept v02

기존 로봇 시연 한 칸 뒤에 가벽과 ZED 2i 장착 구조를 추가한 검토용 장면.

- `station.blend`: 로봇·테이블·가벽·ZED 2i 및 좌우 카메라 시점.
- `asset_info.json`: 치수·원본·카메라 가정·시야 검사 요약.

정면은 -Y이며 가벽은 +Y 뒤쪽에 위치.\
가벽은 폭 1450mm·높이 1150mm·패널 두께 18mm의 가정 치수.\
하부 받침·외곽 프레임·벽 체결판·짧은 지지 암·각도 조절 축·카메라 받침을 구성.\
분홍색 띠와 오른쪽 측면 버튼을 유지.\
장착 부품은 개념 형상이며 실물 체결·전도·강성 검증은 미수행.

ZED 전면 중심은 x=1.10m, y=0.40m, z=0.70m.\
달고나 중심을 향해 약 27도 아래로 기울여 비스듬히 관찰.\
ZED_Mount_PanTilt 객체의 회전을 바꾸면 본체·받침·좌우 광학 시점이 함께 회전.\
회전 축은 카메라 받침 위치에 있으며 높이 이동 시 벽 지지 암 위치도 함께 재설계 필요.\
설정 파일에서 camera_face_position_m과 target_offset_from_fixture_m을 변경하면 제작 시 방향을 다시 계산.

- Robot_Station: 전체 장면이며 기본 카메라는 Station_Overview.
- ZED_Left_View: ZED 왼쪽 카메라 시점.
- ZED_Right_View: ZED 오른쪽 카메라 시점.
- Inspection_Left·Inspection_Right: 기존 손목 D405 시점.

ZED 좌우는 120mm 간격의 평행 투영축을 사용.\
2208×1242 영상에서 fx=fy=1065px인 이상적 핀홀 시야를 가정.\
기존 로컬 2K 보정 파일의 초점거리 크기를 참고했으며 특정 실물 시리얼의 보정 결과를 적용한 것은 아님.\
렌즈 왜곡·정류·노이즈·스테레오 깊이 계산은 구현하지 않음.\
제조사 참고: https://www.stereolabs.com/store/products/zed-2i .

192프레임 전체에서 달고나 상면의 221개 검사점을 좌우 카메라로 검사.\
촬영 자세의 검사점은 모두 보이며 전체 동작의 최저 가시율은 217/221, 약 98.2%.\
잔여 가림은 바늘 샤프트와 끝부분에 의해 발생.\
검사점은 시야 안에 모두 포함되며 이는 형상 가림 검사 결과.\
달고나 영상 크기는 원본 2K에서 약 157×69px이므로 미세 균열 판정 성능을 검증한 결과가 아님.

타임라인은 1–192프레임이며 24fps 기준 8초.\
1프레임은 촬영 자세이며 84프레임은 작업 자세.\
기존 동작은 촬영·접근·작업 자세 유지·후퇴·재촬영이며 실제 홈 긁기·파손은 구현되지 않음.\
작업 자세의 바늘 끝은 원본처럼 표면에서 3mm 떨어져 있음.

렌더 결과는 outputs/booth/robot_station/v02에만 저장.\
overview.jpg는 가벽을 포함한 전체 모습.\
zed_left.jpg·zed_right.jpg·zed_stereo.jpg는 촬영 자세의 좌우 시야.\
zed_work.jpg는 84프레임 작업 자세의 왼쪽 시야.\
zed_work_detail.jpg는 같은 시야의 부분 영역이며 광학 줌이나 추가 정보 복원이 아님.\
zed_left_animation.mp4는 동일 시야의 1280×720 진행 영상.

기존 v01 및 카메라 단독 자산은 그대로 유지.\
제작은 src/assets/build_robot_station.py와 config/booth/robot_station.json에서 관리.\
검증 기록은 outputs/validation/robot_station_v02.json.

```bash
python3 scripts/assets/build_asset.py --asset robot_station
python3 scripts/assets/render_asset_previews.py --asset assets/booth/robot_station/v02/station.blend --scene ZED_Left_View --stereo ZED_Left ZED_Right
python3 scripts/assets/render_asset_previews.py --asset assets/booth/robot_station/v02/station.blend --scene ZED_Left_View --camera ZED_Left --frame 84 --output outputs/booth/robot_station/v02/zed_work.jpg
python3 scripts/assets/render_asset_previews.py --asset assets/booth/robot_station/v02/station.blend --scene ZED_Left_View --camera ZED_Left --video
```

기존 자산 경로를 덮어쓰지 않으므로 재생성에는 새 버전 경로를 지정.
