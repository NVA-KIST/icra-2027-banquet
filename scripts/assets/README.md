# 공통 자산 미리보기

반복 렌더링은 render_asset_previews.py 하나로 처리.\
입력 형식은 .blend이며 다른 형식은 먼저 Blender 자산으로 준비.\
Blender·호스트 Python Pillow 필요.\
실행 위치는 icra-2027-banquet 프로젝트 루트.

```bash
python3 scripts/assets/render_asset_previews.py --asset assets/tools/fixtures/three_point_fixture_v02/three_point_fixture.blend
```

새 자산은 카메라·조명이 없어도 자동으로 구성.\
렌더링 가능한 물체의 범위에 맞춰 시점별로 구도를 계산.\
Z-up 좌표계 기준으로 front.jpg·diag.jpg·perspective.jpg 생성.\
front·diag는 6시점의 3열×2행 배열.

등록된 자산은 config/rendering/asset_previews.json의 output_dir에만 저장.\
미등록 assets 모델은 outputs 아래 자산 상대 폴더에 저장하며 같은 폴더에 .blend가 여러 개면 파일명으로 구분.\
outputs 내부 모델은 해당 실행 폴더에 미리보기를 바로 저장.\
프로젝트 외부 모델에는 --output을 명시.\
--output으로 저장 위치를 바꿀 수 있지만 프로젝트 내부 경로는 outputs 아래여야 함.\
assets 옆 images/·videos/ 생성과 outputs에 대한 중복 복사 기능은 사용하지 않음.\
임시 렌더·로그는 작업 후 제거.\
원본 모델 파일은 수정하지 않음.

## 선택 설정

- `--scene 이름`: .blend의 특정 장면 선택
- `--collection 이름`: 특정 컬렉션과 하위 객체만 렌더링
- `--exclude 객체이름`: 바닥 등 제외할 객체 지정, 여러 번 사용 가능
- `--frame 숫자`: 기본 렌더 프레임 지정
- `--output 경로`: 최종 저장 폴더 또는 단일 JPG·동영상 MP4 파일 경로 지정
- `--blender 경로`: Blender 실행 파일 지정
- `--single`: 6시점 배열을 생략하고 perspective.jpg만 생성
- `--camera 객체명`: 기존 카메라의 위치·방향·투영과 장면 해상도를 유지해 camera_view.jpg 생성
- `--stereo LEFT RIGHT`: 같은 프레임의 좌우 카메라 이미지와 비교 이미지를 한 출력 폴더에 생성

바닥이나 주변 환경도 메시이면 기본 촬영 범위에 포함.\
자산만 찍으려면 --collection 또는 --exclude 사용.\
다중 장면 파일의 기본 대상은 파일의 활성 장면.

## 기존 고정틀

```bash
python3 scripts/assets/render_asset_previews.py --version all
```

--version v1 또는 v2로 개별 실행 가능.\
config/rendering/asset_previews.json에는 장면·닫힘/열림 프레임·제외 대상·단일 결과 경로 output_dir 지정.\
aliases는 같은 자산을 표현하는 다른 .blend 경로이며 같은 결과 폴더를 사용.\
output_names는 장면별 결과 파일명을 지정하며 통합 장면은 workcell.jpg 등으로 구분.\
등록된 .blend를 --asset으로 지정해도 해당 설정 자동 적용.\
opened가 설정된 경우 open.jpg를 추가 생성.\
mechanism_hide가 함께 있으면 해당 객체를 숨긴 mechanism_open.jpg 추가 생성.\
새 .blend 자산의 기본 렌더링에는 설정 등록 불필요.

## 동영상

```bash
python3 scripts/assets/render_asset_previews.py --version all --video
```

--video는 장면의 전체 타임라인을 1280×720·24fps H.264 MP4로 렌더링.\
영상 전체의 물체 범위를 기준으로 카메라를 고정해 개폐 중 구도 변화 방지.\
고정틀 영상은 outputs/tools/fixture_v01·v02/animation.mp4에 저장.\
일반 .blend도 이미지와 동일한 outputs 경로에 animation.mp4로 저장.\
--output으로 다른 저장 폴더 지정 가능.\
이미지 생성과 동영상 생성은 별도 실행 옵션이며 원본 모델 파일은 수정하지 않음.

## 자산 제작

`build_asset.py`는 `src/assets/build_<자산명>.py`를 별도의 Blender 프로세스에서 실행.\
새 자산마다 실행 스크립트를 추가하지 않고 같은 진입점 사용.\
기존 출력의 덮어쓰기 방지는 각 제작 구현에서 담당.

```bash
python3 scripts/assets/build_asset.py --asset needle_tool_v01
```

바늘툴 치수·경로·가정은 `config/tools/needle/needle_tool_v01.json`에서 관리.\
제작 후 렌더링은 기존 `render_asset_previews.py --asset ...` 사용.\
`--version all`은 기존 고정틀 v1·v2를 대상으로 유지.

`--camera`는 자동 사선 구도 대신 지정한 카메라의 시점을 사용하며 --video와 함께 사용 가능.\
조명은 기존 공통 미리보기 조명을 사용하므로 실제 센서의 광도·노이즈를 재현한 데이터가 아님.\
정확한 센서 시뮬레이션에는 별도 보정값과 렌더 설정 검토 필요.

```bash
python3 scripts/assets/render_asset_previews.py --asset assets/tools/needle/with_camera/v01/needle_tool.blend --scene Needle_V01_Exploded --single --output outputs/tools/needle/with_camera/v01/exploded.jpg
python3 scripts/assets/render_asset_previews.py --asset assets/tools/needle/with_camera/v01/needle_tool.blend --scene Needle_V01_Workcell --collection NE01_CONTACT_REVIEW --single --output outputs/tools/needle/with_camera/v01/contact.jpg
```

한 장짜리 상태별 결과는 하위 폴더 대신 compressed.jpg·contact.jpg·exploded.jpg·workcell.jpg처럼 파일명으로 구분.

## 장면별 파일 분리

```bash
python3 scripts/assets/build_asset.py --export-scenes config/tools/needle/needle_scene_exports.json
```

설정에 지정한 장면만 포함하는 독립 Blender 파일 생성.\
각 파일은 지정한 활성 장면으로 열리며 원본은 수정하지 않음.\
이미 존재하는 출력 경로는 덮어쓰지 않으므로 재실행 시 새 출력 경로 지정 필요.\
분리 구현은 `src/assets/export_blender_scenes.py`에서 공통 관리.

장면 분리 설정의 `active_camera`로 기본 카메라 지정.\
`open_in_camera_view`를 true로 설정하면 파일을 열 때 해당 카메라 시점 표시.\
`show_camera_helpers`를 true로 설정하면 외부 시점에서 카메라 방향 표시.\
이 설정은 카메라의 광학 위치나 투영을 변경하지 않음.

## 손목 스테레오와 촬영 자세

```bash
python3 scripts/assets/build_asset.py --asset needle_inspection
python3 scripts/assets/render_asset_previews.py --asset assets/tools/needle/with_camera/v02/workcell.blend --stereo D405_Left D405_Right
python3 scripts/assets/render_asset_previews.py --asset assets/tools/needle/with_camera/v02/workcell.blend --camera D405_Left --video --output outputs/tools/needle/with_camera/v02/d405_left_cycle.mp4
```

반복 제작 구현은 src/assets/build_needle_inspection.py, 배치·광학·동작 설정은 config/tools/needle/needle_inspection.json에서 관리.\
--stereo는 동시 프레임의 정지 영상 2개와 좌우 비교 JPG를 생성.\
좌우 동영상은 각 --camera를 지정해 같은 타임라인으로 생성.\
카메라 영상은 원본 장면의 투영과 해상도를 유지하며 외부 관찰 영상은 자동 구도 1280×720 사용.\
모든 동영상은 24fps이며 한 장짜리 결과와 마찬가지로 상태별 하위 폴더를 만들 필요 없음.

## D405와 후면 체결 브래킷

공식 D405 메시를 별도 카메라 자산으로 만들고 니들·통합 장면에 체결.\
구현은 src/assets/build_d405.py, 경로·치수·케이블 경로는 config/cameras/d405.json.\
이미 있는 출력은 덮어쓰지 않으므로 재생성에는 새 출력 경로 필요.

```bash
python3 scripts/assets/build_asset.py --asset d405
python3 scripts/assets/render_asset_previews.py --asset assets/tools/needle/with_camera/v03/needle_camera.blend --camera Mount_Rear_View --output outputs/tools/needle/with_camera/v03/mount_rear.jpg
```

## 바늘 단독 추출과 버전 관리

config/tools/needle/needle_standalone.json에서 카메라 컬렉션과 그 자손을 제외하여 바늘 단독 파일을 생성.\
공통 내보내기의 exclude_collections 옵션을 사용하며 별도 일회성 실행 파일은 추가하지 않음.\
standalone과 with_camera는 assets 및 outputs 아래에서 같은 버전 구조를 사용.

```bash
python3 scripts/assets/build_asset.py --export-scenes config/tools/needle/needle_standalone.json
python3 scripts/assets/render_asset_previews.py --asset assets/tools/needle/standalone/v01/needle.blend
```

## 전체 장면과 카메라 영상 합성

--compose-videos는 같은 프레임 수와 fps를 가진 기존 MP4 두 개를 좌우로 합성.\
각 시야를 자르지 않고 1280×720 패널에 맞추고 상단 40px에 이름을 표시.\
출력은 2560×760 H.264이며 불일치하는 프레임 수나 fps는 오류로 처리.\
기존 영상 렌더와 합성 모두 같은 스크립트를 사용.\
프로필의 camera_video_names는 카메라별 기본 영상 파일명을 지정해 전체 영상과의 덮어쓰기를 방지.

```bash
python3 scripts/assets/render_asset_previews.py --asset assets/tools/needle/with_camera/v03/workcell.blend --video
python3 scripts/assets/render_asset_previews.py --asset assets/tools/needle/with_camera/v03/workcell.blend --camera D405_Left --video
python3 scripts/assets/render_asset_previews.py --asset assets/tools/needle/with_camera/v03/workcell.blend --camera D405_Right --video
python3 scripts/assets/render_asset_previews.py --compose-videos outputs/tools/needle/with_camera/v03/workcell_animation.mp4 outputs/tools/needle/with_camera/v03/d405_left_animation.mp4 --labels WORKCELL "D405 LEFT" --output outputs/tools/needle/with_camera/v03/workcell_with_left.mp4
python3 scripts/assets/render_asset_previews.py --compose-videos outputs/tools/needle/with_camera/v03/workcell_animation.mp4 outputs/tools/needle/with_camera/v03/d405_right_animation.mp4 --labels WORKCELL "D405 RIGHT" --output outputs/tools/needle/with_camera/v03/workcell_with_right.mp4
```

## 로봇 시연 한 칸

config/booth/robot_station.json에서 낮은 로봇 받침·5면 테이블·오른쪽 측면 버튼을 설정.\
구현은 src/assets/build_robot_station.py이며 기존 공통 실행기를 사용.

```bash
python3 scripts/assets/build_asset.py --asset robot_station
python3 scripts/assets/render_asset_previews.py --asset assets/booth/robot_station/v01/station.blend --camera Station_Overview --output outputs/booth/robot_station/v01/overview.jpg
```

## 독립 카메라 외형 모델

config/cameras/camera_models.json에서 ZED 2i·D435 원본과 출력 경로를 관리.\
src/assets/build_camera_models.py는 본체 모델만 만들며 센서 설정이나 장면 통합은 수행하지 않음.

```bash
python3 scripts/assets/build_asset.py --asset camera_models
```

카메라 외형의 미리보기 방향은 config/rendering/asset_previews.json의 preview_front_axis·preview_up_axis로 지정.\
ZED 2i와 D435는 -Z 전면·+Y 위쪽을 기준으로 렌더하며 모델 파일은 수정하지 않음.

```bash
python3 scripts/assets/render_asset_previews.py --asset assets/cameras/zed/zed2i/zed2i.blend
python3 scripts/assets/render_asset_previews.py --asset assets/cameras/realsense/d435/d435.blend
```

## 가벽 ZED 시야와 부분 영역 렌더

robot_station의 backdrop 설정으로 가벽·장착 구조·ZED 좌우 시점을 구성.\
카메라 영상은 해당 ZED Scene을 함께 지정하여 16:9 광학 시야를 유지.\
--crop은 왼쪽 아래를 원점으로 하는 정규화된 이미지 영역을 렌더하며 카메라 위치나 렌즈를 바꾸지 않음.\
video_resolution은 원래 종횡비를 유지하는 동영상 출력 크기를 지정.

```bash
python3 scripts/assets/render_asset_previews.py --asset assets/booth/robot_station/v02/station.blend --scene ZED_Left_View --camera ZED_Left --frame 84 --crop .40 .30 .72 .70 --output outputs/booth/robot_station/v02/zed_work_detail.jpg
```
