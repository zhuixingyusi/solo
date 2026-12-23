import math
import unreal

MAP = "/Game/RoadTrip/Maps/Lvl_RoadTrip"
MESH_DIR = "/Game/RoadTrip/Meshes"
MAT_DIR = "/Game/RoadTrip/Materials"

WORLD_MIN = -8000.0
WORLD_MAX = 168000.0
GRID = 168
SPAWN = (20000.0, 20250.0)
GAS = (71200.0, 40000.0)
VIEW = (35000.0, 148000.0)
FLOOD = (126800.0, 56000.0)

ROADS = [
    ([(8000, 20000), (32000, 20500), (62000, 21000), (90000, 21800), (112000, 23000)], 1400.0, "asphalt"),
    ([(20000, 8000), (20000, 20000), (42000, 30000), (70000, 40000), (70000, 62000), (76000, 82000)], 1000.0, "asphalt"),
    ([(76000, 82000), (86000, 94000), (70000, 104000), (82000, 116000), (64000, 128000), (50000, 140000)], 800.0, "mountain"),
    ([(50000, 140000), (42000, 145000), (35000, 148000)], 650.0, "dirt"),
    ([(112000, 23000), (124000, 36000), (128000, 56000), (126000, 78000), (118000, 98000), (104000, 112000)], 900.0, "asphalt"),
    ([(64000, 128000), (84000, 122000), (104000, 112000)], 750.0, "mountain"),
]


def log(msg):
    unreal.log("RoadTrip {0}".format(msg))


def actor_subsystem():
    return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def level_subsystem():
    return unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def ensure_dir(path):
    if not unreal.EditorAssetLibrary.does_directory_exist(path):
        unreal.EditorAssetLibrary.make_directory(path)


def base_height(x, y):
    rolling = 80.0 + math.sin(x * 0.00008) * 40.0 + math.cos(y * 0.00007) * 30.0
    rolling += math.sin(x * 0.00021 + y * 0.00013) * 18.0
    mountain = 0.0
    if y > 78000.0:
        mountain = min(1.0, (y - 78000.0) / 30000.0) * (1800.0 + 400.0 * math.sin(x * 0.00005))
        mountain += 220.0 * math.sin(x * 0.00011) * math.cos(y * 0.00009)
    height = rolling + mountain
    if x > 112000.0:
        coast = min(1.0, (x - 112000.0) / 34000.0)
        height = height * (1.0 - coast) + (-40.0) * coast
    return height


def closest_road(x, y):
    best = 1.0e12
    best_w = 0.0
    best_z = 0.0
    for points, width, _kind in ROADS:
        for i in range(len(points) - 1):
            ax, ay = points[i]
            bx, by = points[i + 1]
            dx, dy = bx - ax, by - ay
            length2 = dx * dx + dy * dy
            t = 0.0 if length2 <= 1.0 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / length2))
            px, py = ax + dx * t, ay + dy * t
            dist = math.hypot(x - px, y - py)
            if dist < best:
                best = dist
                best_w = width
                best_z = base_height(px, py)
    return best, best_w, best_z


def height_at(x, y):
    height = base_height(x, y)
    dist, width, road_z = closest_road(x, y)
    shoulder = width * 0.5 + 700.0
    if dist < shoulder:
        blend = 1.0 if dist <= width * 0.5 else 1.0 - (dist - width * 0.5) / 700.0
        blend = max(0.0, min(1.0, blend))
        height = height * (1.0 - blend) + road_z * blend
    sx, sy = SPAWN
    if math.hypot(x - sx, y - sy) < 2200.0:
        height = base_height(sx, sy)
    gx, gy = GAS
    if math.hypot(x - gx, y - gy) < 1800.0:
        height = base_height(gx, gy)
    vx, vy = VIEW
    if math.hypot(x - vx, y - vy) < 1600.0:
        height = base_height(vx, vy)
    return height


def biome_color(x, y, z):
    if x >= 116000.0:
        if z < 40.0:
            return unreal.LinearColor(0.86, 0.76, 0.48, 1.0)
        return unreal.LinearColor(0.46, 0.64, 0.36, 1.0)
    if y >= 86000.0:
        if z > 1400.0:
            return unreal.LinearColor(0.62, 0.64, 0.60, 1.0)
        return unreal.LinearColor(0.34, 0.48, 0.32, 1.0)
    if y >= 52000.0 and x < 90000.0:
        return unreal.LinearColor(0.28, 0.50, 0.26, 1.0)
    return unreal.LinearColor(0.50, 0.70, 0.32, 1.0)


def create_vertex_material():
    ensure_dir(MAT_DIR)
    path = MAT_DIR + "/M_RoadTripTerrain"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    factory = unreal.MaterialFactoryNew()
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "M_RoadTripTerrain", MAT_DIR, unreal.Material, factory
    )
    col = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -380, 0)
    col.set_editor_property("constant", unreal.LinearColor(0.46, 0.66, 0.30, 1.0))
    unreal.MaterialEditingLibrary.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rough = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionConstant, -380, 180)
    rough.set_editor_property("r", 0.82)
    unreal.MaterialEditingLibrary.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    unreal.MaterialEditingLibrary.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(path)
    return mat


def create_color_material(name, color, roughness=0.7, translucent=False):
    ensure_dir(MAT_DIR)
    path = MAT_DIR + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_asset(path)
    factory = unreal.MaterialFactoryNew()
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, MAT_DIR, unreal.Material, factory)
    col = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -360, 0)
    col.set_editor_property("constant", color)
    unreal.MaterialEditingLibrary.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rough = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionConstant, -360, 180)
    rough.set_editor_property("r", roughness)
    unreal.MaterialEditingLibrary.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    if translucent:
        mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
        opacity = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionConstant, -360, 300)
        opacity.set_editor_property("r", 0.72)
        unreal.MaterialEditingLibrary.connect_material_property(opacity, "", unreal.MaterialProperty.MP_OPACITY)
    unreal.MaterialEditingLibrary.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(path)
    return mat


def vector_list_from_array(vectors):
    return unreal.GeometryScript_List.convert_array_to_vector_list(vectors)


def color_list_from_array(colors):
    return unreal.GeometryScript_List.convert_array_to_color_list(colors)


def save_mesh_asset(mesh, name):
    ensure_dir(MESH_DIR)
    path = MESH_DIR + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    options = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
    options.set_editor_property("enable_collision", True)
    options.set_editor_property("enable_recompute_normals", True)
    options.set_editor_property("enable_recompute_tangents", True)
    result = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh, path, options)
    saved = unreal.EditorAssetLibrary.save_asset(path)
    asset = unreal.load_asset(path)
    if name == "SM_RoadTripTerrain" and asset:
        try:
            body = asset.get_editor_property("body_setup")
            if body:
                body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
                unreal.EditorAssetLibrary.save_asset(path)
        except Exception as exc:
            log("terrain collision setup failed {0}".format(exc))
    log("saved mesh {0} -> {1} disk={2}".format(name, result, saved))
    return asset


def build_terrain_mesh():
    mesh = unreal.DynamicMesh()
    opts = unreal.GeometryScriptPrimitiveOptions()
    size = WORLD_MAX - WORLD_MIN
    mesh = unreal.GeometryScript_Primitives.append_rectangle_xy(
        mesh, opts, unreal.Transform(), size, size, GRID, GRID
    )
    _mesh, vlist, _gaps = unreal.GeometryScript_MeshQueries.get_all_vertex_positions(mesh, True)
    positions = list(vlist.convert_vector_list_to_array())
    log("terrain verts {0} sample0={1}".format(len(positions), positions[0] if positions else None))
    new_positions = []
    colors = []
    # Rectangle is typically centered on the transform origin.
    for pos in positions:
        x = pos.x + (WORLD_MIN + WORLD_MAX) * 0.5
        y = pos.y + (WORLD_MIN + WORLD_MAX) * 0.5
        z = height_at(x, y)
        new_positions.append(unreal.Vector(x, y, z))
        colors.append(biome_color(x, y, z))
    try:
        mesh = unreal.GeometryScript_MeshEdits.set_all_mesh_vertex_positions(mesh, vector_list_from_array(new_positions))
        if isinstance(mesh, tuple):
            mesh = mesh[0]
    except Exception as exc:
        log("set_all_mesh_vertex_positions failed {0}, falling back".format(exc))
        for i, vec in enumerate(new_positions):
            unreal.GeometryScript_MeshEdits.set_vertex_position(mesh, i, vec, True)
    try:
        clist = color_list_from_array(colors)
        log("terrain colors {0}".format(clist.get_color_list_length()))
        result = unreal.GeometryScript_VertexColors.set_mesh_per_vertex_colors(mesh, clist)
        if isinstance(result, tuple):
            mesh = result[0]
    except Exception as exc:
        log("vertex colors failed {0}".format(exc))
        unreal.GeometryScript_VertexColors.set_mesh_constant_vertex_color(mesh, unreal.LinearColor(0.50, 0.70, 0.32, 1.0))
    return save_mesh_asset(mesh, "SM_RoadTripTerrain")


def build_tree_mesh():
    mesh = unreal.DynamicMesh()
    opts = unreal.GeometryScriptPrimitiveOptions()
    trunk = unreal.Transform(unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0), unreal.Vector(1, 1, 1))
    mesh = unreal.GeometryScript_Primitives.append_cylinder(mesh, opts, trunk, 28.0, 220.0, 8, 1, True)
    crown = unreal.Transform(unreal.Vector(0, 0, 180), unreal.Rotator(0, 0, 0), unreal.Vector(1, 1, 1))
    mesh = unreal.GeometryScript_Primitives.append_cone(mesh, opts, crown, 160.0, 20.0, 280.0, 10, 1, True)
    crown2 = unreal.Transform(unreal.Vector(0, 0, 320), unreal.Rotator(0, 0, 0), unreal.Vector(1, 1, 1))
    mesh = unreal.GeometryScript_Primitives.append_cone(mesh, opts, crown2, 120.0, 10.0, 220.0, 10, 1, True)
    return save_mesh_asset(mesh, "SM_RoadTripTree")


def build_rock_mesh():
    mesh = unreal.DynamicMesh()
    opts = unreal.GeometryScriptPrimitiveOptions()
    mesh = unreal.GeometryScript_Primitives.append_sphere_lat_long(mesh, opts, unreal.Transform(), 80.0, 8, 10)
    return save_mesh_asset(mesh, "SM_RoadTripRock")


def spawn_mesh(mesh, location, rotation, scale, material, label, collision=True):
    actor = actor_subsystem().spawn_actor_from_class(unreal.StaticMeshActor, location, rotation)
    actor.set_actor_label(label)
    try:
        actor.set_editor_property("is_spatially_loaded", False)
    except Exception:
        pass
    actor.set_actor_scale3d(scale)
    comp = actor.static_mesh_component
    comp.set_static_mesh(mesh)
    if material:
        comp.set_material(0, material)
    actor.set_actor_enable_collision(collision)
    try:
        actor.set_folder_path("RoadTrip")
    except Exception:
        pass
    return actor


def hide_template():
    keep = ("Sky", "Atmosphere", "Cloud", "Fog", "Light", "PostProcess", "PlayerStart")
    for actor in list(actor_subsystem().get_all_level_actors()):
        cls = actor.get_class().get_name()
        label = actor.get_actor_label()
        if any(k in cls or k in label for k in keep):
            continue
        if "Landscape" in cls or "Spline" in cls:
            actor.set_actor_hidden_in_game(True)
            actor.set_is_temporarily_hidden_in_editor(True)
            actor.set_actor_enable_collision(False)
            continue
        if "RoadTrip" in label:
            continue
        if cls in ("StaticMeshActor", "Brush"):
            actor.set_actor_hidden_in_game(True)
            actor.set_is_temporarily_hidden_in_editor(True)
            actor.set_actor_enable_collision(False)


def clear_generated():
    removed = 0
    for actor in list(actor_subsystem().get_all_level_actors()):
        if "RoadTrip" in actor.get_actor_label():
            actor_subsystem().destroy_actor(actor)
            removed += 1
    log("cleared generated actors {0}".format(removed))


def place_roads(mats):
    cube = unreal.load_asset("/Engine/BasicShapes/Cube.Cube")
    track = unreal.load_asset("/Game/VehicleTemplate/Meshes/SM_Track_10M.SM_Track_10M")
    count = 0
    for points, width, kind in ROADS:
        mat = mats["dirt"] if kind == "dirt" else mats["asphalt"]
        mesh = cube
        for i in range(len(points) - 1):
            ax, ay = points[i]
            bx, by = points[i + 1]
            length = math.hypot(bx - ax, by - ay)
            yaw = math.degrees(math.atan2(by - ay, bx - ax))
            steps = max(1, int(length / 900.0))
            for s in range(steps):
                t = (s + 0.5) / steps
                mx = ax + (bx - ax) * t
                my = ay + (by - ay) * t
                z = height_at(mx, my) + 8.0
                seg_len = length / steps
                spawn_mesh(
                    mesh,
                    unreal.Vector(mx, my, z),
                    unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw),
                    unreal.Vector(seg_len / 100.0, width / 100.0, 0.10),
                    mat,
                    "RoadTripRoad",
                    True,
                )
                count += 1
                if kind != "dirt" and s % 2 == 0:
                    spawn_mesh(
                        cube,
                        unreal.Vector(mx, my, z + 8.0),
                        unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw),
                        unreal.Vector(seg_len / 280.0, 0.12, 0.02),
                        mats["line"],
                        "RoadTripRoadLine",
                        False,
                    )
    log("placed road segments {0}".format(count))


def scatter_nature(tree_mesh, rock_mesh, mats):
    trees = 0
    rocks = 0
    rng = 17
    def rnd():
        nonlocal rng
        rng = (1103515245 * rng + 12345) & 0x7FFFFFFF
        return rng / 0x7FFFFFFF

    for i in range(420):
        x = 4000.0 + rnd() * 150000.0
        y = 4000.0 + rnd() * 150000.0
        dist, width, _z = closest_road(x, y)
        if dist < width * 0.5 + 900.0:
            continue
        if math.hypot(x - GAS[0], y - GAS[1]) < 2200.0:
            continue
        z = height_at(x, y)
        if x > 118000.0 and z < 30.0:
            continue
        scale = 0.75 + rnd() * 0.7
        if y > 70000.0 or (52000.0 < y < 90000.0 and x < 95000.0) or rnd() > 0.35:
            spawn_mesh(
                tree_mesh,
                unreal.Vector(x, y, z),
                unreal.Rotator(roll=0.0, pitch=0.0, yaw=rnd() * 360.0),
                unreal.Vector(scale, scale, scale),
                mats["leaf"],
                "RoadTripTree",
                True,
            )
            trees += 1
        if rnd() > 0.72:
            spawn_mesh(
                rock_mesh,
                unreal.Vector(x + 180.0, y - 140.0, z + 20.0),
                unreal.Rotator(roll=rnd() * 12.0, pitch=rnd() * 20.0, yaw=rnd() * 360.0),
                unreal.Vector(0.8 + rnd(), 0.7 + rnd(), 0.5 + rnd() * 0.6),
                mats["rock"],
                "RoadTripRock",
                True,
            )
            rocks += 1
    log("scattered trees={0} rocks={1}".format(trees, rocks))


def place_landmarks(mats):
    cube = unreal.load_asset("/Engine/BasicShapes/Cube.Cube")
    cyl = unreal.load_asset("/Engine/BasicShapes/Cylinder.Cylinder")
    cone = unreal.load_asset("/Engine/BasicShapes/Cone.Cone")

    gz = height_at(GAS[0], GAS[1])
    spawn_mesh(cube, unreal.Vector(GAS[0], GAS[1], gz + 20.0), unreal.Rotator(0, 0, 0), unreal.Vector(18, 14, 0.25), mats["concrete"], "RoadTripGasPad", True)
    spawn_mesh(cube, unreal.Vector(GAS[0] - 200.0, GAS[1] + 420.0, gz + 260.0), unreal.Rotator(0, 0, 0), unreal.Vector(8, 5, 4.4), mats["station"], "RoadTripGasStation", True)
    spawn_mesh(cube, unreal.Vector(GAS[0] + 80.0, GAS[1] - 80.0, gz + 280.0), unreal.Rotator(0, 0, 0), unreal.Vector(10, 8, 0.25), mats["station"], "RoadTripGasCanopy", True)
    spawn_mesh(cyl, unreal.Vector(GAS[0] - 180.0, GAS[1] - 80.0, gz + 90.0), unreal.Rotator(0, 0, 0), unreal.Vector(0.35, 0.35, 1.6), mats["pump"], "RoadTripPump", True)
    spawn_mesh(cyl, unreal.Vector(GAS[0] + 180.0, GAS[1] - 80.0, gz + 90.0), unreal.Rotator(0, 0, 0), unreal.Vector(0.35, 0.35, 1.6), mats["pump"], "RoadTripPump", True)

    vz = height_at(VIEW[0], VIEW[1])
    spawn_mesh(cube, unreal.Vector(VIEW[0], VIEW[1], vz + 24.0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=18.0), unreal.Vector(16, 12, 0.28), mats["wood"], "RoadTripViewpoint", True)
    spawn_mesh(cube, unreal.Vector(VIEW[0] - 500.0, VIEW[1] + 200.0, vz + 140.0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=18.0), unreal.Vector(0.3, 2.4, 2.2), mats["sign"], "RoadTripViewpointSign", True)

    for i in range(7):
        y = 54500.0 + i * 900.0
        spawn_mesh(cone, unreal.Vector(69200.0, y, height_at(69200.0, y) + 40.0), unreal.Rotator(0, 0, 0), unreal.Vector(0.7, 0.7, 0.9), mats["cone"], "RoadTripCone", True)
        spawn_mesh(cone, unreal.Vector(71200.0, y, height_at(71200.0, y) + 40.0), unreal.Rotator(0, 0, 0), unreal.Vector(0.7, 0.7, 0.9), mats["cone"], "RoadTripCone", True)

    spawn_mesh(cube, unreal.Vector(62000.0, 21000.0, height_at(62000.0, 21000.0) + 14.0), unreal.Rotator(0, 0, 0), unreal.Vector(14, 10, 0.05), mats["water"], "RoadTripPuddle", False)
    spawn_mesh(cube, unreal.Vector(70000.0, 126000.0, height_at(70000.0, 126000.0) + 14.0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=20.0), unreal.Vector(18, 7, 0.04), mats["ice"], "RoadTripIce", False)

    tunnel = unreal.load_asset("/Game/VehicleTemplate/Meshes/SM_Tunnel.SM_Tunnel")
    if tunnel:
        spawn_mesh(tunnel, unreal.Vector(76000.0, 100000.0, height_at(76000.0, 100000.0) + 20.0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=40.0), unreal.Vector(1.4, 1.4, 1.4), None, "RoadTripTunnel", True)

    barrier = spawn_mesh(cube, unreal.Vector(FLOOD[0], FLOOD[1] - 4000.0, height_at(FLOOD[0], FLOOD[1] - 4000.0) + 90.0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=12.0), unreal.Vector(0.7, 14, 1.8), mats["barrier"], "RoadTripFloodBarrier", True)
    water = spawn_mesh(cube, unreal.Vector(FLOOD[0], FLOOD[1], height_at(FLOOD[0], FLOOD[1]) + 28.0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=12.0), unreal.Vector(190, 20, 0.35), mats["water"], "RoadTripFloodWater", False)
    barrier.set_actor_hidden_in_game(True)
    barrier.set_actor_enable_collision(False)
    water.set_actor_hidden_in_game(True)

    ocean = spawn_mesh(
        cube,
        unreal.Vector(148000.0, 80000.0, -10.0),
        unreal.Rotator(0, 0, 0),
        unreal.Vector(520, 1800, 0.4),
        mats["ocean"],
        "RoadTripOcean",
        False,
    )
    ocean.set_actor_enable_collision(False)

    pad_z = height_at(SPAWN[0], SPAWN[1]) + 16.0
    spawn_mesh(cube, unreal.Vector(SPAWN[0], SPAWN[1], pad_z), unreal.Rotator(0, 0, 0), unreal.Vector(36, 16, 0.18), mats["asphalt"], "RoadTripSpawnPad", True)


def move_player_start():
    z = height_at(SPAWN[0], SPAWN[1]) + 180.0
    for actor in actor_subsystem().get_all_level_actors():
        if actor.get_class().get_name() == "PlayerStart":
            actor.set_actor_location(unreal.Vector(SPAWN[0], SPAWN[1], z), False, True)
            actor.set_actor_rotation(unreal.Rotator(0, 0, 0), True)
            log("moved PlayerStart to {0}".format(actor.get_actor_location()))


def build():
    log("formal map build start")
    ensure_dir("/Game/RoadTrip")
    ensure_dir(MESH_DIR)
    ensure_dir(MAT_DIR)
    level_subsystem().load_level(MAP)

    mats = {
        "terrain": create_vertex_material(),
        "asphalt": create_color_material("M_RoadTripAsphalt", unreal.LinearColor(0.12, 0.13, 0.15, 1), 0.55),
        "dirt": create_color_material("M_RoadTripDirt", unreal.LinearColor(0.42, 0.30, 0.16, 1), 0.9),
        "line": create_color_material("M_RoadTripLine", unreal.LinearColor(0.92, 0.90, 0.78, 1), 0.4),
        "leaf": create_color_material("M_RoadTripLeaf", unreal.LinearColor(0.18, 0.46, 0.20, 1), 0.75),
        "rock": create_color_material("M_RoadTripRock", unreal.LinearColor(0.42, 0.40, 0.36, 1), 0.85),
        "concrete": create_color_material("M_RoadTripConcrete", unreal.LinearColor(0.72, 0.72, 0.68, 1), 0.7),
        "station": create_color_material("M_RoadTripStation", unreal.LinearColor(0.86, 0.34, 0.22, 1), 0.55),
        "pump": create_color_material("M_RoadTripPump", unreal.LinearColor(0.90, 0.78, 0.18, 1), 0.45),
        "wood": create_color_material("M_RoadTripWood", unreal.LinearColor(0.50, 0.34, 0.18, 1), 0.8),
        "sign": create_color_material("M_RoadTripSign", unreal.LinearColor(0.18, 0.42, 0.72, 1), 0.5),
        "cone": create_color_material("M_RoadTripCone", unreal.LinearColor(0.95, 0.42, 0.08, 1), 0.5),
        "water": create_color_material("M_RoadTripWater", unreal.LinearColor(0.16, 0.38, 0.58, 1), 0.15, True),
        "ocean": create_color_material("M_RoadTripOcean", unreal.LinearColor(0.10, 0.34, 0.56, 1), 0.12, True),
        "ice": create_color_material("M_RoadTripIce", unreal.LinearColor(0.78, 0.88, 0.95, 1), 0.18),
        "barrier": create_color_material("M_RoadTripBarrier", unreal.LinearColor(0.86, 0.16, 0.12, 1), 0.5),
    }

    clear_generated()
    hide_template()
    terrain = build_terrain_mesh()
    tree = build_tree_mesh()
    rock = build_rock_mesh()
    spawn_mesh(terrain, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0), unreal.Vector(1, 1, 1), mats["terrain"], "RoadTripTerrain", True)
    place_roads(mats)
    place_landmarks(mats)
    scatter_nature(tree, rock, mats)
    move_player_start()

    unreal.EditorAssetLibrary.save_directory("/Game/RoadTrip")
    saved = level_subsystem().save_current_level()
    dirty = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    actors = actor_subsystem().get_all_level_actors()
    log("formal map saved={0} dirty={1} actors={2}".format(saved, dirty, len(actors)))


build()
