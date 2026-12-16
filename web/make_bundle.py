#!/usr/bin/env python3
"""Packs what the web builder runs into web/bundle.json: the builder's Python (tools/), every
module's folder minus its tests, each module's assembled DSP code (out/dspasm-*.json, made
here first if a source changed), and the guide pages rendered from docs/*.md, so the browser
never needs G1-Emu's disassembler nor a Markdown renderer.

    web/make_bundle.py

What goes in is said by what is left out (LEFT_OUT), not by a list of names: a file a module's
build.py or a tool starts to read is then in the bundle without a change here.
tests/check_web_bundle.py builds from the bundle's files alone and compares with the tree's build.

Nothing of Clavia's goes in: the page builds from the ROM the user picks, in the browser.
"""
import base64
import fnmatch
import glob
import json
import os
import shutil
import sys
import xml.etree.ElementTree as ET

WEB = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(WEB)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import dspasm  # noqa: E402
import make_nme_data  # noqa: E402
import patch_rom  # noqa: E402
from g1rom import ROOM  # noqa: E402

TOOLS = ("*.py", "*.m68k")                  # tools/: the builder's Python and the 68k code it carries, assembled
# Of a folder in modules/, system/ or lib/ everything goes in but: its tests and the patches they play, its
# pictures, what NME reads (the page gets that as the module's sheet and the designer's templates), the 68k
# sources (their assembled bytes go), the scripts that made its data, and what Python leaves behind.
LEFT_OUT = ("check_*.py", "make_*.py", "*.pch", "*.s", "nme-*.xml", "module.es.json", "*.pyc", ".*")
IMAGES = ("*.png", "*.webp", "*.jpg", "*.jpeg", "*.gif")   # a module's pictures: modules/<name>/images/
# Optional module.json fields the page reads: the text, a video URL, per-image captions, per-patch notes.
OPTIONAL = ("about", "usage", "notes", "credits", "based_on", "status", "video", "image_captions", "patch_notes", "micro", "micro_why", "real_g1")

# The guide pages on the web are the same text as these files: docs/<name>.md -> bundle["guides"][<name>].
GUIDES = ("install", "recovery", "turing-scale", "nme-g1emu", "clock-reset", "modular")


def render_guide(path):
    """A docs/*.md file as HTML, ready for its web page. Tables get the site's scrolling wrapper."""
    import markdown as md   # pure-Python; asked for here, so the builder's files can be listed without it
    html = md.markdown(open(path, encoding="utf-8").read(), extensions=["tables"])
    return html.replace("<table>", '<div class="tablewrap"><table>').replace("</table>", "</table></div>")


def folder_files(d):
    """A folder's own files that the builder may read: all of them but LEFT_OUT, none from its subfolders."""
    return [p for p in sorted(glob.glob(os.path.join(d, "*")))
            if os.path.isfile(p) and not any(fnmatch.fnmatch(os.path.basename(p), x) for x in LEFT_OUT)]


def sheet(d, meta=None, es=None):
    """What a module's page shows, read from its nme-modules.xml: ports, controls, lights, load. Its cycles
    are the ones NME gets (make_nme_data.with_load: counted from its code, as the OS is told them), not the
    figure typed in the file; the memory figures are the file's, which nothing counts.
    What each one is for is the module's own text: module.json's "controls", "inputs" and "outputs", each
    {the name NME gives it: a sentence or two} (es: the same from module.es.json). A name there that the
    module does not have stops the bundle, so a text cannot outlive what it describes."""
    path = os.path.join(d, "nme-modules.xml")
    if not os.path.exists(path):
        return {}
    meta, es = meta or {}, es or {}

    def told(kind, names):
        """{name: {"about", "about_es"}} for one kind of thing, its names checked against the module's own."""
        en, sp = meta.get(kind) or {}, es.get(kind) or {}
        unknown = sorted((set(en) | set(sp)) - set(names))
        if unknown:
            sys.exit(f"{d}: \"{kind}\" names {', '.join(unknown)}: the module has {', '.join(names) or 'none'}")
        return {n: {"about": en.get(n), "about_es": sp.get(n)} for n in names}
    text = make_nme_data.with_load(patch_rom.Module(os.path.basename(d)), open(path, encoding="utf-8").read())
    el = ET.fromstring(text)
    ports = {"input": [], "output": []}
    for c in el.findall("connector"):
        ports[c.get("type")].append({"name": c.get("name"), "signal": c.get("signal")})
    for kind in ("input", "output"):
        says = told(kind + "s", [c["name"] for c in ports[kind]])
        ports[kind] = [c | says[c["name"]] for c in ports[kind]]
    controls = [{k: p.get(k) for k in ("name", "minValue", "maxValue", "defaultValue", "formatter")}
                for p in el.findall("parameter") if p.get("class") == "parameter"]
    says = told("controls", [c["name"] for c in controls])
    controls = [c | says[c["name"]] for c in controls]
    lights = [{"name": l.get("name"), "type": l.get("type")} for l in el.findall("light")]
    load = {a.get("name"): a.get("value") for a in el.findall("attribute")}
    return {"inputs": ports["input"], "outputs": ports["output"], "controls": controls, "lights": lights,
            "load": load, "category": el.get("category")}


def builder_files(reg):
    """Every file the builder reads, as {its path in the bundle: where it is}: tools/, the registry, what is
    not a module (system/: the panel functions and the start's screens; lib/: the code modules share) and
    each module's folder. DSP sources are assembled first and their words go beside them (out/)."""
    files = {f"tools/{os.path.basename(p)}": p for t in TOOLS for p in sorted(glob.glob(os.path.join(ROOT, "tools", t)))}
    files["modules/registry.json"] = os.path.join(ROOT, "modules", "registry.json")
    files["web/builder.py"] = os.path.join(WEB, "builder.py")
    folders = ([os.path.relpath(d, ROOT) for d in sorted(glob.glob(os.path.join(ROOT, "system", "*"))) if os.path.isdir(d)]
               + (["lib"] if os.path.isdir(os.path.join(ROOT, "lib")) else [])
               + [f"modules/{folder}" for folder in reg["build"]])
    for rel in folders:
        for path in folder_files(os.path.join(ROOT, rel)):
            files[f"{rel}/{os.path.basename(path)}"] = path
            if path.endswith(".asm"):
                dspasm.assemble(path)       # keeps out/dspasm-<name>.json up to date
                cache = os.path.join(ROOT, "out", "dspasm-" + os.path.basename(path) + ".json")
                files[f"out/{os.path.basename(cache)}"] = cache
    return files


def main():
    reg = json.load(open(os.path.join(ROOT, "modules", "registry.json")))
    files = builder_files(reg)
    frame_type = {f: int(t) for t, f in reg.get("frames", {}).items()}   # a frame's folder -> its type number
    modules = []
    for folder in reg["build"]:
        d = os.path.join(ROOT, "modules", folder)
        meta = json.load(open(os.path.join(d, "module.json")))
        es = (json.load(open(os.path.join(d, "module.es.json"), encoding="utf-8"))
              if os.path.exists(os.path.join(d, "module.es.json")) else None)
        # A frame's variant has no type number of its own in a patch: the page shows its frame's, and its subtype
        if "frame" in meta:
            meta = meta | {"type": frame_type[meta["frame"]]}
        pics = []
        for pattern in IMAGES:
            for path in sorted(glob.glob(os.path.join(d, "images", pattern))):
                dest = os.path.join(WEB, "modules", folder, os.path.basename(path))
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                shutil.copyfile(path, dest)
                pics.append(f"modules/{folder}/{os.path.basename(path)}")
        # its panel as NME lays it out: the page draws a module that has no picture from it
        theme = (open(os.path.join(d, "nme-theme.xml"), encoding="utf-8").read()
                 if os.path.exists(os.path.join(d, "nme-theme.xml")) else None)
        # its example patches are served by the page itself, beside its pictures: a link that works wherever
        # the page is, and for a module that is not in the main repository yet
        patches = []
        for path in sorted(glob.glob(os.path.join(d, "*.pch"))):
            dest = os.path.join(WEB, "modules", folder, os.path.basename(path))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copyfile(path, dest)
            patches.append(os.path.basename(path))
        modules.append({k: meta.get(k) for k in ("type", "frame", "sub", "name", "fullname", "summary", "kind",
                                                 "author", "licence", "version") + OPTIONAL}
                       | {"folder": folder, "images": pics, "patches": patches, "es": es, "theme": theme,
                          "has_licence": os.path.exists(os.path.join(d, "LICENSE"))}
                       | sheet(d, meta, es))
    guides = {name: render_guide(os.path.join(ROOT, "docs", name.upper() + ".md")) for name in GUIDES}
    # The same guides in Spanish, from docs/es/: the page uses them in place of the English ones
    guides_es = {name: render_guide(os.path.join(ROOT, "docs", "es", name.upper() + ".md")) for name in GUIDES
                 if os.path.exists(os.path.join(ROOT, "docs", "es", name.upper() + ".md"))}
    bundle = {
        "modules": modules,
        "guides": guides,
        "guides_es": guides_es,
        "room": ROOM,
        "free": reg["free"],   # type numbers still unclaimed, for the overview and the library
        "files": {k: base64.b64encode(open(v, "rb").read()).decode() for k, v in sorted(files.items())},
    }
    # the panel designer's templates: each module's own theme and data (ours only, nothing of Clavia's)
    templates = {}
    for folder in reg["build"]:
        d = os.path.join(ROOT, "modules", folder)
        if os.path.exists(os.path.join(d, "nme-theme.xml")):
            templates[folder] = {"name": json.load(open(os.path.join(d, "module.json")))["name"],
                                 "theme": open(os.path.join(d, "nme-theme.xml"), encoding="utf-8").read(),
                                 "data": open(os.path.join(d, "nme-modules.xml"), encoding="utf-8").read()}
    json.dump(templates, open(os.path.join(WEB, "designer-templates.json"), "w"))
    out = os.path.join(WEB, "bundle.json")
    json.dump(bundle, open(out + ".tmp", "w"))
    os.replace(out + ".tmp", out)
    print(f"{out}: {len(modules)} modules, {len(files)} files, {os.path.getsize(out) // 1024} KB")


if __name__ == "__main__":
    main()
