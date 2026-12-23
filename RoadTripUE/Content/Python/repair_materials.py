import unreal

TEX_DIR = "/Game/RoadTrip/Textures"
MAT_DIR = "/Game/RoadTrip/Materials"
NATURE_DIR = "/Game/RoadTrip/Nature"
MAP = "/Game/RoadTrip/Maps/Lvl_RoadTrip"
OUT = unreal.Paths.project_saved_dir() + "repair-materials.txt"


def load(path):
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_asset(path)
    return None


def make_color(name, texture, masked):
    path = MAT_DIR + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        mat = unreal.load_asset(path)
    else:
        factory = unreal.MaterialFactoryNew()
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, MAT_DIR, unreal.Material, factory)
    # Clear old expressions by rebuilding connections on a fresh asset name only.
    sample = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -320, 0)
    sample.set_editor_property("texture", texture)
    unreal.MaterialEditingLibrary.connect_material_property(sample, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    if masked:
        mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        mat.set_editor_property("two_sided", True)
        unreal.MaterialEditingLibrary.connect_material_property(sample, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
    else:
        mat.set_editor_property("two_sided", False)
    unreal.MaterialEditingLibrary.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(path)
    return mat


def make_pbr(name, diff, normal, rough, tiling, world_aligned):
    path = MAT_DIR + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        # Leave the broken asset and write a new one beside it.
        name = name + "B"
        path = MAT_DIR + "/" + name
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

    nrm = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -140, 140)
    nrm.set_editor_property("texture", normal)
    nrm.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    unreal.MaterialEditingLibrary.connect_material_expressions(uv, "", nrm, "UVs")
    unreal.MaterialEditingLibrary.connect_material_property(nrm, "RGB", unreal.MaterialProperty.MP_NORMAL)

    rg = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -140, 340)
    rg.set_editor_property("texture", rough)
    rg.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    unreal.MaterialEditingLibrary.connect_material_expressions(uv, "", rg, "UVs")
    unreal.MaterialEditingLibrary.connect_material_property(rg, "R", unreal.MaterialProperty.MP_ROUGHNESS)

    unreal.MaterialEditingLibrary.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(path)
    return mat


def repair():
    lines = []
    for stem in ["clean_asphalt", "leafy_grass", "dirt", "coast_sand_01", "rock_face"]:
        rough = load(TEX_DIR + "/T_" + stem + "_R")
        if rough:
            rough.set_editor_property("srgb", False)
            rough.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
            unreal.EditorAssetLibrary.save_asset(TEX_DIR + "/T_" + stem + "_R")
            lines.append("rough masks " + stem)

    mats = {}
    specs = {
        "asphalt": ("clean_asphalt", 8.0, False),
        "grass": ("leafy_grass", 350.0, True),
        "dirt": ("dirt", 6.0, False),
    }
    for key, (stem, tiling, world) in specs.items():
        mats[key] = make_pbr(
            "M_PH_" + key,
            load(TEX_DIR + "/T_" + stem + "_D"),
            load(TEX_DIR + "/T_" + stem + "_N"),
            load(TEX_DIR + "/T_" + stem + "_R"),
            tiling,
            world,
        )
        lines.append("made " + mats[key].get_name())

    leaf_tex = load(TEX_DIR + "/T_Leaves")
    pine_tex = load(TEX_DIR + "/T_Leaf_Pine_C")
    bark_tex = load(TEX_DIR + "/T_Bark_NormalTree")
    leaf = make_color("M_LeafAtlas", leaf_tex, True)
    pine = make_color("M_PineLeaf", pine_tex, True)
    bark = make_color("M_BarkColor", bark_tex, False)
    lines.append("leaf materials ready")

    for i in range(1, 6):
        for prefix, leaf_mat in (("CommonTree_", leaf), ("Pine_", pine), ("TwistedTree_", leaf)):
            mesh = load(NATURE_DIR + "/{0}{1}".format(prefix, i))
            if not mesh:
                continue
            mesh.set_material(0, bark)
            mesh.set_material(1, leaf_mat)
            unreal.EditorAssetLibrary.save_asset(mesh.get_path_name())

    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP)
    actors = list(unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors())
    painted = 0
    for actor in actors:
        if actor.get_class().get_name() != "StaticMeshActor":
            continue
        label = actor.get_actor_label()
        comp = actor.static_mesh_component
        if label == "RoadTripTerrain":
            actor.modify()
            comp.modify()
            comp.set_material(0, mats["grass"])
            painted += 1
        elif label == "RoadTripRoad":
            actor.modify()
            comp.modify()
            current = comp.get_material(0)
            use_dirt = current and ("dirt" in current.get_name().lower())
            comp.set_material(0, mats["dirt"] if use_dirt else mats["asphalt"])
            painted += 1
        elif label in ("RoadTripTree", "RoadTripRock", "RoadTripBush", "RoadTripGrass"):
            actor.modify()
            comp.modify()
            try:
                count = max(1, comp.get_num_materials())
            except Exception:
                count = 2
            for i in range(count):
                comp.set_material(i, None)

    saved = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    dirty = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    lines.append("painted={0} saved={1} dirty={2}".format(painted, saved, dirty))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


repair()
