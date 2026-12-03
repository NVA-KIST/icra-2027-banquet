# RealSense D435 — standalone model

- `d435.blend`: RealSense D435 독립 본체 모델.
- `asset_info.json`: 단위·좌표계·메시 크기·출처 해시.
- `source/`: 제조사 원본 DAE·URDF·라이선스·출처 기록.

단위는 m이며 원점은 원본 메시 전면 외곽의 중심.\
전면은 -Z, 위쪽은 +Y, 본체 가로 방향은 X.\
원본 메시 크기는 약 89.91×25.00×25.05mm.\
D435 원본의 18개 메시를 유지하고 하우징·전면·렌즈 재질을 구분.\
재질은 외형 확인용 근사이며 실측 광학 특성이 아님.\
센서 Camera 객체·광학 보정·배선·장착 브래킷·애니메이션은 포함하지 않음.

제조사 공개 메시: https://github.com/realsenseai/realsense-ros/blob/ros2-master/realsense2_description/meshes/d435.dae .\
정확한 다운로드 커밋과 파일 해시는 source/provenance.json에 기록.\
원본 라이선스는 source/LICENSE에 보관.

제작 설정은 config/cameras/camera_models.json이며 구현은 src/assets/build_camera_models.py.\
공통 실행은 python3 scripts/assets/build_asset.py --asset camera_models.\
기존 모델 덮어쓰기를 막으므로 재생성할 때는 새 경로를 지정.

외형 렌더 이미지는 outputs/cameras/realsense/d435에 저장.\
front.jpg·diag.jpg는 여러 방향을 모은 이미지이며 perspective.jpg는 단일 사선 이미지.
