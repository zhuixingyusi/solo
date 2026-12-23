import unreal

src = "/Game/VehicleTemplate/Maps/Lvl_VehicleBasic"
dst = "/Game/RoadTrip/Maps/Lvl_RoadTrip"

if unreal.EditorAssetLibrary.does_asset_exist(dst):
    unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
    unreal.EditorAssetLibrary.delete_asset(dst)

loaded = unreal.EditorLevelLibrary.load_level(src)
unreal.log("RoadTrip load template {0}".format(loaded))
world = unreal.EditorLevelLibrary.get_editor_world()
saved = unreal.EditorLoadingAndSavingUtils.save_map(world, dst)
unreal.log("RoadTrip saved template copy {0}".format(saved))

world = unreal.EditorLevelLibrary.get_editor_world()
count = 0
for actor in unreal.EditorLevelLibrary.get_all_level_actors():
    if actor.get_class().get_name() == "Landscape":
        origin, extent = actor.get_actor_bounds(False)
        unreal.log("RoadTrip landscape origin={0} extent={1}".format(origin, extent))
        count += 1
unreal.log("RoadTrip landscapes={0} actors={1}".format(count, len(unreal.EditorLevelLibrary.get_all_level_actors())))
