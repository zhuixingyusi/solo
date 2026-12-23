import unreal

OUT = unreal.Paths.project_saved_dir() + "tree-mats.txt"
lines = []
for name in ["CommonTree_1", "Pine_1", "TwistedTree_1", "Bush_Common"]:
    mesh = unreal.load_asset("/Game/RoadTrip/Nature/" + name)
    if not mesh:
        lines.append(name + " missing")
        continue
    mats = mesh.get_editor_property("static_materials")
    lines.append("{0} slots={1}".format(name, len(mats) if mats else 0))
    for i, slot in enumerate(mats or []):
        mat = slot.get_editor_property("material_interface")
        slot_name = slot.get_editor_property("material_slot_name")
        tex_name = ""
        if mat:
            try:
                # Material or MIC
                if mat.get_class().get_name() == "MaterialInstanceConstant":
                    parent = mat.get_editor_property("parent")
                    tex_name = "MIC parent={0}".format(parent.get_name() if parent else "None")
                else:
                    tex_name = mat.get_class().get_name()
            except Exception as exc:
                tex_name = str(exc)
        lines.append("  {0} slot={1} mat={2} {3}".format(i, slot_name, mat.get_name() if mat else "None", tex_name))

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
