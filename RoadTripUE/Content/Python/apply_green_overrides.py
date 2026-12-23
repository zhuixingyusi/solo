import unreal

MAP = "/Game/RoadTrip/Maps/Lvl_RoadTrip"
OUT = unreal.Paths.project_saved_dir() + "apply-green.txt"
leaf = unreal.load_asset("/Game/RoadTrip/Materials/M_LeafGreen")
pine = unreal.load_asset("/Game/RoadTrip/Materials/M_PineLeaf")
bark = unreal.load_asset("/Game/RoadTrip/Materials/M_BarkColor")
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP)
changed = 0
sample = ""
for actor in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    if actor.get_class().get_name() != "StaticMeshActor" or actor.get_actor_label() != "RoadTripTree":
        continue
    actor.modify()
    comp = actor.static_mesh_component
    comp.modify()
    mesh_name = comp.static_mesh.get_name() if comp.static_mesh else ""
    comp.set_material(0, bark)
    comp.set_material(1, pine if mesh_name.startswith("Pine") else leaf)
    changed += 1
    if not sample:
        m1 = comp.get_material(1)
        sample = "{0} slot1={1}".format(mesh_name, m1.get_name() if m1 else "None")
saved = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
dirty = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
text = "changed={0} saved={1} dirty={2} {3}".format(changed, saved, dirty, sample)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(text)
