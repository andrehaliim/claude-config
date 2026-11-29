"""Installs or refreshes the screenshot generator in a project.

Set up a project (creates the folder, never overwrites a setup):

    python init.py <project>/screenshots --locales en id \
        --targets playstore appstore microsoft=1920x1080:plain

A target is a built-in profile name (see PROFILES) or, for any other
store, name=WIDTHxHEIGHT[:layout] with layout "phone" (default) or "plain".

Refresh generate.py and templates/ in a project that is already set up,
leaving config.json, custom/ and raw/ alone:

    python init.py <project>/screenshots --update
"""

import argparse
import json
import re
import shutil
from pathlib import Path

GENERATOR = Path(__file__).resolve().parent / "generator"
IGNORED = ["raw/", "framed/", "preview/"]

# Sizes checked against the stores' own pages in November 2026. The App
# Store only takes exact sizes, so confirm them before the first upload.
PROFILES = {
    "playstore": {
        "size": [1080, 1920],
        "layout": "phone",
        "device": "android-punch",
        "source_width": 1080,
        "crop_top": 100,
        "banners": {"feature_graphic": [1024, 500], "banner": [1920, 1080]},
    },
    "appstore": {
        "size": [1320, 2868],
        "layout": "phone",
        "device": "iphone-island",
        "source_width": 1320,
        "crop_top": 186,
        "banners": {"banner": [1920, 1080]},
    },
}


def parse_target(text):
    """Turns "playstore" or "name=1920x1080:plain" into (name, profile)."""
    if text in PROFILES:
        return text, PROFILES[text]
    match = re.fullmatch(r"([a-z0-9_]+)=(\d+)x(\d+)(?::(phone|plain))?", text)
    if not match:
        raise SystemExit(
            f"Unknown target {text!r}. Use one of {', '.join(PROFILES)} "
            "or name=WIDTHxHEIGHT[:phone|plain]."
        )
    name, width, height, layout = match.groups()
    width, height = int(width), int(height)
    profile = {"size": [width, height], "layout": layout or "phone"}
    if profile["layout"] == "phone":
        profile["device"] = "android"
    profile.update(source_width=width, crop_top=0)
    return name, profile


def copy_generator(folder):
    """Replaces generate.py and templates/, the two parts the skill owns."""
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copy2(GENERATOR / "generate.py", folder / "generate.py")
    templates = folder / "templates"
    if templates.exists():
        shutil.rmtree(templates)
    shutil.copytree(GENERATOR / "templates", templates)
    print("copied generate.py and templates/")


def ignore_outputs(folder):
    """Keeps screenshots and renders out of git through the folder's own
    .gitignore."""
    path = folder / ".gitignore"
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    added = [entry for entry in IGNORED if entry not in lines]
    if added:
        path.write_text("\n".join(lines + added) + "\n", encoding="utf-8")
        print(f"added {', '.join(added)} to .gitignore")


def setup(folder, target_specs, locales):
    config_path = folder / "config.json"
    if config_path.exists():
        raise SystemExit(
            f"{config_path} already exists: this project is set up. "
            "Nothing was changed. Use --update to refresh the generator."
        )
    targets = dict(parse_target(text) for text in target_specs)
    copy_generator(folder)
    ignore_outputs(folder)
    for name in targets:
        for locale in locales:
            (folder / "raw" / name / locale).mkdir(parents=True, exist_ok=True)
            print(f"created raw/{name}/{locale}/")

    config = json.loads((GENERATOR / "config.example.json").read_text(encoding="utf-8"))
    config["locales"] = locales
    config["targets"] = targets
    config_path.write_text(
        json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print("wrote config.json (targets and locales set, the rest is the example)")


def update(folder):
    config_path = folder / "config.json"
    if not config_path.exists():
        raise SystemExit(f"{config_path} not found: nothing to update. Run a setup first.")
    copy_generator(folder)
    ignore_outputs(folder)
    if "targets" not in json.loads(config_path.read_text(encoding="utf-8")):
        print('config.json has no "targets": it needs migrating before it renders')


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path, help="the project's screenshots folder")
    parser.add_argument("--targets", nargs="+", metavar="TARGET")
    parser.add_argument("--locales", nargs="+", metavar="LOCALE")
    parser.add_argument("--update", action="store_true")
    args = parser.parse_args()

    if args.update:
        update(args.folder)
    elif args.targets and args.locales:
        setup(args.folder, args.targets, args.locales)
    else:
        parser.error("give --targets and --locales to set up, or --update")


if __name__ == "__main__":
    main()
