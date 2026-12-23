import math
import os
import unreal

MAP = "/Game/RoadTrip/Maps/Lvl_RoadTrip"
TEX_DIR = "/Game/RoadTrip/Textures"
MAT_DIR = "/Game/RoadTrip/Materials"
NATURE_DIR = "/Game/RoadTrip/Nature"
SRC = os.path.join(unreal.Paths.project_dir(), "SourceAssets")
PH = os.path.join(SRC, "PolyHaven")
NATURE_SRC = os.path.join(SRC, "StylizedNature")

TREE_NAMES = [
    "CommonTree_1", "CommonTree_2", "CommonTree_3", "CommonTree_4", "CommonTree_5",
    "Pine_1", "Pine_2", "Pine_3", "Pine_4", "Pine_5",
    "TwistedTree_1", "TwistedTree_2", "TwistedTree_3",
]
ROCK_NAMES = ["Rock_Medium_1", "Rock_Medium_2", "Rock_Medium_3"]
BUSH_NAMES = ["Bush_Common", "Bush_Common_Flowers"]
GRASS_NAMES = ["Grass_Common_Tall", "Grass_Wispy_Tall", "Grass_Common_Short"]


def log(msg):
    unreal.log("RoadTripDress {0}".format(msg))


def ensure_dir(path):
    if not unreal.EditorAssetLibrary.does_directory_exist(path):
        unreal.EditorAssetLibrary.make_directory(path)


def import_file(filename, dest_path, dest_name):
    task = unreal.AssetImportTask()
    task.filename = filename
    task.destination_path = dest_path
    task.destination_name = dest_name
    task.automated = True
    task.save = True
    task.replace_existing = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    asset_path = dest_path + "/" + dest_name
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        return unreal.load_asset(asset_path)
    log("import missed {0}".format(filename))
    return None


def import_texture(filename, dest_name, srgb, normal=False):
    tex = import_file(filename, TEX_DIR, dest_name)
    if not tex:
        return None
    try:
        tex.set_editor_property("srgb", srgb)
        if normal:
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        elif not srgb:
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        unreal.EditorAssetLibrary.save_asset(TEX_DIR + "/" + dest_name)
    except Exception as exc:
        log("texture setup failed {0}: {1}".format(dest_name, exc))
    return tex


def make_pbr_material(name, diff, normal, rough, tiling, world_aligned=False, mask_from_alpha=False):
    ensure_dir(MAT_DIR)
    path = MAT_DIR + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    factory = unreal.MaterialFactoryNew()
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, MAT_DIR, unreal.Material, factory)
    if world_aligned:
        world = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -780, 0)
        mask = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -560, 0)
        mask.set_editor_property("r", True)
        mask.set_editor_property("g", True)
        mask.set_editor_property("b", False)
        mask.set_editor_property("a", False)
        unreal.MaterialEditingLibrary.connect_material_expressions(world, "", mask, "")
        scale = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionConstant, -560, 140)
        scale.set_editor_property("r", 1.0 / float(tiling))
        uv = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionMultiply, -360, 0)
        unreal.MaterialEditingLibrary.connect_material_expressions(mask, "", uv, "A")
        unreal.MaterialEditingLibrary.connect_material_expressions(scale, "", uv, "B")
    else:
        uv = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -560, 0)
        uv.set_editor_property("u_tiling", float(tiling))
        uv.set_editor_property("v_tiling", float(tiling))

    base = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -140, -80)
    base.set_editor_property("texture", diff)
    unreal.MaterialEditingLibrary.connect_material_expressions(uv, "", base, "UVs")
    unreal.MaterialEditingLibrary.connect_material_property(base, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)

    if normal:
        nrm = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -140, 140)
        nrm.set_editor_property("texture", normal)
        nrm.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        unreal.MaterialEditingLibrary.connect_material_expressions(uv, "", nrm, "UVs")
        unreal.MaterialEditingLibrary.connect_material_property(nrm, "RGB", unreal.MaterialProperty.MP_NORMAL)

    if rough:
        rg = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -140, 340)
        rg.set_editor_property("texture", rough)
        rg.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        unreal.MaterialEditingLibrary.connect_material_expressions(uv, "", rg, "UVs")
        unreal.MaterialEditingLibrary.connect_material_property(rg, "R", unreal.MaterialProperty.MP_ROUGHNESS)

    if mask_from_alpha:
        mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        unreal.MaterialEditingLibrary.connect_material_property(base, "A", unreal.MaterialProperty.MP_OPACITY_MASK)

    unreal.MaterialEditingLibrary.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(path)
    return mat


def import_nature_textures():
    tex_src = os.path.join(NATURE_SRC, "Textures")
    imported = {}
    if not os.path.isdir(tex_src):
        return imported
    for name in os.listdir(tex_src):
        if not name.lower().endswith(".png"):
            continue
        stem = os.path.splitext(name)[0]
        normal = "normal" in stem.lower()
        imported[stem] = import_texture(os.path.join(tex_src, name), "T_" + stem, not normal, normal)
    return imported


def import_fbx(name):
    fbx = os.path.join(NATURE_SRC, "FBX", name + ".fbx")
    if not os.path.isfile(fbx):
        log("missing fbx {0}".format(name))
        return None
    task = unreal.AssetImportTask()
    task.filename = fbx
    task.destination_path = NATURE_DIR
    task.destination_name = name
    task.automated = True
    task.save = True
    task.replace_existing = True
    options = unreal.FbxImportUI()
    options.import_mesh = True
    options.import_textures = True
    options.import_materials = True
    options.import_as_skeletal = False
    options.static_mesh_import_data.set_editor_property("combine_meshes", True)
    options.static_mesh_import_data.set_editor_property("auto_generate_collision", True)
    options.static_mesh_import_data.set_editor_property("convert_scene", True)
    task.options = options
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    path = NATURE_DIR + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        mesh = unreal.load_asset(path)
        try:
            bounds = mesh.get_bounds()
            log("mesh {0} extent=({1:.1f},{2:.1f},{3:.1f})".format(
                name, bounds.box_extent.x, bounds.box_extent.y, bounds.box_extent.z
            ))
        except Exception as exc:
            log("bounds failed {0}: {1}".format(name, exc))
        return mesh
    log("fbx import missed {0}".format(name))
    return None


def fix_leaf_materials():
    assets = unreal.EditorAssetLibrary.list_assets(NATURE_DIR, True, False)
    for path in assets:
        asset = unreal.load_asset(path)
        if not asset or asset.get_class().get_name() not in ("Material", "MaterialInstanceConstant"):
            continue
        name = asset.get_name().lower()
        if "leaf" not in name and "grass" not in name and "flower" not in name and "bush" not in name:
            continue
        try:
            if asset.get_class().get_name() == "Material":
                asset.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
                asset.set_editor_property("two_sided", True)
                unreal.MaterialEditingLibrary.recompile_material(asset)
            unreal.EditorAssetLibrary.save_asset(path)
            log("masked {0}".format(path))
        except Exception as exc:
            log("mask failed {0}: {1}".format(path, exc))


def mesh_scale_for(mesh, target_height):
    try:
        height = mesh.get_bounds().box_extent.z * 2.0
    except Exception:
        height = 0.0
    if height < 1.0:
        return 1.0
    return max(0.2, min(8.0, target_height / height))


def clear_overrides(comp):
    try:
        count = comp.get_num_materials()
    except Exception:
        count = 1
    for i in range(max(1, count)):
        try:
            comp.set_material(i, None)
        except Exception:
            pass


def dress():
    log("dress start")
    ensure_dir(TEX_DIR)
    ensure_dir(MAT_DIR)
    ensure_dir(NATURE_DIR)

    packs = {
        "asphalt": ("clean_asphalt", 400.0, False),
        "grass": ("leafy_grass", 350.0, True),
        "dirt": ("dirt", 280.0, False),
        "sand": ("coast_sand_01", 420.0, True),
        "rock": ("rock_face", 500.0, True),
    }
    mats = {}
    for key, (stem, tiling, world) in packs.items():
        diff = import_texture(os.path.join(PH, stem + "_diff_2k.jpg"), "T_" + stem + "_D", True, False)
        normal = import_texture(os.path.join(PH, stem + "_nor_gl_2k.jpg"), "T_" + stem + "_N", False, True)
        rough = import_texture(os.path.join(PH, stem + "_rough_2k.jpg"), "T_" + stem + "_R", False, False)
        mats[key] = make_pbr_material("M_PH_" + key, diff, normal, rough, tiling, world_aligned=world)
        log("material {0}".format(key))

    import_nature_textures()
    trees = [m for m in (import_fbx(n) for n in TREE_NAMES) if m]
    rocks = [m for m in (import_fbx(n) for n in ROCK_NAMES) if m]
    bushes = [m for m in (import_fbx(n) for n in BUSH_NAMES) if m]
    grasses = [m for m in (import_fbx(n) for n in GRASS_NAMES) if m]
    fix_leaf_materials()
    if not trees:
        log("no trees imported")
        return

    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP)
    actors = list(unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors())
    tree_i = 0
    rock_i = 0
    painted = 0
    for actor in actors:
        label = ""
        try:
            label = actor.get_actor_label()
        except Exception:
            continue
        cls = actor.get_class().get_name()
        if label == "RoadTripTerrain" and cls == "StaticMeshActor":
            actor.static_mesh_component.set_material(0, mats["grass"])
            painted += 1
        elif label == "RoadTripRoad" and cls == "StaticMeshActor":
            actor.static_mesh_component.set_material(0, mats["asphalt"])
            painted += 1
        elif label in ("RoadTripGasPad", "RoadTripViewpoint") and cls == "StaticMeshActor":
            actor.static_mesh_component.set_material(0, mats["dirt"])
            painted += 1
        elif label == "RoadTripTree" and cls == "StaticMeshActor":
            mesh = trees[tree_i % len(trees)]
            tree_i += 1
            comp = actor.static_mesh_component
            comp.set_static_mesh(mesh)
            clear_overrides(comp)
            scale = mesh_scale_for(mesh, 780.0 + (tree_i % 5) * 70.0)
            actor.set_actor_scale3d(unreal.Vector(scale, scale, scale))
            actor.set_actor_enable_collision(True)
        elif label == "RoadTripRock" and cls == "StaticMeshActor" and rocks:
            mesh = rocks[rock_i % len(rocks)]
            rock_i += 1
            comp = actor.static_mesh_component
            comp.set_static_mesh(mesh)
            clear_overrides(comp)
            scale = mesh_scale_for(mesh, 140.0 + (rock_i % 4) * 30.0)
            actor.set_actor_scale3d(unreal.Vector(scale, scale, scale * 0.8))

    # Roadside bushes and grass, kept off the driving surface.
    extra = 0
    roads = [a for a in actors if a.get_class().get_name() == "StaticMeshActor" and a.get_actor_label() == "RoadTripRoad"]
    for i, road in enumerate(roads):
        if i % 3 != 0:
            continue
        loc = road.get_actor_location()
        yaw = road.get_actor_rotation().yaw
        rad = math.radians(yaw)
        side = 1.0 if (i // 3) % 2 == 0 else -1.0
        rx = -math.sin(rad)
        ry = math.cos(rad)
        for mesh_list, dist, height, tag in (
            (bushes, 980.0, 160.0, "RoadTripBush"),
            (grasses, 820.0, 70.0, "RoadTripGrass"),
        ):
            if not mesh_list:
                continue
            mesh = mesh_list[extra % len(mesh_list)]
            scale = mesh_scale_for(mesh, height)
            actor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
                unreal.StaticMeshActor,
                unreal.Vector(loc.x + rx * dist * side, loc.y + ry * dist * side, loc.z),
                unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw + extra * 37.0),
            )
            if not actor:
                continue
            actor.set_actor_label(tag)
            try:
                actor.set_editor_property("is_spatially_loaded", False)
            except Exception:
                pass
            actor.static_mesh_component.set_static_mesh(mesh)
            actor.set_actor_scale3d(unreal.Vector(scale, scale, scale))
            actor.set_actor_enable_collision(False)
            extra += 1

    saved = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    dirty = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    log("dress done trees={0} rocks={1} extras={2} painted={3} saved={4} dirty={5}".format(
        tree_i, rock_i, extra, painted, saved, dirty
    ))


dress()
