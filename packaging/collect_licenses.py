#!/usr/bin/env python3
"""Run inside the build container: record what went into the AppImage and copy its license files.

The build stops if a bundled library cannot be traced to its package, so the list is never silently short.
Usage: python3 collect_licenses.py APPDIR VENV OUTPUT_DIR
"""
import glob
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
QT = "6.8.3"
PYTHON_PACKAGES = ("PySide6", "PySide6_Essentials", "PySide6_Addons", "shiboken6", "pyinstaller",
                   "pyinstaller-hooks-contrib")


def run(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stdout


def owner(path):
    """The Ubuntu package that installed the file PyInstaller copied."""
    name = os.path.basename(path)
    pattern = "*/lib-dynload/" + name if "/lib-dynload/" in path else "*/" + name
    for line in run("dpkg", "-S", pattern).splitlines():
        package, _, found = line.partition(": ")
        if found.startswith(("/usr/lib/", "/lib/")):
            return package.split(":")[0].split(",")[0]
    return None


def main(appdir, venv, out):
    internal = os.path.join(appdir, "usr/bin/_internal")
    packages, unknown = {"libpython3.10-stdlib": [], "libpython3.10": [], "musl": ["(linked into the AppImage startup program)"]}, []
    fallback = os.path.join(appdir, "usr/lib/fallback")  # used by AppRun on older systems
    for folder, _, files in [*os.walk(internal), *os.walk(fallback)]:
        for name in files:
            path = os.path.join(folder, name)
            if ".so" not in name:
                continue
            inside = os.path.relpath(os.path.realpath(path), os.path.realpath(internal))
            if inside.startswith(("PySide6/", "shiboken6/")):
                continue  # from the PySide6 and shiboken6 packages, listed below
            package = owner(path)
            if package:
                packages.setdefault(package, []).append(os.path.relpath(path, internal))
            else:
                unknown.append(os.path.relpath(path, internal))
    if unknown:
        sys.exit("License notices are incomplete. No package found for: " + ", ".join(sorted(unknown)))

    os.makedirs(os.path.join(out, "ubuntu"))
    rows = []
    for package in sorted(packages):
        info = run("dpkg-query", "-W", "-f=${Version}\t${source:Package}\t${source:Version}", package).split("\t")
        copyright_file = f"/usr/share/doc/{package}/copyright"
        if len(info) != 3 or not os.path.exists(copyright_file):
            sys.exit(f"License notices are incomplete: no version or copyright file for {package}")
        shutil.copy(copyright_file, os.path.join(out, "ubuntu", package + ".txt"))
        version, source, source_version = info
        address = f"https://launchpad.net/ubuntu/+source/{source}/{source_version}"
        rows.append(f"| {package} | {version} | [{source} {source_version}]({address}) |")

    python_rows = []
    site = glob.glob(os.path.join(venv, "lib/python3*/site-packages"))[0]
    shown = {}
    for line in run(os.path.join(venv, "bin/pip"), "list", "--format=freeze").splitlines():
        name, _, version = line.partition("==")
        shown[name.lower().replace("-", "_")] = (name, version)
    os.makedirs(os.path.join(out, "python"))
    for wanted in PYTHON_PACKAGES:
        name, version = shown[wanted.lower().replace("-", "_")]
        python_rows.append(f"| {name} | {version} |")
        if name.lower().startswith(("pyside6", "shiboken6")) and version != QT and not version.startswith(QT):
            sys.exit(f"{name} is {version}, but the saved Qt notices are for {QT}. Update packaging/licenses first.")
        for info_dir in glob.glob(os.path.join(site, "*.dist-info")):
            if os.path.basename(info_dir).lower().replace("-", "_").startswith(wanted.lower().replace("-", "_") + "_"):
                for folder, _, files in os.walk(info_dir):
                    for f in files:
                        if f.upper().startswith(("LICENSE", "COPYING", "NOTICE")):
                            shutil.copy(os.path.join(folder, f), os.path.join(out, "python", f"{name}-{f}"))

    shutil.copytree("/usr/share/common-licenses", os.path.join(out, "common-licenses"))
    shutil.copytree(os.path.join(HERE, "licenses", "runtime"), os.path.join(out, "appimage-runtime"))
    shutil.copy(os.path.join(HERE, "licenses", f"qt-{QT}-licenses.txt.gz"), out)
    with open(os.path.join(out, "COMPONENTS.md"), "w", encoding="utf-8") as f:
        f.write("# Components in this AppImage build\n\nWritten by the build. License files are in the folders beside this one.\n\n"
                "## Python packages\n\n| Package | Version |\n|---|---|\n" + "\n".join(python_rows)
                + "\n\n## Ubuntu 22.04 packages (Python and system libraries)\n\n"
                  "| Package | Version | Source code |\n|---|---|---|\n" + "\n".join(rows) + "\n")
    print(f"license notices: {len(rows)} Ubuntu packages, {len(python_rows)} Python packages")


if __name__ == "__main__":
    main(*sys.argv[1:4])
