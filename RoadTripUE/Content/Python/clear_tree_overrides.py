import unreal

MAP = "/Game/RoadTrip/Maps/Lvl_RoadTrip"
OUT = unreal.Paths.project_saved_dir() + "clear-overrides.txt"


def clear():
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP)
    actors = list(unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors())
    cleared = 0
    for actor in actors:
        if actor.get_class().get_name() != "StaticMeshActor":
            continue
        label = actor.get_actor_label()
        if label not in ("RoadTripTree", "RoadTripRock", "RoadTripBush", "RoadTripGrass"):
            continue
        actor.modify()
        comp = actor.static_mesh_component
        comp.modify()
        count = 1
        try:
            count = max(1, comp.get_num_materials())
        except Exception:
            pass
        for i in range(count):
            comp.set_material(i, None)
        cleared += 1
    saved = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    dirty = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    sample = "none"
    for actor in actors:
        if actor.get_class().get_name() == "StaticMeshActor" and actor.get_actor_label() == "RoadTripTree":
            mat = actor.static_mesh_component.get_material(0)
            mesh = actor.static_mesh_component.static_mesh
            sample = "mesh={0} mat={1}".format(mesh.get_name() if mesh else "None", mat.get_name() if mat else "None")
            break
    terrain = "none"
    for actor in actors:
        if actor.get_class().get_name() == "StaticMeshActor" and actor.get_actor_label() == "RoadTripTerrain":
            mat = actor.static_mesh_component.get_material(0)
            terrain = mat.get_name() if mat else "None"
            break
    text = "cleared={0} saved={1} dirty={2} {3} terrain={4}".format(cleared, saved, dirty, sample, terrain)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    unreal.log(text)


clear()
