import unreal

TEX_DIR = "/Game/RoadTrip/Textures"
MAT_DIR = "/Game/RoadTrip/Materials"
NATURE_DIR = "/Game/RoadTrip/Nature"
OUT = unreal.Paths.project_saved_dir() + "fix-leaf-textures.txt"


def set_color(path):
    tex = unreal.load_asset(path)
    if not tex:
        return False
    tex.set_editor_property("srgb", True)
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
    unreal.EditorAssetLibrary.save_asset(path)
    return True


def rebuild(name, texture, masked):
    path = MAT_DIR + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    factory = unreal.MaterialFactoryNew()
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, MAT_DIR, unreal.Material, factory)
    sample = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -320, 0)
    sample.set_editor_property("texture", texture)
    unreal.MaterialEditingLibrary.connect_material_property(sample, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    if masked:
        mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        mat.set_editor_property("two_sided", True)
        unreal.MaterialEditingLibrary.connect_material_property(sample, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
    unreal.MaterialEditingLibrary.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(path)
    return mat


def assign(mesh_name, bark, leaves):
    mesh = unreal.load_asset(NATURE_DIR + "/" + mesh_name)
    if not mesh:
        return
    mats = mesh.get_editor_property("static_materials")
    for i, slot in enumerate(mats or []):
        slot_name = str(slot.get_editor_property("material_slot_name")).lower()
        chosen = leaves if i > 0 or any(k in slot_name for k in ("leaf", "leaves", "grass", "flower")) else bark
        mesh.set_material(i, chosen)
    unreal.EditorAssetLibrary.save_asset(mesh.get_path_name())


def main():
    lines = []
    for name in [
        "T_Leaves_NormalTree", "T_Leaves_NormalTree_C", "T_Leaves_TwistedTree", "T_Leaves_TwistedTree_C",
        "T_Leaf_Pine", "T_Leaf_Pine_C", "T_Leaves", "T_Leaves_GiantPine_C", "T_Grass", "T_Flowers",
        "T_Bark_NormalTree", "T_Bark_TwistedTree", "T_Bark_DeadTree",
    ]:
        ok = set_color(TEX_DIR + "/" + name)
        lines.append("{0} color={1}".format(name, ok))

    leaf = unreal.load_asset(TEX_DIR + "/T_Leaves_NormalTree_C") or unreal.load_asset(TEX_DIR + "/T_Leaves")
    pine = unreal.load_asset(TEX_DIR + "/T_Leaf_Pine_C") or unreal.load_asset(TEX_DIR + "/T_Leaf_Pine") or leaf
    bark = unreal.load_asset(TEX_DIR + "/T_Bark_NormalTree")
    twisted = unreal.load_asset(TEX_DIR + "/T_Leaves_TwistedTree_C") or leaf
    bark_mat = rebuild("M_NatureBark", bark, False)
    leaf_mat = rebuild("M_NatureLeaf", leaf, True)
    pine_mat = rebuild("M_NaturePine", pine, True)
    twisted_mat = rebuild("M_NatureTwisted", twisted, True)

    for i in range(1, 6):
        assign("CommonTree_{0}".format(i), bark_mat, leaf_mat)
        assign("Pine_{0}".format(i), bark_mat, pine_mat)
    for i in range(1, 4):
        assign("TwistedTree_{0}".format(i), bark_mat, twisted_mat)

    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    lines.append("leaf materials rebuilt")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


main()
