import os
import unreal

MAP = "/Game/RoadTrip/Maps/Lvl_RoadTrip"
OUT = os.path.join(unreal.Paths.project_saved_dir(), "dress-diagnose.txt")


def main():
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP)
    actors = list(unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors())
    lines = ["actors={0}".format(len(actors))]
    counts = {}
    samples = []
    for actor in actors:
        cls = actor.get_class().get_name()
        try:
            label = actor.get_actor_label()
        except Exception as exc:
            label = "ERR:{0}".format(exc)
        counts[label] = counts.get(label, 0) + 1
        if cls == "StaticMeshActor" and len(samples) < 40:
            mesh_name = ""
            mat_name = ""
            try:
                comp = actor.static_mesh_component
                mesh_name = comp.static_mesh.get_name() if comp.static_mesh else "None"
                mat = comp.get_material(0)
                mat_name = mat.get_name() if mat else "None"
            except Exception as exc:
                mesh_name = "ERR:{0}".format(exc)
            loc = actor.get_actor_location()
            samples.append("{0} | {1} | mesh={2} | mat={3} | loc=({4:.0f},{5:.0f},{6:.0f})".format(
                label, cls, mesh_name, mat_name, loc.x, loc.y, loc.z
            ))
    lines.append("label counts:")
    for label, count in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:40]:
        lines.append("  {0} x{1}".format(label, count))
    lines.append("samples:")
    lines.extend(samples)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    unreal.log("RoadTripFix wrote diagnose")


main()
