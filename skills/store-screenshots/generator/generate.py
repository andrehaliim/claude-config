"""Renders store screenshots and banners, styled by config.json.

1. Put screenshots in raw/<target>/<locale>/<name>.png (or .jpg, .jpeg,
   .webp), one <name> per entry in "captions" in config.json.
2. Run: python generate.py

For every target in "targets" this writes
framed/<target>/<locale>/<name>.png at the target's size and
framed/<target>/<banner>_<locale>.png for each of the target's "banners",
rendered with headless Chrome or Edge. A target's frames share one
panorama background, so preview/<target>_<locale>.png shows them side by
side for checking how the decorations run from frame to frame.

    python generate.py --preview-decor

renders every decor-options/*.html as preview/decor_<name>.png (three
frames and a banner, with stand-in screens where a screenshot is missing)
so one can be picked and copied to custom/decor.html.

Templates are read from custom/ first, then templates/, so a project can
restyle a layout without touching this file.
"""

import argparse
import base64
import html
import json
import mimetypes
import os
import re
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw"
OUT = ROOT / "framed"
PREVIEW = ROOT / "preview"
DECOR_OPTIONS = ROOT / "decor-options"
CONFIG = ROOT / "config.json"
TEMPLATE_DIRS = [ROOT / "custom", ROOT / "templates"]

EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
FULL_HEIGHT = [0, 100000]
RESERVED_KEYS = {"layout", "crop", "targets"}
PREVIEW_FRAMES = 3

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "google-chrome",
    "chromium",
]


def find_chrome():
    for candidate in CHROME_CANDIDATES:
        path = shutil.which(candidate) or (candidate if Path(candidate).exists() else None)
        if path:
            return path
    raise SystemExit("Chrome or Edge not found")


def png_size(path):
    """Width and height from the PNG header."""
    with path.open("rb") as file:
        return struct.unpack(">II", file.read(24)[16:24])


def render(chrome, page_html, png_path, size):
    width, height = size
    png_path.parent.mkdir(parents=True, exist_ok=True)
    png_path.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "page.html"
        page.write_text(page_html, encoding="utf-8")
        result = subprocess.run(
            [
                chrome,
                "--headless=new",
                "--disable-gpu",
                "--hide-scrollbars",
                "--force-device-scale-factor=1",
                "--allow-file-access-from-files",
                # Gives fonts and the template scripts time to finish.
                "--virtual-time-budget=3000",
                f"--window-size={width},{height}",
                f"--screenshot={png_path}",
                page.as_uri(),
            ],
            capture_output=True,
            text=True,
            errors="replace",
        )
    if not png_path.exists():
        raise SystemExit(f"Chrome did not write {png_path}:\n{result.stderr}")
    # Stores reject images that are off by a pixel, so never pass one on.
    actual = png_size(png_path)
    if actual != (width, height):
        raise SystemExit(
            f"{png_path} is {actual[0]}x{actual[1]}, expected {width}x{height}"
        )
    if png_path.is_relative_to(ROOT):
        print(f"wrote {png_path.relative_to(ROOT).as_posix()}")


def data_uri(path):
    """Inlines an image so canvas code can read its pixels."""
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"


def template(name):
    for folder in TEMPLATE_DIRS:
        path = folder / name
        if path.exists():
            return path.read_text(encoding="utf-8")
    raise SystemExit(f"Template {name} not found in custom/ or templates/")


def fill(text, values):
    """Replaces every {{key}} in one pass, so inserted values are never
    scanned for placeholders themselves."""

    def value(match):
        key = match.group(1)
        if key not in values:
            print(f"  warning: no value for {{{{{key}}}}}")
            return match.group(0)
        return str(values[key])

    return re.sub(r"\{\{(\w+)\}\}", value, text)


def find_shot(target_name, locale, name):
    for path in sorted((RAW / target_name / locale).glob(f"{name}.*")):
        if path.suffix.lower() in EXTENSIONS:
            return path
    return None


def stand_in(config, target):
    """A drawn screen in the target's screenshot size, for previews made
    before the real screenshots exist."""
    width = target.get("source_width", 1080)
    if target.get("layout", "phone") == "phone":
        ratio = 19.5 / 9 if target.get("device", "").startswith("iphone") else 20 / 9
    else:
        ratio = target["size"][1] / target["size"][0]
    height = round(width * ratio)
    s = width / 1080
    head = target.get("crop_top", 0) + 190 * s
    theme = config.get("theme", {})
    cards = "".join(
        f'<rect x="{50 * s}" y="{head + (40 + 400 * i) * s}" width="{980 * s}" '
        f'height="{360 * s}" rx="{40 * s}" fill="#FFFFFF"/>'
        f'<rect x="{100 * s}" y="{head + (100 + 400 * i) * s}" width="{420 * s}" '
        f'height="{44 * s}" rx="{22 * s}" fill="{theme.get("accent", "#888888")}"/>'
        f'<rect x="{100 * s}" y="{head + (190 + 400 * i) * s}" width="{760 * s}" '
        f'height="{30 * s}" rx="{15 * s}" fill="#DADADA"/>'
        for i in range(int((height - head) / (400 * s)) + 1)
    )
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
        f'<rect width="{width}" height="{height}" fill="#F2F2EF"/>{cards}'
        f'<rect width="{width}" height="{head}" fill="{theme.get("bg-mid", "#333333")}"/>'
        f'<rect x="{60 * s}" y="{head - 110 * s}" width="{460 * s}" height="{50 * s}" '
        f'rx="{25 * s}" fill="{theme.get("title", "#FFFFFF")}"/></svg>'
    )
    return f"data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}"


def theme_css(config):
    """@font-face rules for "fonts" plus "theme" as CSS variables."""
    rules = [
        f'@font-face {{ font-family: "{font["family"]}"; '
        f'font-weight: {font.get("weight", 400)}; '
        f'font-style: {font.get("style", "normal")}; '
        f'src: url("{(ROOT / font["file"]).resolve().as_uri()}"); }}'
        for font in config.get("fonts", [])
    ]
    props = " ".join(f"--{key}: {value};" for key, value in config.get("theme", {}).items())
    rules.append(f":root {{ {props} }}")
    return "\n".join(rules)


def localized(value, locale):
    """A var is either one string or a {locale: string} map."""
    if isinstance(value, dict):
        value = value.get(locale, "")
    return html.escape(str(value))


def for_target(value, target_name):
    """A caption setting is either one value or a {target: value} map."""
    if isinstance(value, dict):
        return value.get(target_name)
    return value


def applies(entry, target_name):
    """A caption is rendered for every target unless it lists "targets"."""
    return target_name in entry.get("targets", [target_name])


def base_values(config, target, locale):
    source_width = target.get("source_width", 1080)
    crop_top = target.get("crop_top", 0)
    values = {
        key: localized(value, locale)
        for key, value in config.get("vars", {}).items()
    }
    values.update(
        {key: data_uri(ROOT / path) for key, path in config.get("images", {}).items()}
    )
    values.update(
        theme=theme_css(config),
        chroma_key=template("chroma_key.js"),
        device_css=template("device.css"),
        device_js=template("device.js"),
        device_class=target.get("device", "android").replace("-", " "),
        statusbar_color=html.escape(target.get("statusbar_color", "")),
        source_width=source_width,
        crop=f"{crop_top / source_width * 100:.4f}",
        crop_px=crop_top,
    )
    return values


def background(size, frames, index, decor=None):
    """The panorama background for one frame out of `frames`. In the
    decor's coordinates the short side of a frame is 1080."""
    unit = min(size) / 1080
    values = {
        "frames": frames,
        "frame_index": index,
        "frame_w": f"{size[0] / unit:.2f}",
        "frame_h": f"{size[1] / unit:.2f}",
        "pano_w": f"{frames * size[0] / unit:.2f}",
    }
    values["decor"] = fill(template("decor.html") if decor is None else decor, values)
    return fill(template("background.html"), values)


def device(values, shot):
    """The markup of one phone showing `shot` (a data URI)."""
    return fill(template("device.html"), {**values, "shot": shot})


def banner_spec(config, target):
    """The banner settings, or None when this target renders no banner."""
    return config.get("banner") if target.get("banners") else None


def frame_names(config, target_name, locale):
    """The captions rendered for a target and locale, in panorama order."""
    return [
        name
        for name, entry in config["captions"].items()
        if locale in entry and applies(entry, target_name)
    ]


def needed_shots(config, target_name, locale):
    names = frame_names(config, target_name, locale)
    spec = banner_spec(config, config["targets"][target_name])
    if spec:
        names += spec["shots"]
    return list(dict.fromkeys(names))


def frames(chrome, config, target_name, locale, out, decor=None, preview=False):
    """Renders the target's frames into `out` and returns their paths. A
    preview renders only the first few, with stand-in screens where a
    screenshot is missing."""
    target = config["targets"][target_name]
    base = base_values(config, target, locale)
    locales = set(config["locales"])
    names = frame_names(config, target_name, locale)
    written = []
    for index, name in enumerate(names[:PREVIEW_FRAMES] if preview else names):
        entry = config["captions"][name]
        shot = find_shot(target_name, locale, name)
        layout = entry.get("layout") or target.get("layout", "phone")
        if shot is not None:
            shot = data_uri(shot)
        elif preview:
            shot, layout = stand_in(config, target), target.get("layout", "phone")
        else:
            continue
        title, subtitle = entry[locale]
        crop_top, crop_bottom = for_target(entry.get("crop"), target_name) or FULL_HEIGHT
        values = dict(base)
        values.update(
            {
                key: localized(value, locale)
                for key, value in entry.items()
                if key not in RESERVED_KEYS | locales
            }
        )
        values.update(
            shot=shot,
            title=html.escape(title),
            subtitle=html.escape(subtitle),
            crop_top=crop_top,
            crop_bottom=crop_bottom,
            background=background(target["size"], len(names), index, decor),
        )
        values["device"] = device(values, shot)
        page = fill(template(f"{layout}.html"), values)
        path = out / f"{name}.png"
        render(chrome, page, path, target["size"])
        written.append(path)
    return written


def banners(chrome, config, target_name, locale, out, decor=None, preview=False):
    """Renders the target's banners into `out` and returns their paths."""
    target = config["targets"][target_name]
    spec = banner_spec(config, target)
    if not spec:
        return []
    values = base_values(config, target, locale)
    for index, name in enumerate(spec["shots"], 1):
        shot = find_shot(target_name, locale, name)
        if shot is not None:
            shot = data_uri(shot)
        elif preview:
            shot = stand_in(config, target)
        else:
            print(f"skip {target_name} banners ({locale}): missing {name}")
            return []
        entry = config["captions"].get(name, {})
        widget = entry.get("layout") == "widget"
        crop = for_target(entry.get("crop"), target_name) or FULL_HEIGHT
        top, bottom = spec.get("widget_crop", crop)
        values[f"shot_{index}"] = shot
        values[f"device_{index}"] = device(values, shot)
        values[f"kind_{index}"] = "widget" if widget else "app"
        values[f"crop_{index}"] = f"{top},{bottom}"
    written = []
    for banner_name, size in target["banners"].items():
        values["background"] = background(size, 1, 0, decor)
        page = fill(template(spec.get("template", "banner.html")), values)
        path = out / f"{banner_name}_{locale}.png"
        render(chrome, page, path, size)
        written.append(path)
    return written


def sheet(chrome, title, rows, png_path):
    """One picture of several images: each row is (paths, height) and its
    images sit side by side with no gap, so a panorama reads as one."""
    width, height, body = 0, 80, ""
    for paths, row_height in rows:
        if not paths:
            continue
        cells, row_width = "", 0
        for path in paths:
            w, h = png_size(path)
            cell = round(row_height * w / h)
            cells += f'<img src="{path.resolve().as_uri()}" width="{cell}" height="{row_height}">'
            row_width += cell
        body += f'<div style="display: flex; margin-bottom: 24px">{cells}</div>'
        width = max(width, row_width)
        height += row_height + 24
    if not body:
        return
    page = (
        '<!doctype html><meta charset="utf-8">'
        '<body style="margin: 0; padding: 24px; background: #17191C">'
        '<div style="height: 32px; font: 600 22px sans-serif; color: #E8E8E8">'
        f"{html.escape(title)}</div>{body}"
    )
    render(chrome, page, png_path, (width + 48, height))


def render_all(chrome, config):
    missing = [
        f"raw/{target_name}/{locale}/{name}"
        for target_name in config["targets"]
        for locale in config["locales"]
        for name in needed_shots(config, target_name, locale)
        if find_shot(target_name, locale, name) is None
    ]
    if missing:
        print("Missing screenshots (skipped):")
        print("\n".join(f"  {path}" for path in missing))

    for target_name in config["targets"]:
        for locale in config["locales"]:
            shots = frames(chrome, config, target_name, locale, OUT / target_name / locale)
            wide = banners(chrome, config, target_name, locale, OUT / target_name)
            sheet(
                chrome,
                f"{target_name} / {locale}",
                [(shots, 640)] + [([path], 300) for path in wide],
                PREVIEW / f"{target_name}_{locale}.png",
            )


def preview_decor(chrome, config):
    """One sheet per decor option, on the first target and locale."""
    options = sorted(DECOR_OPTIONS.glob("*.html"))
    if not options:
        raise SystemExit(f"No decor options in {DECOR_OPTIONS.name}/")
    target_name = next(iter(config["targets"]))
    locale = config["locales"][0]
    for option in options:
        decor = option.read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            shots = frames(chrome, config, target_name, locale, out, decor, preview=True)
            wide = banners(chrome, config, target_name, locale, out, decor, preview=True)
            sheet(
                chrome,
                f"{option.stem} ({target_name})",
                [(shots, 640), (wide[:1], 300)],
                PREVIEW / f"decor_{option.stem}.png",
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--preview-decor",
        action="store_true",
        help="render decor-options/*.html as preview sheets instead of the screenshots",
    )
    args = parser.parse_args()

    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    if "targets" not in config:
        raise SystemExit(
            'config.json has no "targets": this setup predates store targets.\n'
            "Run /store-screenshots update to migrate it."
        )
    chrome = find_chrome()
    if args.preview_decor:
        preview_decor(chrome, config)
    else:
        render_all(chrome, config)


if __name__ == "__main__":
    main()
