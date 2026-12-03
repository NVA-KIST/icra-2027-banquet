# 3점 고정틀 v2 — 단일 손잡이 연동

우산 면을 위(+Z)로 향하게 놓고, 하나의 손잡이로 세 패드를 동시에 여는 검토용 기구.\
손잡이는 링 둘레 방향으로 당기는 방식.

- `three_point_fixture.blend`: 편집 가능한 Blender 장면, 개폐 애니메이션, 참고 달고나
- `three_point_fixture.usdc`: 닫힌 상태의 고정틀 형상·재질
- `asset_info.json`: 단위·치수·좌표계·구속식·제한
- `outputs/tools/fixture_v02/front.jpg`: 기본 방위각 6시점, 3열×2행, 1440×960
- `outputs/tools/fixture_v02/diag.jpg`: 방위각 45도 오프셋 6시점, 3열×2행, 1440×960
- `outputs/tools/fixture_v02/perspective.jpg`: 닫힌 상태의 사시도
- `outputs/tools/fixture_v02/open.jpg`: 손잡이·링·세 패드가 연동하여 열린 상태
- `outputs/tools/fixture_v02/mechanism_open.jpg`: 참고 달고나를 숨긴 열린 기구

USD에는 참고 달고나·조명·카메라 제외.\
충돌·관절·PhysX 설정 없음.

## 조작

타임라인 1프레임 = 닫힘, 45~90프레임 = 열림, 135~165프레임 = 닫힘.\
재생하면 손잡이와 회전 링이 돌며 세 접촉 패드가 동시에 방사 방향으로 이동.\
단일 제어값은 `V02_Fixture_Root`의 `open_fraction`(0~1).\
수동 값을 유지하려면 키프레임을 수정하거나 해당 액션 해제 필요.\
손잡이 오브젝트를 직접 이동시키는 대신 이 속성을 조작.\
단일 손잡이는 민트색(#77D8C1) 적용.

## 구조

고정 링 → 방사형 슬롯을 가진 안내 브리지 3개 → 직선 이동 죠 3개로 구성.\
회전 링의 곡선 슬롯 3개에 죠의 핀이 들어가는 구조.\
손잡이와 회전 링은 일체로 회전.

링 회전: 22도.\
각 죠 이동: 6mm.\
닫힘 시 패드 안쪽 반지름 37.5mm, 열림 시 43.5mm.\
캠 슬롯: `r = 46 + 6u [mm]`, `φ = 죠 기준각 − 22u [deg]`.\
고정 링 외경 132mm, 두께 3mm.\
회전 링 외경 124mm.\
기존 달고나 Ø75mm, 중앙 두께 6mm.\
중심 z=14mm, 뒷면 받침 z=11mm, 중앙 윗면 z=17mm.\
원형 링과 복귀 스프링 1개를 사용한 시각적 개념.

## 검증과 한계

8개 애니메이션 위치에서 세 패드의 동일 이동 확인.\
각 핀 중심과 반지름 방향 4개 표본점이 캠 슬롯을 통과하는지 확인.\
캠 메시 닫힌 위상 확인.\
우산 면 위 방향 및 받침 높이 확인.

이는 기하·연동 검증이며 실제 힘·접촉 검증이 아님.\
강성·프리로드·마찰·제작 공차·핀의 축방향 유지·실물 스토퍼는 후속 설계 필요.\
모든 고정틀 치수는 가정값이며 기존 달고나 치수만 기존 모델에서 사용.\
스프링은 애니메이션용 형상이며 실제 복귀 동역학 미구현.

제작 코드: ../../../../src/assets/build_three_point_fixture_v02.py.\
렌더 코드: ../../../../scripts/assets/render_asset_previews.py.\
새 버전 생성 시 제작 코드의 출력 버전 경로 변경 필요.\
기존 버전 덮어쓰기 방지 적용.

## 미리보기 생성

프로젝트 루트에서 아래 명령 한 번으로 렌더링과 JPG 조합을 실행.\
front.jpg·diag.jpg와 perspective.jpg·open.jpg·mechanism_open.jpg를 outputs/tools/fixture_v02/에만 저장.\
호스트 Python의 Pillow와 Blender 실행 파일 필요.\
기존 Blender·USD 모델은 수정하지 않음.

```bash
python3 scripts/assets/render_asset_previews.py --version v2
```

두 버전 동시 생성은 `--version all` 사용.

최종 미리보기는 outputs/tools/fixture_v02/에만 저장.\
중간 렌더 조각과 로그는 임시 처리 후 제거.

다른 .blend 자산도 공통 렌더러의 `--asset 경로`로 처리 가능.\
버전별 개폐 설정은 config/rendering/asset_previews.json에서 관리.

## 동영상 생성

전체 개폐 타임라인을 고정 사선 구도로 렌더링.\
1280×720, 24fps, H.264 MP4 형식 사용.\
최종 영상은 outputs/tools/fixture_v02/animation.mp4에 저장.

```bash
python3 scripts/assets/render_asset_previews.py --version v2 --video
```
