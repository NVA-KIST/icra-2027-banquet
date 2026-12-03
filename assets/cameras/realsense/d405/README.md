# RealSense D405 — reusable camera asset

제조사의 realsense-ros D405 STL을 사용한 카메라 자산.\
기존의 직육면체 임시 모델을 대체하며 공식 메시의 후면 체결 구멍과 측면 Micro-B 포트 형상을 보존.\
시리얼 번호와 실물 보정값은 미확인.

- `d405.blend`: 카메라 외형·후면 체결 기준점·좌우 광학 카메라.
- `asset_info.json`: 치수·좌표계·출처·가정.
- `source/d405.stl`: 제조사가 공개한 원본 메시이며 단위는 mm.
- `source/_d405.urdf.xacro`: 공식 좌표계와 광학 원점 설명.
- `source/LICENSE`: 원본 자료의 Apache-2.0 라이선스.
- `source/provenance.json`: 다운로드 출처와 메시 해시.

모델 단위는 m.\
원점은 전면 중앙이며 +X는 영상 오른쪽, +Y는 영상 위쪽, 광학 전방은 -Z.\
후면은 z=23mm이며 후면 M3 두 구멍의 중심은 x=±10mm, y=0.\
명목 본체 크기는 42×42×23mm이며 메시의 측면 미세 돌출부는 유지.\
후면 나사는 M3×0.5이며 최대 삽입 길이는 4mm.\
렌즈 간격은 18mm.\
광학 중심은 전면에서 뒤로 3.8mm 위치하며 공식 ROS 설명의 유리면 보정값을 적용한 명목 위치.\
D405_Left와 D405_Right는 실제 보정값이 없는 이상적 핀홀 카메라.\
자체 하우징과 광학 덮개 내부를 렌더하지 않도록 센서 카메라 near clip은 5mm로 설정.

후면 체결부는 제조사 데이터시트 Figure 10-14, 인쇄 페이지 144 기준.\
출처: https://www.realsenseai.com/wp-content/uploads/2026/03/RealSense-D400-Series-Datasheet-Mar-2026.pdf.\
원본 메시 출처: https://github.com/realsenseai/realsense-ros/tree/ros2-master/realsense2_description.\
사용자 참고 자료: https://forum.digikey.com/t/the-intel-realsense-depth-camera-d405/50822.

니들 장착 모델은 assets/tools/needle/with_camera/v03의 needle_camera.blend와 workcell.blend.\
카메라 외형을 이 자산에서 가져오고 기존 광학 위치와 로봇 애니메이션을 보존.\
카메라 후면 3mm 판에 M3×6 나사를 사용하여 모델상 삽입 길이는 3mm.\
브래킷은 두 줄 지지대와 니들 고정 프레임 쪽 체결판으로 구성.\
니들 쪽 나사 구멍은 이번 설계안에 추가한 가공 가정이며 실물 검증값이 아님.\
현재 장착 모델은 USB 케이블·플러그·케이블 고정부를 제외.\
카메라 본체의 Micro-B 포트 형상은 유지하며 배선은 미표현.

제작 구현은 src/assets/build_d405.py이며 설정은 config/cameras/d405.json.\
기존 출력 파일이 있으면 재생성을 거부하므로 새 출력 경로로 설정 후 실행.\
렌더는 outputs/cameras/realsense/d405에만 저장.

```bash
python3 scripts/assets/build_asset.py --asset d405
python3 scripts/assets/render_asset_previews.py --asset assets/cameras/realsense/d405/d405.blend
```
