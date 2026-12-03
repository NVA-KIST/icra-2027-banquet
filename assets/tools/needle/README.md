# Needle assets

바늘 단독 모델과 카메라를 부착한 모델을 별도 계열로 관리.\
assets는 재사용 모델이며 outputs는 해당 모델에서 생성한 이미지·동영상.\
두 루트 아래의 역할·버전 경로를 동일하게 유지.

| 계열 | 버전 | 내용 |
|---|---|---|
| standalone | v01 | 바늘·스프링·고정 프레임·로봇 체결부이며 카메라·카메라 브래킷·케이블 없음 |
| with_camera | v01 | 초기 D405 임시 외형과 기울어진 시점 |
| with_camera | v02 | 정면 촬영 자세·좌우 카메라·단순 브래킷 |
| with_camera | v03 | 공식 D405 외형·후면 두 점 체결·케이블 제외 |

카메라 부착 계열의 최신 버전은 with_camera/v03.\
각 버전의 needle_camera.blend는 니들·카메라, workcell.blend는 로봇·작업대까지 포함한 통합 장면.\
with_camera/v01/needle_tool.blend는 기존 제작 원본이며 세 장면을 포함.\
D405 단독 카메라 원본은 assets/cameras/realsense/d405에서 관리.\
새 설계는 with_camera/v04처럼 버전 폴더를 추가하고 config/rendering/asset_previews.json의 출력 경로도 같은 버전에 연결.\
기존 결과를 다른 버전 결과처럼 이름만 바꾸어 사용하지 않음.
