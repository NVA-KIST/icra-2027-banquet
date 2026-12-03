"""달고나 홈을 따라 움직이는 M1013 애니메이션을 생성한다.

실행 환경: Blender 5.3의 Python (bpy, numpy 필요).
입력 장면: doosan_m1013_dalgona.blend — 관절 키프레임이 없는 원본.

처리 순서:
    픽셀 경로 → 3D 표면 경로 → 역기구학 → 키프레임 → 검증 및 저장

홈은 텍스처를 보고 수동으로 지정한 근사 경로다.
바늘은 표면 위를 이동하며, 접촉·파손·충돌 회피는 시뮬레이션하지 않는다.
"""

import json
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


# ── 사용자 설정: 길이는 미터, 내부 관절 계산은 라디안 ────────────────
OUTPUT_DIR = Path(__file__).resolve().parent
FRAME_COUNT = 361
FPS = 30
SURFACE_CLEARANCE_M = 0.002

# groove_reference.png는 중심이 달고나 원점인 수직 정사영 이미지다.
REFERENCE_SIZE_PX = 600
REFERENCE_WIDTH_M = 0.09
CURVE_SAMPLES_PER_SEGMENT = 16

IK_MAX_ITERATIONS = 60
IK_POSITION_TOLERANCE_M = 1e-7
IK_ORIENTATION_TOLERANCE = 1e-6
IK_DAMPING_SQUARED = 1e-8
IK_MAX_STEP_RAD = 0.08
VALIDATION_TOLERANCE_M = 0.00005
IK_WEIGHTS = np.diag([1, 1, 1, 0.2, 0.2, 0.2])
JOINT_LOWER_LIMITS_RAD = np.array(
    [-2 * math.pi, -2 * math.pi, -2.7925, -2 * math.pi, -2 * math.pi, -2 * math.pi]
)
JOINT_UPPER_LIMITS_RAD = -JOINT_LOWER_LIMITS_RAD

# 이미지 좌표: 왼쪽 위가 원점, 오른쪽이 +u, 아래쪽이 +v.
GROOVE_ANCHORS_PX = np.array(
    [
        (270, 445), (249, 452), (219, 436), (190, 416), (168, 388),
        (155, 359), (151, 323), (148, 301), (140, 280), (155, 260),
        (171, 234), (185, 207), (207, 184), (235, 168), (266, 154),
        (295, 145), (311, 158), (307, 174), (299, 194), (303, 215),
        (309, 236), (301, 251), (295, 269), (301, 286), (328, 298),
        (357, 302), (388, 306), (418, 307), (432, 297), (431, 285),
        (418, 278), (405, 280), (394, 270), (394, 258), (403, 250),
        (422, 251), (437, 259), (447, 275), (452, 296), (448, 314),
        (436, 327), (419, 332), (394, 329), (367, 323), (339, 318),
        (314, 315), (300, 318), (290, 329), (285, 347), (287, 368),
        (279, 387), (269, 402), (270, 421),
    ],
    dtype=float,
) 


# ── 1. 경로 생성: 픽셀 → 달고나 표면의 월드 좌표 ───────────────────
def sample_pixel_path(anchors, sample_count):
    """닫힌 Catmull-Rom 곡선을 만든 뒤, 2D 호 길이 기준으로 균등 샘플링한다."""
    dense_points = []
    for index in range(len(anchors)):
        p0, p1, p2, p3 = [
            anchors[j % len(anchors)]
            for j in (index - 1, index, index + 1, index + 2)
        ]
        for t in np.linspace(0, 1, CURVE_SAMPLES_PER_SEGMENT, endpoint=False):
            point = 0.5 * (
                2 * p1
                + (-p0 + p2) * t
                + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t**2
                + (-p0 + 3 * p1 - 3 * p2 + p3) * t**3
            )
            dense_points.append(point)

    # 끝점을 시작점과 일치시켜 한 바퀴를 닫는다.
    dense_points = np.array(dense_points + [dense_points[0]])
    segment_lengths = np.linalg.norm(np.diff(dense_points, axis=0), axis=1)
    cumulative_lengths = np.r_[0, np.cumsum(segment_lengths)]
    sample_distances = np.linspace(0, cumulative_lengths[-1], sample_count)
    pixels = np.stack(
        [
            np.interp(sample_distances, cumulative_lengths, dense_points[:, axis])
            for axis in range(2)
        ],
        axis=1,
    )
    path_length_m = cumulative_lengths[-1] * REFERENCE_WIDTH_M / REFERENCE_SIZE_PX
    return pixels, float(path_length_m)
    # 점을 부드러운 곡선으로 연결 > 경로를 따라서 일정한 간격(평면상의 거리 기준)으로 361개의 점을 뽑음 

def pixels_to_xy_offsets(pixels):
    """픽셀을 달고나 원점 기준 XY 거리(m)로 바꾼다. 이미지의 Y축은 뒤집는다."""
    half_size = REFERENCE_SIZE_PX / 2
    meters_per_pixel = REFERENCE_WIDTH_M / REFERENCE_SIZE_PX
    return np.stack(
        [
            (pixels[:, 0] - half_size) * meters_per_pixel,
            (half_size - pixels[:, 1]) * meters_per_pixel,
        ],
        axis=1,
    )
# 정사영 이미지의 픽셀 크기 -- 실제 달고나 표면의 mm 길이 이용해서 환산

def project_path_to_surface(candy, xy_offsets):
    """위에서 광선을 쏴 표면 높이를 구하고, Z 방향 여유를 더해 TCP 경로를 만든다."""
    
    # 달고나의 모든 꼭짓점을 월드 좌표로 변환
    vertices_world = [candy.matrix_world @ vertex.co for vertex in candy.data.vertices] # belnder 장면 기준 좌표

    polygons = [list(polygon.vertices) for polygon in candy.data.polygons]
    surface_tree = BVHTree.FromPolygons(vertices_world, polygons)  # 표면과 광선의 표차점을 빠르게 찾기 위한 구조
    center = np.array(candy.matrix_world.translation)

    surface_points = []
    target_points = []
    for x_offset, y_offset in xy_offsets:
        ray_origin = Vector(
            (center[0] + x_offset, center[1] + y_offset, center[2] + 0.1)
        )
        hit, _, _, _ = surface_tree.ray_cast(ray_origin, Vector((0, 0, -1)), 0.2)  # hit: 광선이 메시 표면과 처음 만나는 지점
        assert hit is not None, "Path outside candy"
        surface_points.append(tuple(hit))
        target_points.append(np.array(hit) + np.array([0, 0, SURFACE_CLEARANCE_M]))

    return np.array(surface_points), np.array(target_points)
    


# ── 2. 로봇 기구학: 관절 각도 ↔ 바늘 끝 위치와 방향 ──────────────────
def forward_kinematics(joint_angles, joint_origins, base_transform, tool_transform):
    """TCP의 4×4 월드 변환과 6×6 기하 자코비안을 반환한다.

    M1013의 각 관절은 URDF에 정의된 자기 좌표계의 Z축으로 회전한다.
    자코비안 위쪽 3행은 위치 변화, 아래쪽 3행은 방향 변화다.
    
    transform: 주어진 관절 각도에서 바늘 끝의 월드 좌표 변환 행렬
    jacobian: 각 관절 각도의 변화가 바늘 끝의 위치와 방향에 미치는 영향을 나타내는 행렬
    """
    transform = base_transform.copy()
    joint_positions = []
    joint_axes = []

    for origin, angle in zip(joint_origins, joint_angles):
        transform = transform @ origin
        joint_positions.append(transform[:3, 3].copy())
        joint_axes.append(transform[:3, 2].copy())

        cosine, sine = np.cos(angle), np.sin(angle)
        rotation_z = np.array(
            [
                [cosine, -sine, 0, 0],
                [sine, cosine, 0, 0],
                [0, 0, 1, 0],
                [0, 0, 0, 1],
            ]
        )
        transform = transform @ rotation_z

    transform = transform @ tool_transform
    tip_position = transform[:3, 3]
    jacobian = np.stack(
        [
            np.r_[np.cross(axis, tip_position - position), axis]
            for axis, position in zip(joint_axes, joint_positions)
        ],
        axis=1,
    )
    return transform, jacobian


def solve_path_ik(target_points, initial_angles, joint_origins, base, tool):
    """
    시작 방향을 유지하며 각 목표점을 감쇠 최소제곱법으로 푼다.
    
    자코비안을 이용해서 바늘 끝을 목표까지 움직이기 위해서 관절을 얼마나 바꿔야 하는지를 계산
    """
    joint_angles = initial_angles.copy()
    initial_transform, _ = forward_kinematics(joint_angles, joint_origins, base, tool)
    target_orientation = initial_transform[:3, :3].copy()
    solutions = []
    position_errors = []

    for target_position in target_points:
        # 이전 목표점의 해를 다음 목표점의 초기값으로 사용한다.
        for _ in range(IK_MAX_ITERATIONS):
            transform, jacobian = forward_kinematics(
                joint_angles, joint_origins, base, tool
            )
            orientation_error = 0.5 * sum(
                (
                    np.cross(transform[:3, axis], target_orientation[:, axis])
                    for axis in range(3)
                ),
                np.zeros(3),
            )
            position_error = target_position - transform[:3, 3]
            error = np.r_[position_error, orientation_error]
            if (
                np.linalg.norm(position_error) < IK_POSITION_TOLERANCE_M
                and np.linalg.norm(orientation_error) < IK_ORIENTATION_TOLERANCE
            ):
                break
            
            weighted_jacobian = IK_WEIGHTS @ jacobian
            weighted_error = IK_WEIGHTS @ error
            regularized_matrix = (
                weighted_jacobian @ weighted_jacobian.T
                + IK_DAMPING_SQUARED * np.eye(6)
            )
            angle_delta = weighted_jacobian.T @ np.linalg.solve(
                regularized_matrix, weighted_error
            )
            angle_delta = np.clip(angle_delta, -IK_MAX_STEP_RAD, IK_MAX_STEP_RAD)
            joint_angles = np.clip(
                joint_angles + angle_delta,
                JOINT_LOWER_LIMITS_RAD,
                JOINT_UPPER_LIMITS_RAD,
            )

        transform, _ = forward_kinematics(joint_angles, joint_origins, base, tool)
        residual = np.linalg.norm(transform[:3, 3] - target_position)
        assert residual < VALIDATION_TOLERANCE_M, f"IK failed: {residual}"
        solutions.append(joint_angles.copy())
        position_errors.append(residual)

    return np.array(solutions), np.array(position_errors)


# ── 3. Blender 표시와 키프레임 ──────────────────────────────────────
def create_path_preview(scene, surface_points):
    """청록색 경로와 애니메이션 목표 표시점을 만든다. 표시점은 실시간 IK 제어기가 아니다."""
    collection = bpy.data.collections.new("Groove Following • Preview")
    scene.collection.children.link(collection)

    curve = bpy.data.curves.new("Hand traced umbrella groove", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = 0.00013
    curve.bevel_resolution = 2
    spline = curve.splines.new("POLY")
    spline.points.add(len(surface_points) - 1)
    for point, (x, y, z) in zip(spline.points, surface_points):
        point.co = (x, y, z + 0.0006, 1)

    line = bpy.data.objects.new("Groove_Path_Approximate", curve)
    collection.objects.link(line)
    material = bpy.data.materials.new("Groove path • Cyan")
    material.diffuse_color = (0.02, 0.8, 0.7, 1)
    material.use_nodes = True
    shader = next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = material.diffuse_color
    shader.inputs["Emission Color"].default_value = material.diffuse_color
    shader.inputs["Emission Strength"].default_value = 0.5
    curve.materials.append(material)
    line["source"] = (
        "Manually traced visible texture on groove_reference.png; "
        "approximate, not metrologically validated"
    )
    line["surface_clearance_m"] = SURFACE_CLEARANCE_M

    marker = bpy.data.objects.new("Needle_Path_Target_Preview", None)
    collection.objects.link(marker)
    marker.empty_display_size = 0.002
    marker["note"] = (
        "Animated preview marker; moving it manually does NOT solve IK. "
        "Joint poses are baked."
    )
    return marker


def bake_animation(scene, root, marker, solutions, target_points):
    """계산한 관절 각도와 목표 위치를 프레임별 키프레임으로 저장한다."""
    for frame, (angles, position) in enumerate(zip(solutions, target_points), 1):
        for joint_index, angle_deg in enumerate(np.rad2deg(angles), 1):
            property_name = f"J{joint_index}_deg"
            root[property_name] = float(angle_deg)
            root.keyframe_insert(
                data_path=f'["{property_name}"]',
                frame=frame,
                group="Groove follow joints",
            )
        marker.location = position
        marker.keyframe_insert(data_path="location", frame=frame)

    # Blender 5.3의 layered action에서 모든 키프레임을 선형 보간으로 설정한다.
    for obj in (root, marker):
        for layer in obj.animation_data.action.layers:
            for strip in layer.strips:
                for channel_bag in strip.channelbags:
                    for curve in channel_bag.fcurves:
                        for keyframe in curve.keyframe_points:
                            keyframe.interpolation = "LINEAR"

    scene.frame_start = 1
    scene.frame_end = len(target_points)
    scene.render.fps = FPS
    duration = (scene.frame_end - 1) / FPS
    root["groove_follow_note"] = (
        f"Frames 1-{scene.frame_end}: {duration:g}-second loop, "
        f"{SURFACE_CLEARANCE_M * 1000:g}mm above approximate visible groove; "
        "no collision/force simulation."
    )


def validate_blender_animation(scene, root, tcp, target_points):
    """수치 해뿐 아니라 Blender가 실제로 평가한 TCP 위치도 7개 프레임에서 확인한다."""
    errors = []
    for index in np.linspace(0, len(target_points) - 1, 7, dtype=int):
        scene.frame_set(int(index) + 1)
        root.update_tag()
        bpy.context.view_layer.update()
        actual_position = np.array(tcp.matrix_world.translation)
        errors.append(float(np.linalg.norm(actual_position - target_points[index])))

    assert max(errors) < VALIDATION_TOLERANCE_M
    scene.frame_set(1)
    root.update_tag()
    bpy.context.view_layer.update()
    return max(errors)


def configure_view(root):
    """로봇을 선택하고 전체 작업 장면이 보이도록 화면을 맞춘다."""
    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    root.select_set(True)
    bpy.context.view_layer.objects.active = root
    if bpy.context.screen is None:  # 백그라운드 실행 시 UI 설정은 생략한다.
        return

    for area in bpy.context.screen.areas:
        if area.type == "OUTLINER":
            area.spaces.active.filter_text = ""
        elif area.type == "PROPERTIES":
            area.spaces.active.context = "OBJECT"
        elif area.type == "VIEW_3D":
            view = area.spaces.active.region_3d
            view.view_location = Vector((0.48, 0.02, 0.42))
            view.view_distance = 1.65
            view.view_rotation = Vector((1.7, -3, 1.3)).to_track_quat("Z", "Y")


# ── 4. 결과 저장 및 전체 실행 순서 ──────────────────────────────────
def save_outputs(report, target_points, solutions):
    """검증 보고서·좌표/관절 데이터·Blender 파일을 저장한다."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    readme = bpy.data.texts.new("GROOVE_FOLLOW_README.txt")
    readme.write(
        "재생/정지: 3D 화면 위에 마우스를 놓고 Space.\n"
        f"프레임 1~{FRAME_COUNT}: 홈을 한 바퀴 이동.\n"
        "M1013의 관절 각도는 키프레임으로 저장되어 있습니다.\n"
        "청록색 선은 텍스처를 보고 지정한 근사 경로입니다.\n"
        f"바늘 끝은 메시 표면보다 Z 방향으로 {SURFACE_CLEARANCE_M * 1000:g}mm 위입니다.\n"
        "접촉·파손·충돌 검사·실제 로봇 제어 기능은 없습니다.\n"
        "Needle_Path_Target_Preview는 표시용이며 실시간 IK 제어기가 아닙니다.\n"
        "수동 조절 원본: doosan_m1013_dalgona.blend\n"
    )
    path_data = {
        "pixel_anchors": GROOVE_ANCHORS_PX.tolist(),
        "target_world": target_points.tolist(),
        "joint_degrees": np.rad2deg(solutions).tolist(),
    }
    for filename, data in (
        ("groove_follow_validation.json", report),
        ("groove_follow_path.json", path_data),
    ):
        destination = OUTPUT_DIR.parents[3] / ("data/paths" if filename == "groove_follow_path.json" else "outputs/robot_preview") / filename
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(data, indent=2), encoding="utf-8")

    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_DIR / "doosan_m1013_groove_follow.blend"))
    print(json.dumps(report, indent=2))


def main():
    """각 단계의 상세 구현은 위 함수들에 두고, 실행 흐름만 순서대로 나열한다."""
    scene = bpy.context.scene
    root = bpy.data.objects["M1013"]
    candy = bpy.data.objects["Dalgona_Groove_Up"]
    mount = bpy.data.objects["PiercingTool_FlangeMount"]
    tcp = bpy.data.objects["Piercing_TCP"]
    assert root.animation_data is None or root.animation_data.action is None, (
        "Existing animation: do not overwrite. Open doosan_m1013_dalgona.blend first."
    )

    # 바늘의 추가 스트로크를 0으로 맞춘 상태에서 손목→TCP 변환을 읽는다.
    mount["stroke_mm"] = 0.0
    mount.update_tag()
    bpy.context.view_layer.update()
    initial_angles = np.deg2rad([root[f"J{i}_deg"] for i in range(1, 7)])
    joint_origins = [
        np.array(bpy.data.objects[f"J{i}_origin"].matrix_basis, dtype=float)
        for i in range(1, 7)
    ]
    base = np.array(root.matrix_world, dtype=float)
    flange = bpy.data.objects["M1013_link_6"]
    tool = np.array(flange.matrix_world.inverted() @ tcp.matrix_world, dtype=float)  # localtip  계산 -- 손목을 기준으로 한 바늘 끝의 위치 + 방향 
    initial_transform, _ = forward_kinematics(initial_angles, joint_origins, base, tool)
    assert np.linalg.norm(initial_transform[:3, 3] - np.array(tcp.matrix_world.translation)) < 1e-5

    pixels, path_length_m = sample_pixel_path(GROOVE_ANCHORS_PX, FRAME_COUNT)
    xy_offsets = pixels_to_xy_offsets(pixels)
    surface_points, target_points = project_path_to_surface(candy, xy_offsets)
    solutions, solver_errors = solve_path_ik(
        target_points, initial_angles, joint_origins, base, tool
    )

    marker = create_path_preview(scene, surface_points)
    bake_animation(scene, root, marker, solutions, target_points)
    blender_error = validate_blender_animation(scene, root, tcp, target_points)
    configure_view(root)

    report = {
        "frames": FRAME_COUNT,
        "fps": FPS,
        "path_length_m": path_length_m,
        "max_solver_error_m": float(max(solver_errors)),
        "max_blender_sample_error_m": blender_error,
        "max_joint_step_deg": float(np.max(np.abs(np.diff(np.rad2deg(solutions), axis=0)))),
        "clearance_m": SURFACE_CLEARANCE_M,
        "method": "Manual texture trace + mesh raycast heights + numerical 6DOF IK; animation baked",
    }
    save_outputs(report, target_points, solutions)


if __name__ == "__main__":
    main()
