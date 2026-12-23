import unreal

OUT = unreal.Paths.project_saved_dir() + "leaf-slot.txt"
lines = []
mesh = unreal.load_asset("/Game/RoadTrip/Nature/CommonTree_1")
lines.append("mesh slot1={0}".format(mesh.get_material(1).get_name() if mesh and mesh.get_material(1) else "None"))
mat = unreal.load_asset("/Game/RoadTrip/Materials/M_LeafAtlas")
lines.append("atlas={0}".format(mat.get_name() if mat else "None"))
if mat:
    lines.append("blend={0}".format(mat.get_editor_property("blend_mode")))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/Game/RoadTrip/Maps/Lvl_RoadTrip")
for actor in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    if actor.get_class().get_name() == "StaticMeshActor" and actor.get_actor_label() == "RoadTripTree":
        comp = actor.static_mesh_component
        m0 = comp.get_material(0)
        m1 = comp.get_material(1)
        lines.append("actor mats={0},{1}".format(m0.get_name() if m0 else "None", m1.get_name() if m1 else "None"))
        break
    if actor.get_class().get_name() == "StaticMeshActor" and actor.get_actor_label() == "RoadTripTerrain":
        mat = actor.static_mesh_component.get_material(0)
        lines.append("terrain={0}".format(mat.get_name() if mat else "None"))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
