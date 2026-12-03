# Needle + camera v02 — frontal stereo inspection

손목 전체를 이동하여 바늘을 달고나 밖으로 빼고 D405의 좌·우 렌즈로 우산 면을 위에서 촬영하는 검토 장면.\
기존 v01에서 카메라를 바늘 끝으로 기울이던 배치를 평행 하향 배치로 변경.\
카메라 외형·좌우 렌즈·촬영 카메라는 같은 부모에 연결되어 로봇 손목과 함께 이동.

- `needle_camera.blend`: 니들·브래킷·D405 좌우 카메라를 포함한 조립 모델.
- `workcell.blend`: 로봇·툴·고정틀·달고나를 포함한 192프레임 촬영/작업 자세 전환.
- `asset_info.json`: 좌표계·명목 광학 설정·출처·한계.


## Blender에서 보기

workcell.blend의 Layout 화면은 왼쪽 D405_Left와 오른쪽 D405_Right를 나란히 표시.\
두 뷰포트는 같은 장면과 프레임을 사용하며 각자 Local Camera로 시점을 고정.\
Space로 재생하면 두 시점이 함께 움직임.\
이 분할 화면에서 Scene 카메라를 따라가려면 뷰포트의 Local Camera 설정을 해제.\
상단 Scene 메뉴의 `Inspection_Left`와 `Inspection_Right`에서 좌·우 시점을 선택.\
두 장면은 동일한 모델과 로봇 애니메이션을 공유하며 카메라만 다름.\
좌우 비교 시 같은 프레임 번호를 사용.\
숫자패드 0으로 카메라 시점과 외부 관찰 시점 전환.\
Space로 자세 전환 애니메이션 재생.\
독립 니들 파일에는 달고나가 없으므로 달고나 촬영 결과는 workcell.blend에서 확인.

## 한 사이클

| 프레임 | 역할 |
|---|---|
| 1~24 | 정면 촬영·패턴 확인을 위한 정지 자세 |
| 25~60 | 바늘을 올린 상태로 작업 위치 쪽 이동 |
| 61~84 | 작업 자세로 접근 |
| 85~108 | 작업 자세 유지, 실제 긁기 경로는 미구현 |
| 109~132 | 바늘 수직 후퇴 |
| 133~168 | 올린 상태로 옆으로 이동 후 촬영 높이 복귀 |
| 169~192 | 정면 재촬영을 위한 정지 자세 |

24fps 기준 8초.\
작업 자세는 명목상 달고나 윗면 위 3mm이며 실제 접촉이나 파손을 계산하지 않음.\
촬영 자세에서는 바늘이 달고나 중심에서 약 95mm 옆으로 이동.\
카메라 광학 중심은 달고나 윗면 위 약 150mm.\
로봇의 실제 관절 계층을 복원하고 수치 IK로 구한 여섯 관절 각도를 프레임별 저장.\
툴이나 로봇 베이스를 따로 떠서 움직이는 방식은 사용하지 않음.

## 좌우 카메라

`D405_Left`와 `D405_Right`는 평행한 광축과 18mm 간격을 가진 이상적인 핀홀 카메라.\
두 카메라가 한 점을 향해 모이도록 회전시키지 않음.\
명목 해상도 1280×720과 수평 84도·수직 58도 화각으로 내부 행렬 K를 계산.\
두 화각을 Blender에서 표현하기 위한 픽셀 종횡비도 asset_info.json에 기록.\
이 값은 특정 실물 D405의 캘리브레이션 결과가 아님.\
명목 사양 출처는 RealSense D400 Series Datasheet, March 2026의 PDF 64페이지 Table 3-49.\
출처: https://www.realsenseai.com/wp-content/uploads/2026/03/RealSense-D400-Series-Datasheet-Mar-2026.pdf.

현재 결과는 좌우 시야·가림·시차를 검토하는 가시광 렌더.\
실제 센서의 노이즈·왜곡·노출 차이·하드웨어 깊이 계산은 미포함.\
실물 보정값을 확보하면 명목 K와 좌우 외부 파라미터를 대체해야 함.

## 검증 범위

촬영과 재촬영 프레임에서 실제 달고나 메시 표면의 253개 검사점을 사용.\
좌우 영상 안에 검사점이 모두 들어오는지와 다른 물체가 가리지 않는지 광선 검사.\
평행 스테레오의 수직 정렬과 깊이에 따른 수평 시차 관계를 검사.\
192프레임의 로봇 평가 결과에서 TCP 오차·관절 제한·프레임간 관절 변화량을 검사.\
검증 수치는 outputs/validation/needle_inspection_v02.json에 저장.\
달고나 외곽의 고정 패드 아래까지 보인다는 의미는 아니며 전체 충돌·힘·역학 검증은 미수행.

## 수정과 재생성

위치·각도·좌우 간격·명목 화각·촬영 높이는 config/tools/needle/needle_inspection.json에서 관리.\
현재 브래킷은 설정된 위치를 지지하는 외형 개념이며 실물 각도 조절 힌지·잠금 구조는 미구현.\
Blender에서 카메라를 움직일 때는 `NCELL_D405_Envelope_Axis`를 조절해 외형과 두 시점을 함께 이동.\
장착 위치나 각도를 변경하면 촬영 자세와 가림 검증도 다시 계산해야 함.\
아래 제작 명령은 새 출력 버전을 생성하며 이미 있는 asset_dir는 덮어쓰지 않음.

```bash
python3 scripts/assets/build_asset.py --asset needle_inspection
python3 scripts/assets/render_asset_previews.py --asset assets/tools/needle/with_camera/v02/workcell.blend --stereo D405_Left D405_Right
python3 scripts/assets/render_asset_previews.py --asset assets/tools/needle/with_camera/v02/workcell.blend --video
```

미리보기와 영상은 outputs/tools/needle/with_camera/v02/에만 저장.\
상태별 이미지는 하위 폴더를 만들지 않고 파일명으로 구분.

- `inspection_left.jpg`·`inspection_right.jpg`: 촬영 자세의 좌우 원본 렌더.
- `inspection_stereo.jpg`: 같은 프레임의 좌우 비교 이미지.
- `inspection_pose.jpg`·`work_pose.jpg`: 촬영·작업 자세의 외부 관찰 이미지.
- `inspection_cycle.mp4`: 전체 로봇 자세 전환 영상.
- `d405_left_cycle.mp4`·`d405_right_cycle.mp4`: 같은 사이클의 좌우 카메라 영상.
