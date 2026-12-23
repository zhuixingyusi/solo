import math
import os
import unreal

STATE = {
    "built": False,
    "fuel": 36.0,
    "max_fuel": 48.0,
    "weather": "clear",
    "flood": "idle",
    "time": 10.0,
    "hint": "WASD 开车。1 晴  2 雨  3 雾  N 昼夜  H 洪水预警  F 加油  R 救援",
    "tiles": {},
    "loaded": 0,
    "weather_timer": 0.0,
    "flood_timer": 0.0,
    "save_timer": 0.0,
    "capture": False,
    "capture_t": 0.0,
    "capture_step": 0,
    "barrier": None,
    "water": None,
    "sun": None,
    "follow_cam": None,
    "spawn_hold": 0.0,
    "autodrive": False,
}

WORLD = 160000.0
TILE = 40000.0
SPAWN = unreal.Vector(20000.0, 20250.0, 200.0)

ROADS = [
    ([(8000, 20000), (32000, 20500), (62000, 21000), (90000, 21800), (112000, 23000)], 1400.0, unreal.LinearColor(0.18, 0.19, 0.21, 1)),
    ([(20000, 8000), (20000, 20000), (42000, 30000), (70000, 40000), (70000, 62000), (76000, 82000)], 1000.0, unreal.LinearColor(0.22, 0.22, 0.24, 1)),
    ([(76000, 82000), (86000, 94000), (70000, 104000), (82000, 116000), (64000, 128000), (50000, 140000)], 800.0, unreal.LinearColor(0.25, 0.24, 0.22, 1)),
    ([(50000, 140000), (42000, 145000), (35000, 148000)], 650.0, unreal.LinearColor(0.42, 0.32, 0.18, 1)),
    ([(112000, 23000), (124000, 36000), (128000, 56000), (126000, 78000), (118000, 98000), (104000, 112000)], 900.0, unreal.LinearColor(0.20, 0.21, 0.23, 1)),
    ([(64000, 128000), (84000, 122000), (104000, 112000)], 750.0, unreal.LinearColor(0.24, 0.23, 0.22, 1)),
]


def game_world():
    fallback = None
    try:
        for world in unreal.ObjectIterator(unreal.World):
            if not world:
                continue
            name = world.get_name()
            if name.startswith("Default__"):
                continue
            pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
            if pawn:
                return world
            pawns = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Pawn)
            if pawns:
                return world
            fallback = world
    except Exception as exc:
        unreal.log_warning("RoadTrip world lookup failed: {0}".format(exc))
    return fallback


def height_at(x, y):
    rolling = 80.0 + math.sin(x * 0.00008) * 40.0 + math.cos(y * 0.00007) * 30.0
    mountain = 0.0
    if y > 78000.0:
        mountain = min(1.0, (y - 78000.0) / 30000.0) * (1800.0 + 400.0 * math.sin(x * 0.00005))
    height = rolling + mountain
    if x > 112000.0:
        coast = min(1.0, (x - 112000.0) / 34000.0)
        height = height * (1.0 - coast) + (-40.0) * coast
    return height


def terrain_color(x, y, z):
    if x >= 116000.0:
        return unreal.LinearColor(0.82, 0.74, 0.46, 1) if z < 40.0 else unreal.LinearColor(0.50, 0.66, 0.38, 1)
    if y >= 86000.0:
        return unreal.LinearColor(0.46, 0.52, 0.40, 1)
    return unreal.LinearColor(0.55, 0.70, 0.34, 1)


SUMMON = {
    "StaticMeshActor": "StaticMeshActor",
    "DirectionalLight": "DirectionalLight",
    "SkyLight": "SkyLight",
    "ExponentialHeightFog": "ExponentialHeightFog",
    "CameraActor": "CameraActor",
}


def spawn_class(world, cls, location, rotation):
    before = set(actor.get_name() for actor in unreal.GameplayStatics.get_all_actors_of_class(world, cls))
    summon = SUMMON.get(cls.__name__, cls.__name__)
    unreal.SystemLibrary.execute_console_command(world, "summon {0}".format(summon))
    after = list(unreal.GameplayStatics.get_all_actors_of_class(world, cls))
    unreal.log("RoadTrip summon {0} before={1} after={2} cls={3}".format(summon, len(before), len(after), cls.__name__))
    for actor in after:
        if actor.get_name() not in before:
            root = actor.root_component
            if root:
                root.set_mobility(unreal.ComponentMobility.MOVABLE)
            actor.set_actor_location(location, False, True)
            actor.set_actor_rotation(rotation, True)
            return actor
    return None


def spawn_mesh(world, mesh_path, location, rotation, scale, color, collision=True):
    mesh = unreal.load_asset(mesh_path)
    actor = spawn_class(world, unreal.StaticMeshActor, location, rotation)
    if not actor:
        return None
    actor.set_actor_label("RoadTripSlice")
    comp = actor.static_mesh_component
    comp.set_mobility(unreal.ComponentMobility.MOVABLE)
    comp.set_static_mesh(mesh)
    actor.set_actor_scale3d(scale)
    if not collision:
        actor.set_actor_enable_collision(False)
    mat = unreal.load_asset("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")
    if mat:
        mid = comp.create_dynamic_material_instance(0, mat)
        if mid:
            mid.set_vector_parameter_value("Color", color)
    return actor


def spawn_location():
    return unreal.Vector(SPAWN.x, SPAWN.y, height_at(SPAWN.x, SPAWN.y) + 220.0)


def apply_weather_look(world):
    fogs = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.ExponentialHeightFog)
    density = {"clear": 0.012, "rain": 0.035, "fog": 0.085}[STATE["weather"]]
    for fog in fogs:
        try:
            comp = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
            if comp:
                comp.set_fog_density(density)
        except Exception:
            pass


def place_car(pawn):
    if not pawn:
        return
    pawn.set_actor_location(spawn_location(), False, True)
    pawn.set_actor_rotation(unreal.Rotator(0.0, 0.0, 0.0), True)
    try:
        move = pawn.get_vehicle_movement() if hasattr(pawn, "get_vehicle_movement") else None
        if move:
            move.set_throttle_input(0.0)
            move.set_brake_input(1.0)
            move.set_steering_input(0.0)
    except Exception:
        pass


def hide_template(world):
    for actor in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
        name = actor.get_name()
        cls = actor.get_class().get_name()
        if "Vehicle" in cls or "Pawn" in cls or "Controller" in cls:
            continue
        if any(k in name for k in ["Sky", "Atmosphere", "Cloud", "Fog", "Light", "PlayerStart"]):
            continue
        if "RoadTrip" in actor.get_actor_label():
            continue
        actor.set_actor_hidden_in_game(True)


def find_labeled(world, label):
    for actor in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
        try:
            if actor.get_actor_label() == label:
                return actor
        except Exception:
            pass
        if label in actor.get_name():
            return actor
    return None


def is_formal_map(world):
    if world and "Lvl_RoadTrip" in world.get_name():
        return True
    return find_labeled(world, "RoadTripTerrain") is not None or find_labeled(world, "RoadTripSpawnPad") is not None


def hide_template_in_game(world):
    keep = ("Sky", "Atmosphere", "Cloud", "Fog", "Light", "PlayerStart", "PostProcess")
    for actor in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
        label = ""
        try:
            label = actor.get_actor_label()
        except Exception:
            label = actor.get_name()
        cls = actor.get_class().get_name()
        if "RoadTrip" in label or "RoadTrip" in actor.get_name():
            continue
        if any(k in cls or k in label or k in actor.get_name() for k in keep):
            continue
        if "Landscape" in cls or cls in ("StaticMeshActor", "Brush") or "Spline" in cls:
            actor.set_actor_hidden_in_game(True)
            actor.set_actor_enable_collision(False)


def bind_formal_map(world):
    hide_template_in_game(world)
    lights = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.DirectionalLight)
    STATE["sun"] = lights[0] if lights else None
    STATE["barrier"] = find_labeled(world, "RoadTripFloodBarrier")
    STATE["water"] = find_labeled(world, "RoadTripFloodWater")
    if STATE["barrier"]:
        STATE["barrier"].set_actor_hidden_in_game(True)
        STATE["barrier"].set_actor_enable_collision(False)
    if STATE["water"]:
        STATE["water"].set_actor_hidden_in_game(True)
    pad = find_labeled(world, "RoadTripSpawnPad")
    if pad:
        pad.set_actor_hidden_in_game(True)
        pad.set_actor_enable_collision(False)
    pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
    place_car(pawn)
    pc = unreal.GameplayStatics.get_player_controller(world, 0)
    STATE["follow_cam"] = spawn_class(
        world,
        unreal.CameraActor,
        unreal.Vector(SPAWN.x - 1100.0, SPAWN.y, height_at(SPAWN.x, SPAWN.y) + 520.0),
        unreal.Rotator(roll=0.0, pitch=-16.0, yaw=0.0),
    )
    if STATE["follow_cam"]:
        STATE["follow_cam"].set_actor_label("RoadTripFollowCam")
        if pc:
            pc.set_view_target_with_blend(STATE["follow_cam"], 0.0)
    STATE["spawn_hold"] = 1.6
    cmd = unreal.SystemLibrary.get_command_line()
    STATE["capture"] = "RoadTripCapture" in cmd
    STATE["autodrive"] = "RoadTripDrive" in cmd or STATE["capture"]
    STATE["built"] = True
    unreal.log("RoadTrip formal map ready sun={0} barrier={1}".format(
        STATE["sun"].get_name() if STATE["sun"] else "None",
        STATE["barrier"].get_name() if STATE["barrier"] else "None",
    ))


def update_follow_camera(world, pawn):
    cam = STATE.get("follow_cam")
    if not cam or not pawn:
        return
    loc = pawn.get_actor_location()
    yaw = pawn.get_actor_rotation().yaw
    rad = math.radians(yaw)
    cam.set_actor_location(
        unreal.Vector(loc.x - math.cos(rad) * 1100.0, loc.y - math.sin(rad) * 1100.0, loc.z + 420.0),
        False,
        True,
    )
    cam.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=-16.0, yaw=yaw), True)
    pc = unreal.GameplayStatics.get_player_controller(world, 0)
    if pc:
        pc.set_view_target_with_blend(cam, 0.0)


def build_world(world):
    pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
    unreal.log("RoadTrip build world={0} pawn={1}".format(world.get_name(), pawn.get_name() if pawn else "None"))
    if is_formal_map(world):
        bind_formal_map(world)
        apply_weather_look(world)
        return
    hide_template(world)
    STATE["sun"] = spawn_class(world, unreal.DirectionalLight, unreal.Vector(0, 0, 4000), unreal.Rotator(-40, 35, 0))
    spawn_class(world, unreal.SkyLight, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    spawn_class(world, unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    spawn_mesh(world, "/Engine/BasicShapes/Cube.Cube", unreal.Vector(138000, 80000, 20), unreal.Rotator(0, 0, 0), unreal.Vector(500, 1800, 0.4), unreal.LinearColor(0.18, 0.42, 0.62, 1), False)

    for points, width, color in ROADS:
        for i in range(len(points) - 1):
            ax, ay = points[i]
            bx, by = points[i + 1]
            mx, my = (ax + bx) * 0.5, (ay + by) * 0.5
            length = math.hypot(bx - ax, by - ay)
            yaw = math.degrees(math.atan2(by - ay, bx - ax))
            z = height_at(mx, my) + 12.0
            spawn_mesh(world, "/Engine/BasicShapes/Cube.Cube", unreal.Vector(mx, my, z), unreal.Rotator(0, yaw, 0), unreal.Vector(length / 100.0, width / 100.0, 0.12), color, True)

    spawn_mesh(world, "/Engine/BasicShapes/Cube.Cube", unreal.Vector(71200, 40000, height_at(71200, 40000) + 40), unreal.Rotator(0, 0, 0), unreal.Vector(16, 12, 0.2), unreal.LinearColor(0.75, 0.75, 0.72, 1), True)
    spawn_mesh(world, "/Engine/BasicShapes/Cube.Cube", unreal.Vector(71200, 40450, height_at(71200, 40450) + 220), unreal.Rotator(0, 0, 0), unreal.Vector(8, 4, 4.2), unreal.LinearColor(0.86, 0.38, 0.24, 1), True)
    spawn_mesh(world, "/Engine/BasicShapes/Cube.Cube", unreal.Vector(35000, 148000, height_at(35000, 148000) + 30), unreal.Rotator(0, 0, 0), unreal.Vector(14, 10, 0.3), unreal.LinearColor(0.58, 0.44, 0.28, 1), True)

    for i in range(6):
        y = 54500.0 + i * 1000.0
        spawn_mesh(world, "/Engine/BasicShapes/Cylinder.Cylinder", unreal.Vector(69200, y, height_at(69200, y) + 40), unreal.Rotator(0, 0, 0), unreal.Vector(0.35, 0.35, 0.7), unreal.LinearColor(0.95, 0.42, 0.10, 1), True)
        spawn_mesh(world, "/Engine/BasicShapes/Cylinder.Cylinder", unreal.Vector(71200, y, height_at(71200, y) + 40), unreal.Rotator(0, 0, 0), unreal.Vector(0.35, 0.35, 0.7), unreal.LinearColor(0.95, 0.42, 0.10, 1), True)

    spawn_mesh(world, "/Engine/BasicShapes/Cube.Cube", unreal.Vector(62000, 21000, height_at(62000, 21000) + 16), unreal.Rotator(0, 0, 0), unreal.Vector(12, 10, 0.06), unreal.LinearColor(0.25, 0.40, 0.55, 1), False)
    spawn_mesh(world, "/Engine/BasicShapes/Cube.Cube", unreal.Vector(70000, 126000, height_at(70000, 126000) + 16), unreal.Rotator(0, 20, 0), unreal.Vector(18, 7, 0.05), unreal.LinearColor(0.78, 0.88, 0.95, 1), False)

    STATE["barrier"] = spawn_mesh(world, "/Engine/BasicShapes/Cube.Cube", unreal.Vector(126800, 50000, height_at(126800, 50000) + 80), unreal.Rotator(0, 0, 0), unreal.Vector(0.6, 12, 1.6), unreal.LinearColor(0.9, 0.2, 0.15, 1), True)
    STATE["water"] = spawn_mesh(world, "/Engine/BasicShapes/Cube.Cube", unreal.Vector(126800, 59000, height_at(126800, 59000) + 30), unreal.Rotator(0, 0, 0), unreal.Vector(180, 18, 0.4), unreal.LinearColor(0.18, 0.36, 0.52, 1), False)
    if STATE["barrier"]:
        STATE["barrier"].set_actor_hidden_in_game(True)
    if STATE["water"]:
        STATE["water"].set_actor_hidden_in_game(True)

    stream_tiles(world, SPAWN)
    pad_z = height_at(SPAWN.x, SPAWN.y) + 18.0
    spawn_mesh(world, "/Engine/BasicShapes/Cube.Cube", unreal.Vector(SPAWN.x, SPAWN.y, pad_z), unreal.Rotator(0, 0, 0), unreal.Vector(36, 16, 0.2), unreal.LinearColor(0.20, 0.21, 0.23, 1), True)

    pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
    place_car(pawn)
    STATE["spawn_hold"] = 1.6

    cmd = unreal.SystemLibrary.get_command_line()
    STATE["capture"] = "RoadTripCapture" in cmd
    STATE["autodrive"] = "RoadTripDrive" in cmd or STATE["capture"]
    STATE["built"] = True
    unreal.log("RoadTrip slice world built")


def stream_tiles(world, loc):
    cx = max(0, min(3, int(loc.x / TILE)))
    cy = max(0, min(3, int(loc.y / TILE)))
    needed = set()
    for y in range(4):
        for x in range(4):
            dist = max(abs(x - cx), abs(y - cy))
            key = (x, y)
            if dist <= 2:
                needed.add(key)
                if key not in STATE["tiles"]:
                    mx = x * TILE + TILE * 0.5
                    my = y * TILE + TILE * 0.5
                    z = height_at(mx, my)
                    actor = spawn_mesh(world, "/Engine/BasicShapes/Cube.Cube", unreal.Vector(mx, my, z - 40.0), unreal.Rotator(0, 0, 0), unreal.Vector(TILE / 100.0, TILE / 100.0, 0.8), terrain_color(mx, my, z), True)
                    STATE["tiles"][key] = actor
                    STATE["loaded"] += 1
    for key in list(STATE["tiles"].keys()):
        if key not in needed:
            actor = STATE["tiles"].pop(key)
            if actor:
                actor.destroy_actor()


def set_weather(name):
    STATE["weather"] = name


def update_flood(dt):
    STATE["flood_timer"] += dt
    if STATE["flood"] == "idle" and STATE["weather"] == "rain" and STATE["flood_timer"] > 8.0:
        STATE["flood"] = "warning"
        STATE["flood_timer"] = 0.0
    elif STATE["flood"] == "warning" and STATE["flood_timer"] > 12.0:
        STATE["flood"] = "closed"
        STATE["flood_timer"] = 0.0
    elif STATE["flood"] == "closed" and STATE["weather"] != "rain" and STATE["flood_timer"] > 10.0:
        STATE["flood"] = "recovering"
        STATE["flood_timer"] = 0.0
    elif STATE["flood"] == "recovering" and STATE["flood_timer"] > 14.0:
        STATE["flood"] = "idle"
        STATE["flood_timer"] = 0.0

    show = STATE["flood"] in ("warning", "closed", "recovering")
    if STATE["barrier"]:
        STATE["barrier"].set_actor_hidden_in_game(STATE["flood"] not in ("warning", "closed"))
        STATE["barrier"].set_actor_enable_collision(STATE["flood"] == "closed")
    if STATE["water"]:
        STATE["water"].set_actor_hidden_in_game(not show)

    if STATE["flood"] == "warning":
        STATE["hint"] = "预警：暴雨将至，滨海低洼路即将积水。建议改走国道或山路。"
    elif STATE["flood"] == "closed":
        STATE["hint"] = "封路：滨海低洼路已被洪水切断。可绕行，或等雨停后恢复。"
    elif STATE["flood"] == "recovering":
        STATE["hint"] = "恢复中：洪水退去，低洼路仍有泥泞，请慢行。"


def save_state(pawn):
    if not pawn:
        return
    loc = pawn.get_actor_location()
    rot = pawn.get_actor_rotation()
    path = os.path.join(unreal.Paths.project_saved_dir(), "roadtrip-slice.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write("{0},{1},{2},{3},{4},{5},{6},{7}".format(loc.x, loc.y, loc.z, rot.yaw, STATE["fuel"], STATE["time"], STATE["weather"], STATE["flood"]))


def tick(dt):
    try:
        tick_inner(dt)
    except Exception as exc:
        unreal.log_error("RoadTrip tick failed: {0}".format(exc))


def tick_inner(dt):
    world = game_world()
    if not world:
        return
    if not STATE.get("editor_view_set"):
        cmd = unreal.SystemLibrary.get_command_line()
        if "-game" in cmd:
            STATE["editor_view_set"] = True
        else:
            try:
                editor_world = unreal.EditorLevelLibrary.get_editor_world()
            except Exception:
                editor_world = None
            if editor_world and "Lvl_RoadTrip" in editor_world.get_name() and not unreal.GameplayStatics.get_player_pawn(editor_world, 0):
                unreal.EditorLevelLibrary.set_level_viewport_camera_info(
                    unreal.Vector(18800.0, 20250.0, 620.0),
                    unreal.Rotator(roll=0.0, pitch=-14.0, yaw=0.0),
                )
                STATE["editor_view_set"] = True
    if not STATE["built"]:
        pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
        pc = unreal.GameplayStatics.get_player_controller(world, 0)
        if not pawn and pc:
            try:
                pawn = pc.get_pawn()
            except Exception:
                pawn = None
        if not pawn:
            pawns = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Pawn)
            pawn = pawns[0] if pawns else None
        if not pawn:
            return
        try:
            build_world(world)
        except Exception as exc:
            unreal.log_error("RoadTrip build failed: {0}".format(exc))
            STATE["built"] = True
        return

    STATE["time"] += dt * 0.08
    if STATE["time"] >= 24.0:
        STATE["time"] -= 24.0
    STATE["weather_timer"] += dt
    if STATE["weather_timer"] > 50.0:
        STATE["weather_timer"] = 0.0
        STATE["weather"] = {"clear": "rain", "rain": "fog", "fog": "clear"}[STATE["weather"]]

    pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
    pc = unreal.GameplayStatics.get_player_controller(world, 0)
    if pc:
        def pressed(name):
            try:
                return pc.was_input_key_just_pressed(unreal.Key(name))
            except Exception:
                return False
        if pressed("One"):
            set_weather("clear")
        if pressed("Two"):
            set_weather("rain")
        if pressed("Three"):
            set_weather("fog")
        if pressed("N"):
            STATE["time"] = 10.0 if STATE["time"] < 6.0 or STATE["time"] > 19.0 else 21.5
        if pressed("H"):
            set_weather("rain")
            STATE["flood"] = "warning"
            STATE["flood_timer"] = 0.0
        if pressed("F") and pawn and (pawn.get_actor_location() - unreal.Vector(71200, 40000, 0)).length() < 1800:
            STATE["fuel"] = STATE["max_fuel"]
        if pressed("R") and pawn:
            place_car(pawn)
            STATE["spawn_hold"] = 0.8
            if STATE["fuel"] < 4.0:
                STATE["fuel"] = 8.0

    if pawn:
        pass
        if not STATE.get("follow_cam"):
            STATE["follow_cam"] = find_labeled(world, "RoadTripFollowCam")
        update_follow_camera(world, pawn)
        if STATE["spawn_hold"] > 0.0:
            STATE["spawn_hold"] -= dt
            place_car(pawn)
        elif STATE["spawn_hold"] > -0.4:
            STATE["spawn_hold"] -= dt
            try:
                move = pawn.get_vehicle_movement() if hasattr(pawn, "get_vehicle_movement") else None
                if move:
                    move.set_brake_input(0.0)
                    move.set_throttle_input(0.0)
            except Exception:
                pass
        if not is_formal_map(world):
            stream_tiles(world, pawn.get_actor_location())
        speed = pawn.get_velocity().length()
        STATE["fuel"] = max(0.0, STATE["fuel"] - dt * (0.04 + speed * 0.00002))
        if STATE.get("autodrive", False):
            try:
                move = None
                if hasattr(pawn, "get_vehicle_movement"):
                    move = pawn.get_vehicle_movement()
                if not move:
                    move = pawn.get_component_by_class(unreal.ChaosWheeledVehicleMovementComponent)
                if move:
                    move.set_throttle_input(0.8)
                    move.set_steering_input(0.0)
            except Exception as exc:
                unreal.log_warning("RoadTrip autodrive failed: {0}".format(exc))
                STATE["autodrive"] = False
        loc = pawn.get_actor_location()
        if STATE["fuel"] < 0.1:
            STATE["hint"] = "油量见底，请去加油站或按 R 救援。"
        elif (loc - unreal.Vector(71200, 40000, 0)).length() < 1800:
            STATE["hint"] = "加油站：停下后按 F 加油。"
        elif (loc - unreal.Vector(35000, 148000, 0)).length() < 1800:
            STATE["hint"] = "观景点：可以停下来看风景。"
        elif STATE["weather"] == "rain":
            STATE["hint"] = "雨天路滑，请减速。"
        elif 118000 < loc.y < 136000:
            STATE["hint"] = "山路结冰，转向和刹车会变钝。"

        if STATE["capture"]:
            pawn.add_movement_input(pawn.get_actor_forward_vector(), 1.0, False)

    update_flood(dt)
    apply_weather_look(world)
    if STATE["sun"]:
        hour = STATE["time"]
        if 5.5 <= hour <= 18.5:
            elevation = math.sin((hour - 6.0) / 12.0 * math.pi)
            pitch = -12.0 - max(0.0, elevation) * 58.0
        else:
            pitch = 18.0
        STATE["sun"].set_actor_rotation(unreal.Rotator(roll=0.0, pitch=pitch, yaw=35.0), False)
        if not STATE.get("logged_sun"):
            STATE["logged_sun"] = True
            rot = STATE["sun"].get_actor_rotation()
            unreal.log("RoadTrip sun rot pitch={0:.2f} yaw={1:.2f} roll={2:.2f} time={3:.2f}".format(
                rot.pitch, rot.yaw, rot.roll, hour
            ))

    weather_name = {"clear": "晴", "rain": "雨", "fog": "雾"}[STATE["weather"]]
    speed_kmh = pawn.get_velocity().length() * 0.036 if pawn else 0.0
    unreal.SystemLibrary.print_string(world, "开放世界公路之旅 · UE5 垂直切片", True, False, unreal.LinearColor(1, 1, 1, 1), 0.0, "rt0")
    unreal.SystemLibrary.print_string(world, "速度 {0:.0f} km/h    油量 {1:.1f}/{2:.0f}".format(speed_kmh, STATE["fuel"], STATE["max_fuel"]), True, False, unreal.LinearColor(1, 1, 1, 1), 0.0, "rt1")
    unreal.SystemLibrary.print_string(world, "天气 {0}    时间 {1:02d}:{2:02d}    地块 {3}".format(weather_name, int(STATE["time"]), int((STATE["time"] % 1) * 60), STATE["loaded"]), True, False, unreal.LinearColor(1, 1, 1, 1), 0.0, "rt2")
    unreal.SystemLibrary.print_string(world, STATE["hint"], True, False, unreal.LinearColor(1, 0.9, 0.3, 1), 0.0, "rt3")

    STATE["save_timer"] += dt
    if STATE["save_timer"] > 4.0:
        STATE["save_timer"] = 0.0
        save_state(pawn)

    if "RoadTripShot" in unreal.SystemLibrary.get_command_line():
        STATE["capture_t"] += dt
        if STATE["capture_t"] > 6.0 and STATE["capture_step"] == 0:
            cap_dir = os.path.join(unreal.Paths.project_saved_dir(), "Capture")
            os.makedirs(cap_dir, exist_ok=True)
            unreal.SystemLibrary.execute_console_command(world, "HighResShot 1600x900 filename={0}".format(os.path.join(cap_dir, "formal_spawn.png").replace("\\", "/")))
            STATE["capture_step"] = 1
        elif STATE["capture_t"] > 10.0 and STATE["capture_step"] == 1:
            cap_dir = os.path.join(unreal.Paths.project_saved_dir(), "Capture")
            unreal.SystemLibrary.execute_console_command(world, "HighResShot 1600x900 filename={0}".format(os.path.join(cap_dir, "formal_drive.png").replace("\\", "/")))
            STATE["capture_step"] = 2
        elif STATE["capture_t"] > 12.0 and STATE["capture_step"] == 2:
            loc = pawn.get_actor_location() if pawn else unreal.Vector()
            with open(os.path.join(unreal.Paths.project_saved_dir(), "Capture", "formal-result.txt"), "w", encoding="utf-8") as f:
                f.write("x={0:.1f} y={1:.1f} z={2:.1f} fuel={3:.2f}\n".format(loc.x, loc.y, loc.z, STATE["fuel"]))
            unreal.SystemLibrary.quit_editor()
            STATE["capture_step"] = 3

    if STATE["capture"]:
        STATE["capture_t"] += dt
        cap_dir = os.path.join(unreal.Paths.project_saved_dir(), "Capture")
        os.makedirs(cap_dir, exist_ok=True)
        def shot(name):
            unreal.SystemLibrary.execute_console_command(world, "HighResShot 1600x900 filename={0}".format(os.path.join(cap_dir, name).replace("\\", "/")))
        step = STATE["capture_step"]
        t = STATE["capture_t"]
        if step == 0 and t > 3.0:
            shot("01_clear_highway.png"); STATE["capture_step"] = 1
        elif step == 1 and t > 8.0:
            shot("02_driving_plains.png"); STATE["capture_step"] = 2
        elif step == 2 and t > 9.5:
            set_weather("rain"); shot("03_rain.png"); STATE["capture_step"] = 3
        elif step == 3 and t > 11.0:
            set_weather("fog"); shot("04_fog.png"); STATE["capture_step"] = 4
        elif step == 4 and t > 12.5:
            STATE["time"] = 21.2; set_weather("clear"); shot("05_night.png"); STATE["capture_step"] = 5
        elif step == 5 and t > 14.0:
            STATE["time"] = 11.0; set_weather("rain"); STATE["flood"] = "warning"; shot("06_flood_warning.png"); STATE["capture_step"] = 6
        elif step == 6 and t > 15.5:
            STATE["flood"] = "closed"; shot("07_flood_closed.png"); STATE["capture_step"] = 7
        elif step == 7 and t > 18.0:
            with open(os.path.join(cap_dir, "capture-result.txt"), "w", encoding="utf-8") as f:
                loc = pawn.get_actor_location() if pawn else unreal.Vector()
                f.write("x={0:.1f} fuel={1:.2f} loaded={2}\n".format(loc.x, STATE["fuel"], STATE["loaded"]))
            unreal.SystemLibrary.quit_editor()
            STATE["capture_step"] = 8


_handle = unreal.register_slate_post_tick_callback(tick)
unreal.log("RoadTrip slice Python ready")
