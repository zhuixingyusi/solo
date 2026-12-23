import unreal

OUT_DIR = unreal.Paths.project_saved_dir() + "texexport/"
unreal.SystemLibrary.execute_console_command(None, "")  # keep import side effects quiet
import os
os.makedirs(OUT_DIR, exist_ok=True)

for name in ["T_Leaves_NormalTree_C", "T_Leaves", "T_Leaf_Pine_C", "T_Bark_NormalTree"]:
    tex = unreal.load_asset("/Game/RoadTrip/Textures/" + name)
    task = unreal.AssetExportTask()
    task.object = tex
    task.filename = OUT_DIR + name + ".png"
    task.automated = True
    task.replace_identical = True
    task.prompt = False
    ok = unreal.Exporter.run_asset_export_task(task)
    unreal.log("export {0} {1}".format(name, ok))

mat = unreal.load_asset("/Game/RoadTrip/Materials/M_NatureLeaf")
lines = ["mat={0}".format(mat.get_name() if mat else "None")]
if mat:
    try:
        lines.append("blend={0}".format(mat.get_editor_property("blend_mode")))
    except Exception as exc:
        lines.append(str(exc))
with open(unreal.Paths.project_saved_dir() + "export-leaf.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
