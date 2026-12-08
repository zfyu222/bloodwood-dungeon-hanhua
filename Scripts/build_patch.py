"""Build and verify the approved Bloodwood Dungeon translation in an isolated directory."""
import argparse
import json
import subprocess
from collections import defaultdict
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageChops
import UnityPy

from extract_text import DATA, PROJECT, managed_rows, scene_rows
from workflow_resource_occurrences import column, project_resolutions, sha


SCRIPTS = PROJECT / "Scripts"
FONT = PROJECT.parents[1] / "Tools/Fonts/NotoSC/NotoSerifSC-variable.ttf"
ORIGINALS = json.loads((SCRIPTS / "source_hashes.json").read_text(encoding="utf-8"))
ASSEMBLY = "Managed/Assembly-CSharp.dll"
MANAGED_RESOURCE = f"Bloodwood Dungeon_Data/{ASSEMBLY}"


def json_file(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def verify_source(name, data_dir):
    path = data_dir / name
    if sha(path) != ORIGINALS[name]:
        raise ValueError(f"Unexpected original hash: {name}")
    return path


def field_parent(data, field):
    parts = field.split("/")
    for part in parts[:-1]:
        data = data[int(part)] if isinstance(data, list) else data[part]
    return data, parts[-1]


def bind_battle_strings(replacements):
    # Unity assembles these lines around an opponent name. Reuse the complete
    # approved sentences so that Chinese can put the verb after the name.
    templates = {
        item["Source"]: item["Target"] for item in replacements.values()
        if item["Source"] in {"You are hit by [ENEMY]", "You hit [ENEMY]"}
    }
    for prefix_offset, suffix_offset, source in (
        ("031C", "032C", "You are hit by "),
        ("036E", "037E", "You hit "),
    ):
        prefix_key = f"{MANAGED_RESOURCE}#060001F2/IL_{prefix_offset}"
        suffix_key = f"{MANAGED_RESOURCE}#060001F2/IL_{suffix_offset}"
        prefix = replacements[prefix_key]
        if prefix["Source"] != source or suffix_key in replacements:
            raise ValueError("Combat message fields differ from the supported Steam build")
        template = templates[source + "[ENEMY]"]
        if not template.endswith(("。", "！", "？")):
            template += "。"
        before, suffix = template.split("[ENEMY]")
        prefix["Target"] = before
        replacements[suffix_key] = {"Source": ".", "Target": suffix}


def bind_generated_labels(replacements):
    # The compiler places captured death and failure callbacks in nested types.
    # Bind their UI strings to the already approved battle-ending translations.
    for slot, source, approved_slot in (
        ("060002AE/IL_0050", "Or has it?", "060001F5/IL_0070"),
        ("060002AE/IL_00AE", "Return to the main menu.", "060001F5/IL_00B1"),
        ("060002B0/IL_003F", "Or has it?", "060001F5/IL_0070"),
        ("060002B0/IL_009D", "Return to the main menu.", "060001F5/IL_00B1"),
    ):
        approved = replacements[f"{MANAGED_RESOURCE}#{approved_slot}"]
        if approved["Source"] != source:
            raise ValueError(f"Unexpected ending label source: {approved_slot}")
        replacements[f"{MANAGED_RESOURCE}#{slot}"] = approved.copy()

    # SaveSystem formats this prefix for the load-menu button. Save data and
    # its filesystem keys are independent of the displayed prefix.
    replacements[f"{MANAGED_RESOURCE}#06000245/IL_004E"] = {
        "Source": "Game started ", "Target": "开局时间：",
    }


def write_scene(resolver, output, data_dir):
    changes = {}
    expected = defaultdict(dict)
    scene_files = {}
    for row, obj, node, data, field in scene_rows(data_dir):
        key = row["resource"]
        target = resolver.resolve(key, row["source"])
        parent, name = field_parent(data, field)
        parent[name] = target
        identity = (obj.assets_file.name, obj.path_id)
        changes[identity] = (obj, node, data)
        scene_files[obj.assets_file.name] = obj.assets_file
        expected[identity][field] = target
    for obj, node, data in changes.values():
        obj.save_typetree(data, nodes=node)
    for filename, assets in scene_files.items():
        (output / filename).write_bytes(assets.save())
        verified = UnityPy.load((output / filename).read_bytes())
        for (file, path_id), fields in expected.items():
            if file != filename:
                continue
            node = changes[(file, path_id)][1]
            parsed = verified.file.objects[path_id].parse_as_dict(node)
            for field, text in fields.items():
                parent, key = field_parent(parsed, field)
                if parent[key] != text:
                    raise ValueError(f"Wrong output at {file}#{path_id}/{field}")
    return set(scene_files)


def build_font(translated, output):
    wanted = {ord(char) for text in translated for char in text if ord(char) > 127 and char.isprintable()}
    with TTFont(FONT) as variable:
        coverage = variable.getBestCmap()
        missing = {point for point in wanted - coverage.keys() if point >= 0x3000}
        if missing:
            raise ValueError(f"Font missing glyphs: {''.join(map(chr, sorted(missing)))}")
        pack = subset.Subsetter()
        pack.populate(unicodes=(wanted & coverage.keys()) | set(range(32, 127)))
        pack.subset(variable)
        font = instantiateVariableFont(variable, {"wght": 400}, inplace=True)
        font.save(output)
    with TTFont(output) as verified:
        if missing or (wanted & coverage.keys()) - verified.getBestCmap().keys():
            raise ValueError("Font subset lost translated glyphs")


def write_images(patch, output, data_dir):
    document = json_file(patch / "IMAGE_PATCH_MANIFEST.json")
    image_source = PROJECT / "bloodwood-dungeon_images_text.csv"
    if (document["status"] != "ready_for_engine_adapter"
        or document["visual_review"]["status"] != "static_pass"
        or document["translation_csv_sha256"] != sha(PROJECT / "bloodwood-dungeon_images_text_translated.csv")):
        raise ValueError("Image payload lacks current visual approval")
    mapping = json_file(image_source.with_suffix(".mapping.json"))
    origins = {}
    if mapping["csv_sha256"] != sha(image_source):
        raise ValueError("Image mapping changed")
    for region in mapping["regions"]:
        origins[region["image_id"]] = [
            entry for entry in region["sources"]
            if entry.get("provenance", {}).get("asset_file") == "sharedassets1.assets"
            and entry["provenance"].get("path_id") == 9
        ]
    names = set()
    for item in document["files"]:
        # Each source identity and PNG is verified against the approved build.
        candidates = origins[item["image_id"]]
        localized_path = patch / item["path"]
        if not localized_path.resolve().is_relative_to(patch.resolve()) or sha(localized_path) != item["sha256"]:
            raise ValueError("Approved texture changed")
        for entry in candidates:
            origin = entry["provenance"]
            name, path_id = origin["asset_file"], origin["path_id"]
            file = verify_source(name, data_dir)
            environment = UnityPy.load(str(file))
            obj = environment.file.objects[path_id]
            texture = obj.parse_as_object()
            if texture.m_Name != origin["name"]:
                raise ValueError("Texture identity changed")
            with Image.open(localized_path) as image:
                localized = image.convert("RGBA")
            if localized.size != (texture.m_Width, texture.m_Height):
                raise ValueError("Image patch changed the texture dimensions")
            texture.set_image(localized, target_format=4, mipmap_count=texture.m_MipCount)
            texture.save()
            target = output / name
            target.write_bytes(environment.file.save())
            checked = UnityPy.load(target.read_bytes()).file.objects[path_id].parse_as_object()
            if ImageChops.difference(checked.image.convert("RGBA"), localized).getbbox(alpha_only=False):
                raise ValueError("Written Unity texture differs from its preview")
            names.add(name)
    if names != {"sharedassets1.assets"}:
        raise ValueError("Missing main-menu title texture")
    return names


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-data", type=Path, default=DATA, help="Unmodified Steam build data.")
    parser.add_argument("--image-patch", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source = PROJECT / "bloodwood-dungeon_text.csv"
    translation = PROJECT / "bloodwood-dungeon_text_translated.csv"
    report = json_file(PROJECT / "TranslateFiles/reports/final_validation.json")
    if (report.get("status"), report.get("semantic_review"), report.get("source_sha256"),
        report.get("translation_sha256")) != (
        "passed", "full", sha(source), sha(translation)
    ):
        raise ValueError("Official workflow export did not validate the source and translated CSVs")
    for name in ORIGINALS:
        verify_source(name, args.game_data)
    resolver = project_resolutions(PROJECT, source, translation)
    args.output.mkdir(parents=True)
    output = args.output / "Bloodwood Dungeon_Data"
    (output / "Managed").mkdir(parents=True)
    replacements = {}
    for row in managed_rows():
        replacements[row["resource"]] = {
            "Source": row["source"], "Target": resolver.resolve(row["resource"], row["source"])
        }
    files = write_scene(resolver, output, args.game_data)
    resolver.finish()
    bind_battle_strings(replacements)
    bind_generated_labels(replacements)
    files.update(write_images(args.image_patch, output, args.game_data))
    temporary = PROJECT / "Work/managed-replacements.json"
    temporary.write_text(json.dumps(replacements, ensure_ascii=False), encoding="utf-8")
    bootstrap = output / "Managed/BloodwoodDungeonChinese.dll"
    subprocess.run(["dotnet", "build", str(SCRIPTS / "FontSupport"),
                    "-c", "Release", "-o", str(bootstrap.parent)], check=True)
    subprocess.run(["dotnet", "run", "--project", str(SCRIPTS / "ManagedText"),
                    "-c", "Release", "--", str(verify_source(ASSEMBLY, args.game_data)),
                    str(output / ASSEMBLY), str(temporary), str(bootstrap)], check=True)
    font_name = "BloodwoodDungeonChinese.ttf"
    build_font([*column(translation), *(row["Target"] for row in replacements.values()), "血木林"], output / font_name)
    files.update((ASSEMBLY, "Managed/BloodwoodDungeonChinese.dll", font_name))
    manifest = {
        "translation_sha256": sha(translation),
        "buildid": "23077996",
        "files": [{"path": f"Bloodwood Dungeon_Data/{name}", "sha256": sha(output / name),
                   "original_sha256": ORIGINALS.get(name)} for name in sorted(files)],
    }
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {len(files)} game payload files.")


if __name__ == "__main__":
    main()
