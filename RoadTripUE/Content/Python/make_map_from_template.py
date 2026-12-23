import unreal

src = "/Game/VehicleTemplate/Maps/Lvl_VehicleBasic"
dst = "/Game/RoadTrip/Maps/Lvl_RoadTrip"

if unreal.EditorAssetLibrary.does_asset_exist(dst):
    unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
    unreal.EditorAssetLibrary.delete_asset(dst)

loaded = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(src)
unreal.log("RoadTrip load template {0}".format(loaded))
world = unreal.EditorLevelLibrary.get_editor_world()
saved = unreal.EditorLoadingAndSavingUtils.save_map(world, dst)
unreal.log("RoadTrip saved template copy {0}".format(saved))
