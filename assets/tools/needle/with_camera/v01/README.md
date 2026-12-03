# Axially compliant needle tool — concept v01

로봇 플랜지에 체결하고 바늘 축 방향의 접촉 변위를 수용하는 검토용 툴.\
이번 버전은 바늘을 축 방향으로 안내하는 두 가이드와 압축 스프링을 사용.\
우산 홈을 따라 긁는 작업을 전제로 하며 능동 타격 장치는 포함하지 않음.

- `needle_tool.blend`: 조립·분해·로봇 통합 검토 장면.
- `needle_camera.blend`: 니들·기존 D405 임시 모델의 조립·분해 장면만 포함한 독립 파일.
- `workcell.blend`: 로봇·니들·기존 D405 임시 모델·고정틀·작업대를 포함한 독립 통합 파일.
- `../../standalone/v01/needle.usdc`: 무부하 상태의 툴 형상·재질만 포함한 정적 USD.
- `asset_info.json`: 좌표계·검증값·원본 해시·미확정 사항.
- `outputs/tools/needle/with_camera/v01/tool_front.jpg`: 6방향 미리보기.
- `outputs/tools/needle/with_camera/v01/tool_diag.jpg`: 방위각을 45도 회전한 6방향 미리보기.
- `outputs/tools/needle/with_camera/v01/tool.jpg`: 조립 상태 사선 미리보기.

## 장면 선택

- `Needle_V01_Assembly`: 카메라 외형을 포함한 툴 조립 상태와 압축 애니메이션.
- `Needle_V01_Exploded`: 체결부·가이드·스프링·슬라이더와 바늘·카메라 외형의 분해도.
- `Needle_V01_Workcell`: 기존 M1013 자세에 툴을 부착하고 고정틀 v2와 작업대를 배치한 정적 장면.

Blender 상단 Scene 메뉴에서 장면 선택.\
분리 파일은 각각 조립 장면과 통합 장면의 D405 카메라 시점으로 바로 열림.\
사용자 확인에 따라 카메라는 RealSense D405로 유지.\
숫자패드 0 또는 View → Cameras → Active Camera로 카메라 시점과 외부 관찰 시점 전환.\
카메라 표시를 켜고 D405 카메라를 선택한 상태로 저장하여 외부 시점에서도 방향 확인 가능.\
보조 조명과 전체 촬영용 카메라의 뷰포트 표시는 숨겼으며 렌더 조명은 유지.\
원점은 로봇 체결면 중심이며 단위는 m.\
툴은 로컬 -Z 방향으로 뻗으며 압축 시 바늘 끝이 +Z로 이동.\
무부하 바늘 끝은 z=-180mm이고 최대 압축 상태는 z=-174mm.\
180mm 길이와 6mm 이동량은 설계 검토용 가정.

## 동작과 기준점

`NE01_Tool_Root`의 `compression_mm` 속성으로 슬라이더와 스프링을 함께 구동.\
1프레임은 무부하 상태이고 49~73프레임은 6mm 압축 상태이며 121프레임은 무부하 복귀.\
속성을 수동 조절하려면 해당 키프레임 애니메이션을 해제해야 함.\
`NE01_tool_mount`는 체결 기준점.\
`NE01_needle_tip_rest`는 무부하 기준 끝점.\
`NE01_needle_tip_actual`은 압축량을 반영한 현재 바늘 끝점.\
`NE01_camera_mount`는 임시 카메라 배치 기준이며 실측 체결 좌표가 아님.

1·49·73·121프레임에서 바늘 끝의 변위와 스프링 변형 드라이버를 검사.\
통합 장면은 기존 로봇 자세를 유지하고 명목상 달고나 윗면 위 3mm에 바늘 끝을 배치.\
통합 장면의 달고나 우산 면은 +Z를 유지.\
이번 통합 장면에는 접근·긁기 경로 애니메이션이나 IK 검증이 포함되지 않음.

## 치수와 한계

체결부 외경·구멍 배치·나사와 가이드 치수는 실측 도면에 근거하지 않은 가정.\
M1013 체결 도면 확인 전 가공용 형상으로 사용하지 않음.\
민트색 링은 초기 압축량 조절부의 외형 개념이며 나사산과 조절 기구는 미구현.\
스프링 강성·초기 압축력·재질·피로 특성은 미확정.\
스프링 형상 변형은 시각적 설명이며 힘이나 접촉 해석 결과가 아님.\
가이드 슬리브는 0~6mm 범위의 끝 위치를 표시하며 실제 공차·마찰·고정 방식은 후속 검토 대상.\
USD에는 충돌·관절·강성·감쇠 등 Isaac Sim 물리 설정이 없음.

D405는 공식 외형 치수 42×42×23mm를 적용한 배치용 대체 형상.\
렌즈 위치·브래킷 체결 구멍·카메라 내부 파라미터·시리얼 번호는 미확정.\
장면의 Inspection Camera는 가림 검토용 임시 카메라이며 센서 데이터 검증용이 아님.\
공식 치수 출처: https://www.realsenseai.com/products/stereo-depth-camera-d405/.

## D405 시점

니들 파일의 활성 카메라는 `NE01_Inspection_Camera_APPROX`.\
통합 파일의 활성 카메라는 `NCELL_Inspection_Camera_APPROX`.\
두 카메라는 기존 임시 위치·방향·투영을 유지.\
현재 배치에서는 툴 프레임이 카메라 시야의 상당 부분을 가리므로 브래킷 배치의 후속 검토 필요.\
니들 전용 파일에는 달고나와 작업대가 없으므로 해당 대상은 통합 파일에서 확인.

- `outputs/tools/needle/with_camera/v01/d405_needle_view.jpg`: 니들 전용 장면의 D405 시점.
- `outputs/tools/needle/with_camera/v01/d405_workcell_view.jpg`: 통합 장면의 D405 시점.

## 재사용과 실행

제작 코드: `src/assets/build_needle_tool_v01.py`.\
치수와 경로: `config/tools/needle/needle_tool_v01.json`.\
반복 제작 진입점: `scripts/assets/build_asset.py`.\
기존 버전 덮어쓰기를 막으므로 재생성 시 새 버전과 출력 경로 사용 필요.

```bash
python3 scripts/assets/build_asset.py --asset needle_tool_v01
python3 scripts/assets/render_asset_previews.py --asset assets/tools/needle/with_camera/v01/needle_tool.blend
python3 scripts/assets/render_asset_previews.py --asset assets/tools/needle/with_camera/v01/needle_tool.blend --video
```

첫 명령은 아직 생성되지 않은 버전을 만드는 용도.\
프로젝트 루트에서 실행.\
최종 미리보기와 동영상은 `outputs/tools/needle/with_camera/v02/`에 저장.\
전체 계획과 후속 결정 항목은 `docs/바늘툴설계.md` 참조.
