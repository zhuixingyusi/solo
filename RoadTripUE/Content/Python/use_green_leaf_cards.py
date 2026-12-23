import unreal

MAT_DIR = "/Game/RoadTrip/Materials"
TEX_DIR = "/Game/RoadTrip/Textures"
NATURE_DIR = "/Game/RoadTrip/Nature"
OUT = unreal.Paths.project_saved_dir() + "green-leaf-cards.txt"


def make(name, texture):
    path = MAT_DIR + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_asset(path)
    factory = unreal.MaterialFactoryNew()
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, MAT_DIR, unreal.Material, factory)
    sample = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -320, 0)
    sample.set_editor_property("texture", texture)
    unreal.MaterialEditingLibrary.connect_material_property(sample, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    mat.set_editor_property("two_sided", True)
    # These leaf cards store the cutout in the color texture's dark background, not always in alpha.
    unreal.MaterialEditingLibrary.connect_material_property(sample, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
    unreal.MaterialEditingLibrary.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(path)
    return mat


def main():
    green = unreal.load_asset(TEX_DIR + "/T_Leaves_NormalTree_C")
    twisted = unreal.load_asset(TEX_DIR + "/T_Leaves_TwistedTree_C") or green
    leaf = make("M_LeafGreen", green)
    twist = make("M_LeafTwistedGreen", twisted)
    lines = []
    for i in range(1, 6):
        mesh = unreal.load_asset(NATURE_DIR + "/CommonTree_{0}".format(i))
        if mesh:
            mesh.set_material(1, leaf)
            unreal.EditorAssetLibrary.save_asset(mesh.get_path_name())
            lines.append("CommonTree_{0}".format(i))
    for i in range(1, 6):
        mesh = unreal.load_asset(NATURE_DIR + "/TwistedTree_{0}".format(i))
        if mesh:
            mesh.set_material(1, twist)
            unreal.EditorAssetLibrary.save_asset(mesh.get_path_name())
            lines.append("TwistedTree_{0}".format(i))
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


main()
