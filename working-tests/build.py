import plistlib
import tomllib
from pathlib import Path
from shutil import copyfile, copytree, ignore_patterns, rmtree
from subprocess import run

here = Path(__file__).resolve().parent
tree = here.parent
BUNDLE = "org.example.frostlocal.LayoutProbe"


def build(template, app):
    """Prepare a new bundle in the runner's temporary directory."""
    run(["cp", "-cR", template, app], check=True)
    source = app / "app"
    packages = app / "app_packages"
    frost = packages / "togax_frost"
    for d in (source, frost):
        if d.exists():
            rmtree(d)
    for name in ["bleed", "sidebar", "pageentry", "safearea"]:
        copytree(
            tree / f"examples/{name}/{name}",
            source / name,
            ignore=ignore_patterns("__pycache__"),
        )
    copytree(tree / "src/togax_frost", frost, ignore=ignore_patterns("__pycache__"))
    meta = tomllib.loads((tree / "pyproject.toml").read_text())["project"][
        "entry-points"
    ]
    next(packages.glob("togax_frost-*.dist-info/entry_points.txt")).write_text(
        "".join(
            f"[{group}]\n"
            + "".join(f"{name} = {entry}\n" for name, entry in entries.items())
            + "\n"
            for group, entries in meta.items()
        )
    )
    main = source / "layout_probe"
    main.mkdir()
    (main / "__init__.py").touch()
    copyfile(here / "probe.py", main / "__main__.py")
    copyfile(here / "monitor.py", source / "monitor.py")
    plist = app / "Info.plist"
    info = plistlib.loads(plist.read_bytes())
    info.update(
        MainModule="layout_probe",
        CFBundleIdentifier=BUNDLE,
        CFBundleName="Layout Probe",
        CFBundleDisplayName="Layout Probe",
    )
    plist.write_bytes(plistlib.dumps(info))
    run(["codesign", "--force", "--sign", "-", str(app)], check=True)
    run(["codesign", "--verify", str(app)], check=True)
