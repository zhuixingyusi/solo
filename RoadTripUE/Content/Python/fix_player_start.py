import unreal

MAP = "/Game/RoadTrip/Maps/Lvl_RoadTrip"
mesh = unreal.load_asset("/Game/RoadTrip/Meshes/SM_RoadTripTerrain")
if mesh:
    try:
        body = mesh.get_editor_property("body_setup")
        unreal.log("RoadTrip body setup {0}".format(body))
        if body:
            body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            unreal.log("RoadTrip set complex collision")
    except Exception as exc:
        unreal.log("RoadTrip collision fix failed {0}".format(exc))
    unreal.EditorAssetLibrary.save_asset("/Game/RoadTrip/Meshes/SM_RoadTripTerrain")

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP)
for actor in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    label = actor.get_actor_label()
    if actor.get_class().get_name() == "PlayerStart":
        actor.set_actor_location(unreal.Vector(20000.0, 20250.0, 420.0), False, True)
        actor.modify()
        unreal.log("RoadTrip PlayerStart {0}".format(actor.get_actor_location()))
    if label == "RoadTripSpawnPad":
        actor.set_actor_enable_collision(False)
        actor.set_actor_hidden_in_game(True)
        actor.modify()
    if label == "RoadTripTerrain":
        comp = actor.static_mesh_component
        try:
            comp.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
        except Exception as exc:
            unreal.log("RoadTrip terrain collision enable failed {0}".format(exc))

saved_level = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
saved_dirty = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
unreal.log("RoadTrip collision save level={0} dirty={1}".format(saved_level, saved_dirty))
