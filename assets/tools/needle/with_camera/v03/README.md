# Needle + camera v03 — rear mount and USB cable

공식 D405 메시를 후면 M3 두 점 체결판으로 바늘툴에 연결한 버전.\
카메라 원본은 assets/cameras/realsense/d405/d405.blend.

- `needle_camera.blend`: 바늘·D405·후면 체결판·두 줄 지지대.
- `workcell.blend`: 동일 장착 구조와 로봇·달고나·고정틀을 포함한 통합 장면.
- `asset_info.json`: 버전·입출력 경로·설정과 한계.

후면 체결판은 두께 3mm이며 M3×6 나사의 모델상 삽입 길이는 3mm.\
카메라 후면 구멍은 20mm 간격이며 제조사 최대 삽입 길이는 4mm.\
니들 프레임 쪽 가공 구멍은 설계 가정.\
브래킷 강성·전체 충돌·접촉 역학은 미검증.\
카메라 광학 위치와 v02의 192프레임 촬영·작업 자세·재촬영 애니메이션을 유지.\
좌우 시점은 Inspection_Left와 Inspection_Right 장면에서 확인.

렌더 결과는 outputs/tools/needle/with_camera/v03.\
제작 설정은 config/cameras/d405.json이며 구현은 src/assets/build_d405.py.\
기존 파일을 덮어쓰지 않으므로 재생성 시 새 출력 경로 필요.

```bash
python3 scripts/assets/build_asset.py --asset d405
python3 scripts/assets/render_asset_previews.py --asset assets/tools/needle/with_camera/v03/needle_camera.blend --single
python3 scripts/assets/render_asset_previews.py --asset assets/tools/needle/with_camera/v03/workcell.blend --stereo D405_Left D405_Right
```

사용자 요청으로 USB 케이블·플러그·케이블 고정부를 제거.\
카메라 본체의 USB 포트와 후면 체결 브래킷은 유지.
