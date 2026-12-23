import unreal

MAP = "/Game/RoadTrip/Maps/Lvl_RoadTrip"
NATURE_DIR = "/Game/RoadTrip/Nature"
MAT_DIR = "/Game/RoadTrip/Materials"
OUT = unreal.Paths.project_saved_dir() + "replace-placeholders.txt"


def log(msg, lines):
    unreal.log("RoadTripReplace {0}".format(msg))
    lines.append(msg)


def load(path):
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_asset(path)
    return None


def mark(actor):
    try:
        actor.modify()
    except Exception:
        pass
    try:
        actor.static_mesh_component.modify()
    except Exception:
        pass


def replace():
    lines = []
    trees = [load(NATURE_DIR + "/" + n) for n in [
        "CommonTree_1", "CommonTree_2", "CommonTree_3", "CommonTree_4", "CommonTree_5",
        "Pine_1", "Pine_2", "Pine_3", "Pine_4", "Pine_5",
        "TwistedTree_1", "TwistedTree_2", "TwistedTree_3",
    ]]
    trees = [m for m in trees if m]
    rocks = [m for m in (load(NATURE_DIR + "/" + n) for n in ["Rock_Medium_1", "Rock_Medium_2", "Rock_Medium_3"]) if m]
    grass = load(MAT_DIR + "/M_PH_grass")
    asphalt = load(MAT_DIR + "/M_PH_asphalt")
    dirt = load(MAT_DIR + "/M_PH_dirt")
    log("loaded trees={0} rocks={1} grass={2} asphalt={3}".format(len(trees), len(rocks), bool(grass), bool(asphalt)), lines)

    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP)
    actors = list(unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors())
    tree_i = 0
    rock_i = 0
    painted = 0
    for actor in actors:
        if actor.get_class().get_name() != "StaticMeshActor":
            continue
        label = actor.get_actor_label()
        comp = actor.static_mesh_component
        if label == "RoadTripTerrain" and grass:
            mark(actor)
            comp.set_material(0, grass)
            painted += 1
        elif label == "RoadTripRoad" and asphalt:
            mark(actor)
            current = comp.get_material(0)
            use = dirt if current and "Dirt" in current.get_name() and dirt else asphalt
            comp.set_material(0, use)
            painted += 1
        elif label in ("RoadTripSpawnPad", "RoadTripGasPad") and asphalt:
            mark(actor)
            comp.set_material(0, asphalt if label == "RoadTripSpawnPad" else dirt)
            painted += 1
        elif label == "RoadTripTree" and trees:
            mesh = trees[tree_i % len(trees)]
            tree_i += 1
            mark(actor)
            comp.set_static_mesh(mesh)
            height = 800.0
            try:
                height = mesh.get_bounds().box_extent.z * 2.0
            except Exception:
                pass
            scale = 1.0 if height < 1.0 else max(0.4, min(6.0, 860.0 / height))
            actor.set_actor_scale3d(unreal.Vector(scale, scale, scale))
        elif label == "RoadTripRock" and rocks:
            mesh = rocks[rock_i % len(rocks)]
            rock_i += 1
            mark(actor)
            comp.set_static_mesh(mesh)
            height = 120.0
            try:
                height = mesh.get_bounds().box_extent.z * 2.0
            except Exception:
                pass
            scale = 1.0 if height < 1.0 else max(0.4, min(8.0, 160.0 / height))
            actor.set_actor_scale3d(unreal.Vector(scale, scale, scale))

    # Verify one tree before save.
    for actor in actors:
        if actor.get_class().get_name() == "StaticMeshActor" and actor.get_actor_label() == "RoadTripTree":
            mesh = actor.static_mesh_component.static_mesh
            log("sample tree mesh={0}".format(mesh.get_name() if mesh else "None"), lines)
            break
    for actor in actors:
        if actor.get_class().get_name() == "StaticMeshActor" and actor.get_actor_label() == "RoadTripTerrain":
            mat = actor.static_mesh_component.get_material(0)
            log("sample terrain mat={0}".format(mat.get_name() if mat else "None"), lines)
            break

    saved = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    dirty = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    log("replace trees={0} rocks={1} painted={2} saved={3} dirty={4}".format(tree_i, rock_i, painted, saved, dirty), lines)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


replace()
