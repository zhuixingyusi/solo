import unreal

MAP = "/Game/RoadTrip/Maps/Lvl_RoadTrip"
NATURE_DIR = "/Game/RoadTrip/Nature"
TEX_DIR = "/Game/RoadTrip/Textures"
MAT_DIR = "/Game/RoadTrip/Materials"


def log(msg):
    unreal.log("RoadTripFix {0}".format(msg))


def load(path):
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_asset(path)
    return None


def ensure_color_material(name, texture, masked=False):
    path = MAT_DIR + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    factory = unreal.MaterialFactoryNew()
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, MAT_DIR, unreal.Material, factory)
    sample = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -320, 0)
    sample.set_editor_property("texture", texture)
    unreal.MaterialEditingLibrary.connect_material_property(sample, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    rough = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionConstant, -320, 180)
    rough.set_editor_property("r", 0.72)
    unreal.MaterialEditingLibrary.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    if masked:
        mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        mat.set_editor_property("two_sided", True)
        unreal.MaterialEditingLibrary.connect_material_property(sample, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
    unreal.MaterialEditingLibrary.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(path)
    return mat


def assign_mesh_materials(mesh, bark, leaves):
    if not mesh:
        return
    mats = mesh.get_editor_property("static_materials")
    log("mesh {0} slots={1}".format(mesh.get_name(), len(mats) if mats else 0))
    if not mats:
        mesh.set_material(0, bark)
        return
    for i, slot in enumerate(mats):
        slot_name = ""
        try:
            slot_name = str(slot.get_editor_property("material_slot_name")).lower()
        except Exception:
            slot_name = ""
        chosen = bark
        if any(k in slot_name for k in ("leaf", "leaves", "grass", "flower", "bush")):
            chosen = leaves
        elif i > 0 and leaves:
            chosen = leaves
        mesh.set_material(i, chosen)
        log("  slot {0} {1} -> {2}".format(i, slot_name, chosen.get_name() if chosen else "None"))
    unreal.EditorAssetLibrary.save_asset(mesh.get_path_name())


def fix():
    log("fix start")
    bark_tex = load(TEX_DIR + "/T_Bark_NormalTree")
    leaf_tex = load(TEX_DIR + "/T_Leaves_NormalTree_C") or load(TEX_DIR + "/T_Leaves_NormalTree") or load(TEX_DIR + "/T_Leaves")
    pine_tex = load(TEX_DIR + "/T_Leaf_Pine_C") or load(TEX_DIR + "/T_Leaf_Pine")
    rock_tex = load(TEX_DIR + "/T_Rocks_Diffuse")
    grass_tex = load(TEX_DIR + "/T_Grass")
    bush_tex = load(TEX_DIR + "/T_Leaves") or leaf_tex
    log("textures bark={0} leaf={1} pine={2} rock={3}".format(bool(bark_tex), bool(leaf_tex), bool(pine_tex), bool(rock_tex)))

    bark_mat = ensure_color_material("M_NatureBark", bark_tex, False) if bark_tex else None
    leaf_mat = ensure_color_material("M_NatureLeaf", leaf_tex, True) if leaf_tex else None
    pine_mat = ensure_color_material("M_NaturePine", pine_tex, True) if pine_tex else leaf_mat
    rock_mat = ensure_color_material("M_NatureRock", rock_tex, False) if rock_tex else None
    grass_mat = ensure_color_material("M_NatureGrass", grass_tex, True) if grass_tex else leaf_mat
    bush_mat = ensure_color_material("M_NatureBush", bush_tex, True) if bush_tex else leaf_mat

    trees = []
    for name in [
        "CommonTree_1", "CommonTree_2", "CommonTree_3", "CommonTree_4", "CommonTree_5",
        "Pine_1", "Pine_2", "Pine_3", "Pine_4", "Pine_5",
        "TwistedTree_1", "TwistedTree_2", "TwistedTree_3",
    ]:
        mesh = load(NATURE_DIR + "/" + name)
        if not mesh:
            continue
        leaves = pine_mat if name.startswith("Pine") else leaf_mat
        assign_mesh_materials(mesh, bark_mat, leaves)
        trees.append(mesh)

    rocks = []
    for name in ["Rock_Medium_1", "Rock_Medium_2", "Rock_Medium_3"]:
        mesh = load(NATURE_DIR + "/" + name)
        if mesh:
            assign_mesh_materials(mesh, rock_mat, rock_mat)
            rocks.append(mesh)

    for name, mat in (("Bush_Common", bush_mat), ("Bush_Common_Flowers", bush_mat),
                      ("Grass_Common_Tall", grass_mat), ("Grass_Wispy_Tall", grass_mat), ("Grass_Common_Short", grass_mat)):
        mesh = load(NATURE_DIR + "/" + name)
        if mesh and mat:
            assign_mesh_materials(mesh, mat, mat)

    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP)
    actors = list(unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors())
    labels = {}
    for actor in actors:
        try:
            label = actor.get_actor_label()
        except Exception:
            label = actor.get_name()
        labels[label] = labels.get(label, 0) + 1
    log("actor labels {0}".format(labels))

    grass = load(MAT_DIR + "/M_PH_grass")
    asphalt = load(MAT_DIR + "/M_PH_asphalt")
    tree_i = 0
    rock_i = 0
    painted = 0
    for actor in actors:
        try:
            label = actor.get_actor_label()
        except Exception:
            continue
        if actor.get_class().get_name() != "StaticMeshActor":
            continue
        comp = actor.static_mesh_component
        mesh_name = ""
        try:
            mesh_name = comp.static_mesh.get_name() if comp.static_mesh else ""
        except Exception:
            mesh_name = ""
        if label == "RoadTripTerrain" and grass:
            comp.set_material(0, grass)
            painted += 1
            log("terrain material set mesh={0}".format(mesh_name))
        elif label == "RoadTripRoad" and asphalt:
            comp.set_material(0, asphalt)
            painted += 1
        elif (label == "RoadTripTree" or mesh_name == "SM_RoadTripTree") and trees:
            mesh = trees[tree_i % len(trees)]
            tree_i += 1
            comp.set_static_mesh(mesh)
            scale = 1.0
            try:
                height = mesh.get_bounds().box_extent.z * 2.0
                if height > 1.0:
                    scale = max(0.4, min(6.0, 820.0 / height))
            except Exception:
                scale = 1.0
            actor.set_actor_scale3d(unreal.Vector(scale, scale, scale))
        elif (label == "RoadTripRock" or mesh_name == "SM_RoadTripRock") and rocks:
            mesh = rocks[rock_i % len(rocks)]
            rock_i += 1
            comp.set_static_mesh(mesh)

    saved = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    dirty = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    log("fix done trees={0} rocks={1} painted={2} saved={3} dirty={4}".format(tree_i, rock_i, painted, saved, dirty))


fix()
