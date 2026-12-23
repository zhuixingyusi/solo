import unreal

MAP = "/Game/RoadTrip/Maps/Lvl_RoadTrip"
OUT = unreal.Paths.project_saved_dir() + "actor-mats.txt"
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP)
actors = list(unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors())
lines = []
shown = 0
for actor in actors:
    if actor.get_class().get_name() != "StaticMeshActor":
        continue
    if actor.get_actor_label() != "RoadTripTree":
        continue
    comp = actor.static_mesh_component
    mesh = comp.static_mesh
    mats = []
    try:
        count = comp.get_num_materials()
    except Exception:
        count = 2
    for i in range(count):
        mat = comp.get_material(i)
        mats.append(mat.get_name() if mat else "None")
    lines.append("{0} mesh={1} mats={2}".format(actor.get_name(), mesh.get_name() if mesh else "None", ",".join(mats)))
    shown += 1
    if shown >= 12:
        break
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
