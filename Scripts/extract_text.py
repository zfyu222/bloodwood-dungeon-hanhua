"""Extract addressable English text from the managed assembly and Unity scenes."""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copyfile

import UnityPy
from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator


PROJECT = Path(__file__).resolve().parents[1]
DATA = PROJECT / "Game/Bloodwood Dungeon_Data"
sys.path.insert(0, str(PROJECT.parents[1] / "Tools/localization"))
from workflow_resource_occurrences import export_occurrences, sha


UNITY_VERSION = "6000.3.9f1"
SCENE_FILES = ("globalgamemanagers.assets", "level0", "level1", "sharedassets0.assets", "sharedassets1.assets", "resources.assets")
VISIBLE_METHODS = {
    "displayWeaponsList", "displayWearablesList", "displayMiscList",
    "presentInventoryItem", "updateStatsView", "fight", "died", "failed",
    "getAttackString", "getOpponentDamageString", "getPlayerDamageString",
    "createFightInterfaces",
}
CHAPTERS = {
    "worldCreation_1": "序章与物品",
    "moragasDomainCreation": "莫拉加领地",
    "hecatasDomainCreation": "赫卡塔领地",
    "dungeonLevel1Creation": "地牢一层",
    "dungeonLevel2Creation": "地牢二层",
    "dungeonLevel3Creation": "地牢三层",
    "worldCreation_KingHraga": "赫拉加王路线",
}
INTERNAL_MARKERS = {
    "DYNAMIC", "DYNAMICAL", "FILL IN DYNAMICALLY", "[FILL IN DYNAMICALLY]",
    "[DETERMINED DYNAMICALLY]", "[FILL IN]", "[SET DYNAMICALLY]",
    "[TO BE SET DYNAMICALLY]", "death2",
}
LATIN = re.compile(r"[A-Za-z]")
PROMO_ROOT = re.compile(r"Capsule(?:Creation|_.*)|NewSteamCapsule_Ver1|AnnouncingVersion3_0|Icon|TABORT(?: \(\d+\))?")
SCENE_TEMPLATES = {"Button", "STANDARD BUTTON", "ProgressItem text"}


def script_node(obj, generator):
    script = obj.parse_as_object(check_read=False).m_Script.deref_parse_as_object()
    classname = f"{script.m_Namespace}.{script.m_ClassName}" if script.m_Namespace else script.m_ClassName
    return classname, generator.get_nodes_up(script.m_AssemblyName, classname)


def hierarchy(game_object):
    names = []
    while True:
        names.append(game_object.m_Name)
        transform = game_object.m_Component[0].component.deref_parse_as_object()
        if not transform.m_Father.m_PathID:
            return tuple(reversed(names))
        parent = transform.m_Father.deref_parse_as_object()
        game_object = parent.m_GameObject.deref_parse_as_object()


def managed_rows():
    data = json.loads((PROJECT / "Work/managed.json").read_text(encoding="utf-8"))
    for row in data:
        if row["type"] != "GameManager":
            continue
        method = row["method"]
        source = row["source"]
        if not LATIN.search(source) or source in INTERNAL_MARKERS:
            continue
        chapter = method.split(">", 1)[0].removeprefix("<") if method.startswith("<") else method
        if chapter in CHAPTERS:
            # Lowercase keys select artwork, sound, areas and mirror states.
            if re.fullmatch(r"[a-z][A-Za-z0-9_]*|A\d\d", source):
                continue
            if source == "This should never happen! 2024-04-18":
                continue
            yield dict(row, group=CHAPTERS[chapter], text_type="剧情、选项或物品")
        elif method == "posToOr":
            # Only the full direction names are display values.
            if source in {"northeast", "southeast", "southwest", "northwest"}:
                yield dict(row, group="光镜机关", text_type="动态显示")
        elif method in VISIBLE_METHODS or method.startswith(("<createFightInterfaces>", "<died>", "<failed>")):
            yield dict(row, group="运行时界面与战斗", text_type="动态显示")

def scene_rows(data_dir=DATA):
    environment = UnityPy.load(*(str(data_dir / name) for name in SCENE_FILES))
    generator = TypeTreeGenerator(UNITY_VERSION)
    generator.load_local_dll_folder(str(data_dir / "Managed"))
    nodes = {}
    for obj in environment.objects:
        if obj.type.name != "MonoBehaviour":
            continue
        pointer = obj.parse_as_object(check_read=False).m_Script
        if not pointer.m_PathID:
            continue
        script = pointer.deref_parse_as_object()
        name = script.m_ClassName
        if name not in {"TextMeshProUGUI", "GameManager"}:
            continue
        script_id = (script.m_AssemblyName, script.m_Namespace, name)
        if script_id not in nodes:
            nodes[script_id] = script_node(obj, generator)[1]
        node = nodes[script_id]
        data = obj.parse_as_dict(node)
        if name == "TextMeshProUGUI":
            game_object = obj.assets_file.objects[data["m_GameObject"]["m_PathID"]].parse_as_object()
            path = hierarchy(game_object)
            if any(PROMO_ROOT.fullmatch(part) for part in path[1:2]):
                continue
            source = data["m_text"]
            if source in SCENE_TEMPLATES or game_object.m_Name == "DemoText":
                continue
            # The two map headings are composed of individual letter objects.
            # Their geometry needs a dedicated replacement using the whole name.
            if len(source) == 1 and any(part.startswith("BLOODWOOD") for part in path):
                continue
            fields = [("m_text", source, "/".join(path))]
        else:
            fields = [
                (f"{table}/{index}/name", row["name"], f"{table} #{row['id']}")
                for table in ("locations", "progressItems")
                for index, row in enumerate(data[table])
            ]
        for field, source, scene in fields:
            if LATIN.search(source) and source.strip() not in INTERNAL_MARKERS:
                yield ({
                    "resource": f"Bloodwood Dungeon_Data/{obj.assets_file.name}#{obj.path_id}/{field}",
                    "source": source,
                    "scene": scene,
                    "group": "场景界面与地图",
                    "text_type": "界面",
                }, obj, node, data, field)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-only", action="store_true",
                        help="Rebuild the local source CSV against the published mapping.")
    args = parser.parse_args()
    source = PROJECT / "bloodwood-dungeon_text.csv"
    rows = list(managed_rows()) + [row for row, *_ in scene_rows()]
    if args.source_only:
        mapping = source.with_suffix(".mapping.json")
        with TemporaryDirectory() as temporary:
            regenerated = Path(temporary) / source.name
            candidate = regenerated.with_suffix(".mapping.json")
            count = export_occurrences(rows, regenerated, candidate)
            if json.loads(mapping.read_text("utf-8-sig")) != json.loads(candidate.read_text("utf-8")):
                raise ValueError("Installed game does not match the published source mapping")
            if source.exists() and sha(source) != sha(regenerated):
                raise ValueError("Existing source CSV differs from the published mapping")
            if not source.exists():
                copyfile(regenerated, source)
        print(f"Verified {count} source records.")
        return
    count = export_occurrences(rows, source, source.with_suffix(".mapping.json"))
    context = {}
    for index, row in enumerate(rows, 1):
        item = {key: row[key] for key in ("group", "resource", "text_type", "scene") if key in row}
        if "method" in row:
            item["scene"] = row["group"] if "worldCreation" in row["method"] else row["method"]
        if row["source"].strip() != row["source"]:
            item["note"] = "原文首尾空白对应界面换行、缩进或动态拼接。"
        context[str(index)] = item
    source.with_suffix(".context.json").write_text(
        json.dumps(context, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    files = {"Managed/Assembly-CSharp.dll", *SCENE_FILES, "sharedassets1.assets", "resources.assets"}
    (PROJECT / "Scripts/source_hashes.json").write_text(
        json.dumps({name: sha(DATA / name) for name in sorted(files)}, indent=2) + "\n", encoding="utf-8"
    )
    print(count, Counter(row["group"] for row in rows))


if __name__ == "__main__":
    main()
