# Three-point dalgona fixture — concept v01

달고나 면이 위(+Z)를 향하도록 달고나를 수평 배치하는 검토용 고정틀.

- `three_point_fixture.blend`: 고정틀 + 참고 달고나 + 프레젠테이션 장면
- `three_point_fixture.usdc`: 고정틀만 포함한 정적 형상·재질
- `asset_info.json`: 치수 출처와 가정, 좌표계, 한계
- `outputs/tools/fixture_v01/front.jpg`: 기본 방위각 6시점, 3열×2행
- `outputs/tools/fixture_v01/diag.jpg`: 방위각 45도 오프셋 6시점, 3열×2행
- `outputs/tools/fixture_v01/perspective.jpg`: 닫힌 상태의 사시도
- `outputs/tools/fixture_v01/open.jpg`: 열린 상태
- `outputs/tools/fixture_v01/mechanism_open.jpg`: 달고나를 숨긴 열린 기구

USD는 닫힌 상태로 저장.\
충돌·관절·물리 설정 없음.

원점: 베이스 바닥 중심.\
단위: m.\
베이스 160×160×8mm.\
기존 달고나 Ø75mm, 중앙 두께 6mm.\
달고나 중심 z=20mm, 중앙 윗면 z=23mm.\
조절 손잡이 3개는 민트색(#77D8C1) 적용.

타임라인 1프레임 = 개방, 70프레임 = 닫힘, 145프레임 = 개방.\
Fixture_Root의 jaw_open_mm 속성이 세 죠의 방사 방향 이동을 구동.\
키프레임이 있으므로 값을 직접 고정하려면 해당 애니메이션을 해제해야 함.

73개 오브젝트를 독립 부품으로 구성.\
`01_FIXTURE_ASSET`, `02_REFERENCE_DALGONA`, `03_PRESENTATION` 컬렉션으로 분리.\
원본 달고나 파일은 수정하지 않음.

이 자산은 제작 도면이나 힘 검증 결과가 아님.\
스프링 강성·프리로드·패드 재질 특성은 미확정.\
레일·접촉 구조는 후속 기구 검토 필요.\
홈의 시각적 디테일은 사진 기반이며 실제 홈 깊이로 간주하지 않음.

제작 코드: ../../../../src/assets/build_three_point_fixture_v01.py.\
렌더 코드: ../../../../scripts/assets/render_asset_previews.py.\
기존 버전 덮어쓰기를 막도록 작성했으므로 재생성 시 새 버전 경로 사용 필요.\
config의 참조 면 방향과 base_width, jaw_angles_deg를 사용.\
나머지 상세 부품 치수는 코드의 SI 단위 설계값으로 관리.

## 미리보기 생성

프로젝트 루트에서 아래 명령 한 번으로 렌더링과 JPG 조합을 실행.\
front.jpg·diag.jpg와 perspective.jpg·open.jpg·mechanism_open.jpg를 outputs/tools/fixture_v01/에만 저장.\
호스트 Python의 Pillow와 Blender 실행 파일 필요.\
기존 Blender·USD 모델은 수정하지 않음.

```bash
python3 scripts/assets/render_asset_previews.py --version v1
```

두 버전 동시 생성은 `--version all` 사용.

최종 미리보기는 outputs/tools/fixture_v01/에만 저장.\
중간 렌더 조각과 로그는 임시 처리 후 제거.

다른 .blend 자산도 공통 렌더러의 `--asset 경로`로 처리 가능.\
버전별 개폐 설정은 config/rendering/asset_previews.json에서 관리.

## 동영상 생성

전체 개폐 타임라인을 고정 사선 구도로 렌더링.\
1280×720, 24fps, H.264 MP4 형식 사용.\
최종 영상은 outputs/tools/fixture_v01/animation.mp4에 저장.

```bash
python3 scripts/assets/render_asset_previews.py --version v1 --video
```
