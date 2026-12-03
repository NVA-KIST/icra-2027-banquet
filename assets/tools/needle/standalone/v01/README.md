# Needle standalone v01

바늘·콜릿·슬라이더·스프링·가이드·고정 프레임·로봇 체결부만 포함한 독립 자산.\
카메라 본체·카메라 브래킷·케이블·로봇·작업대는 포함하지 않음.\
화면 확인용 조명과 리뷰 카메라는 유지.

- `needle.blend`: 조립 상태와 분해도 장면 및 축 방향 압축 애니메이션.
- `needle.usdc`: 무부하 상태의 바늘툴 형상·재질이며 물리 설정 없음.
- `asset_info.json`: 출처·좌표계·동작 범위.

원점은 로봇 체결면 중심이며 단위는 m.\
바늘은 로컬 -Z 방향이며 무부하 끝점은 z=-180mm.\
1프레임은 무부하, 49~73프레임은 6mm 압축, 121프레임은 복귀.\
Needle_V01_Assembly는 조립 장면이며 Needle_V01_Exploded는 분해도.\
설계 치수·스프링 강성·로봇 체결부는 제작 검증 전의 개념 모델.

원본 제작 파일은 assets/tools/needle/with_camera/v01/needle_tool.blend.\
카메라 컬렉션과 그 하위 부품을 제거하여 단독 파일로 추출.\
반복 추출 설정은 config/tools/needle/needle_standalone.json이며 공통 내보내기 기능을 사용.\
출력은 outputs/tools/needle/standalone/v01에만 저장.\
이미 있는 Blender 출력은 덮어쓰지 않으므로 새 버전 경로를 지정해 재생성.

```bash
python3 scripts/assets/build_asset.py --export-scenes config/tools/needle/needle_standalone.json
python3 scripts/assets/render_asset_previews.py --asset assets/tools/needle/standalone/v01/needle.blend
python3 scripts/assets/render_asset_previews.py --asset assets/tools/needle/standalone/v01/needle.blend --video
```
