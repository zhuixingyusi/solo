import unreal

MAT_DIR = "/Game/RoadTrip/Materials"
NATURE_DIR = "/Game/RoadTrip/Nature"
OUT = unreal.Paths.project_saved_dir() + "force-green.txt"
lines = []

mat = unreal.load_asset(MAT_DIR + "/M_NatureLeaf")
if mat:
    lines.append("class={0}".format(mat.get_class().get_name()))
    try:
        exprs = unreal.MaterialEditingLibrary.get_material_expressions(mat) if hasattr(unreal.MaterialEditingLibrary, "get_material_expressions") else []
        lines.append("expr_count={0}".format(len(list(exprs)) if exprs else "unknown"))
    except Exception as exc:
        lines.append("expr err {0}".format(exc))
    # Recreate as a constant green masked material so leaf cards cannot sample the wrong atlas.
    unreal.EditorAssetLibrary.delete_asset(MAT_DIR + "/M_NatureLeaf")

factory = unreal.MaterialFactoryNew()
leaf = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_NatureLeaf", MAT_DIR, unreal.Material, factory)
col = unreal.MaterialEditingLibrary.create_material_expression(leaf, unreal.MaterialExpressionConstant3Vector, -300, 0)
col.set_editor_property("constant", unreal.LinearColor(0.18, 0.48, 0.12, 1.0))
unreal.MaterialEditingLibrary.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
leaf.set_editor_property("two_sided", True)
unreal.MaterialEditingLibrary.recompile_material(leaf)
unreal.EditorAssetLibrary.save_asset(MAT_DIR + "/M_NatureLeaf")

for name in ["CommonTree_1", "CommonTree_2", "CommonTree_3", "CommonTree_4", "CommonTree_5",
             "Pine_1", "Pine_2", "Pine_3", "Pine_4", "Pine_5",
             "TwistedTree_1", "TwistedTree_2", "TwistedTree_3"]:
    mesh = unreal.load_asset(NATURE_DIR + "/" + name)
    if not mesh:
        continue
    mesh.set_material(1, leaf)
    unreal.EditorAssetLibrary.save_asset(mesh.get_path_name())
    lines.append("set {0} slot1={1}".format(name, mesh.get_material(1).get_name()))

unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
