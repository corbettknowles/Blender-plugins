# ============================================================
# CAD Bridge (STEP)
# File: free_cad.py
# Maintainer: Corbett Knowles
# Version: 0.2.0 (development)
# Copyright (C) 2026 Corbett Knowles
# SPDX-License-Identifier: AGPL-3.0-only
#
# Native FreeCAD export using an external FreeCAD runtime.
# ============================================================

import logging
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile


LOG = logging.getLogger(__name__)


def _version_key(path):
    return tuple(
        int(n) for n in re.findall(
            r"\d+", path.parent.parent.name
        )
    )


def _command_for(path):
    path = Path(path).expanduser().absolute()

    if not path.is_file():
        raise FileNotFoundError(
            f"FreeCAD executable not found: {path}"
        )

    name = path.name.lower()

    if (
        name.endswith(".appimage")
        and sys.platform.startswith("linux")
    ):
        return [str(path), "--console"]

    if "cmd" not in name:
        raise ValueError(
            "Select FreeCADCmd, not the GUI executable."
        )

    return [str(path)]


def find_freecad(executable=None):
    """Return a command list for the external FreeCAD console."""

    if executable is not None:
        return _command_for(executable)

    for name in (
        "FreeCADCmd.exe",
        "FreeCADCmd",
        "freecadcmd",
        "freecad-cmd",
        "freecad.cmd",
    ):
        found = shutil.which(name)

        if found:
            return _command_for(found)

    candidates = []

    # Windows installation detection
    if sys.platform == "win32":

        roots = [
            os.environ.get("ProgramFiles"),
            os.environ.get("ProgramFiles(x86)")
        ]

        local = os.environ.get("LOCALAPPDATA")

        if local:
            roots.append(
                str(Path(local) / "Programs")
            )

        for root in filter(None, roots):
            candidates.extend(
                Path(root).glob(
                    "FreeCAD*/bin/FreeCADCmd.exe"
                )
            )

        candidates.sort(
            key=_version_key,
            reverse=True
        )

    # macOS installation detection
    elif sys.platform == "darwin":

        candidates.extend([
            Path(
                "/Applications/FreeCAD.app/"
                "Contents/MacOS/FreeCADCmd"
            ),
            Path(
                "/Applications/FreeCAD.app/"
                "Contents/Resources/bin/FreeCADCmd"
            ),
        ])

    # Linux installation detection
    else:

        candidates.extend([
            Path("/usr/lib/freecad/bin/FreeCADCmd"),
            Path("/usr/local/bin/FreeCADCmd"),
            Path("/snap/bin/freecad.cmd"),
        ])

    for path in candidates:

        if path.is_file() and os.access(path, os.X_OK):
            return _command_for(path)

    # Flatpak installation detection
    if sys.platform.startswith("linux"):

        flatpak = shutil.which("flatpak")

        if flatpak:
            try:
                probe = subprocess.run(
                    [
                        flatpak,
                        "info",
                        "org.freecad.FreeCAD"
                    ],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=10,
                    check=False,
                )

                if probe.returncode == 0:
                    return [
                        flatpak,
                        "run",
                        "--command=FreeCADCmd",
                        "org.freecad.FreeCAD"
                    ]

            except (
                OSError,
                subprocess.TimeoutExpired
            ):
                pass

    raise FileNotFoundError(
        "FreeCAD console not found. Install FreeCAD "
        "or specify the console executable "
        "or Linux AppImage."
    )


def _make_script(
    source,
    output,
    marker,
    strict_geometry,
    validate_geometry
):
    """Generate the external FreeCAD conversion script."""

    return f'''import FreeCAD as App
import json

source = {ascii(str(source))}
output = {ascii(str(output))}
marker = {ascii(str(marker))}

strict = {bool(strict_geometry)!r}
validate = {bool(validate_geometry)!r}
mesh_route = {source.suffix.lower() == '.obj'!r}

notes = []
doc = App.newDocument("CADBridge")

try:
    count = 0

    # Direct mesh import pathway
    if mesh_route:

        import Mesh

        Mesh.insert(source, doc.Name)
        doc.recompute()

        for obj in doc.Objects:

            mesh = getattr(obj, "Mesh", None)

            if mesh is not None and mesh.CountFacets > 0:
                count += 1

    # STEP B-rep import pathway
    else:

        import Import

        Import.insert(
            source,
            doc.Name,
            merge=False
        )

        doc.recompute()

        for obj in doc.Objects:

            if not obj.isDerivedFrom("Part::Feature"):
                continue

            shape = obj.Shape

            if shape.isNull():
                notes.append(
                    "Empty shape: " + obj.Label
                )
                continue

            count += 1

            if strict or validate:

                try:
                    valid = shape.isValid()

                except Exception as exc:

                    notes.append(
                        "Validation failed: "
                        + obj.Label
                        + ": "
                        + str(exc)
                    )

                else:

                    if not valid:
                        notes.append(
                            "Invalid B-rep: " + obj.Label
                        )

    if count == 0:
        raise RuntimeError(
            "No usable geometry was imported."
        )

    if strict and notes:
        raise RuntimeError("; ".join(notes))

    doc.recompute()
    doc.saveAs(output)

finally:

    App.closeDocument(doc.Name)

with open(marker, "w", encoding="utf-8") as stream:

    json.dump(
        {{"count": count, "warnings": notes}},
        stream
    )
'''


def export_freecad(
    step_path,
    filepath,
    freecad_executable=None,
    *,
    timeout=600,
    strict_geometry=False,
    validate_geometry=True
):
    """
    Convert STEP, STP or OBJ to native FCStd.

    STEP geometry is imported as B-rep geometry.
    OBJ geometry is preserved as mesh geometry.
    """

    import json

    source = Path(
        step_path
    ).expanduser().resolve(strict=True)

    # Source format validation
    if (
        not source.is_file()
        or source.suffix.lower() not in (
            ".step",
            ".stp",
            ".obj"
        )
    ):
        raise ValueError(
            "A STEP, STP or OBJ file is required."
        )

    destination = Path(
        filepath
    ).expanduser().absolute()

    # Destination validation
    if destination.suffix.lower() != ".fcstd":

        raise ValueError(
            "The destination must end in .FCStd."
        )

    if not destination.parent.is_dir():

        raise FileNotFoundError(
            f"Output directory not found: "
            f"{destination.parent}"
        )

    if timeout <= 0:

        raise ValueError(
            "Timeout must be positive."
        )

    command = find_freecad(freecad_executable)

    # Create temporary conversion workspace
    with tempfile.TemporaryDirectory(
        prefix="cad_bridge_",
        dir=destination.parent
    ) as temp:

        work = Path(temp).resolve()

        script = work / "convert.py"
        output = work / "result.FCStd"
        marker = work / "success.json"

        script.write_text(
            _make_script(
                source,
                output,
                marker,
                strict_geometry,
                validate_geometry
            ),
            encoding="utf-8"
        )

        # Prevent Blender Python environment conflicts
        env = os.environ.copy()

        env.pop("PYTHONHOME", None)
        env.pop("PYTHONPATH", None)

        # Flatpak filesystem permissions
        if (
            command[1:2] == ["run"]
            and command[-1] == "org.freecad.FreeCAD"
        ):
            command = [
                *command[:-1],
                f"--filesystem={source.parent}:ro",
                f"--filesystem={work}:rw",
                command[-1]
            ]

        # Execute FreeCAD conversion
        try:

            result = subprocess.run(
                [*command, str(script)],
                cwd=str(work),
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                check=False,
                creationflags=(
                    subprocess.CREATE_NO_WINDOW
                    if sys.platform == "win32"
                    else 0
                ),
            )

        except subprocess.TimeoutExpired as exc:

            raise RuntimeError(
                f"FreeCAD export timed out after "
                f"{timeout} seconds."
            ) from exc

        # Verify successful conversion
        if (
            result.returncode
            or not marker.is_file()
            or not output.is_file()
        ):

            raise RuntimeError(
                f"FreeCAD export failed "
                f"(exit {result.returncode}):\n"
                f"{result.stdout[-4000:]}"
            )

        # Read conversion report
        with marker.open(
            encoding="utf-8"
        ) as stream:

            report = json.load(stream)

        if report.get("count", 0) < 1:

            raise RuntimeError(
                "FreeCAD reported no imported geometry."
            )

        # Validate FCStd archive
        if not zipfile.is_zipfile(output):

            raise RuntimeError(
                "FreeCAD did not produce "
                "a valid FCStd archive."
            )

        with zipfile.ZipFile(output) as archive:

            if (
                "Document.xml" not in archive.namelist()
                or archive.testzip() is not None
            ):

                raise RuntimeError(
                    "FCStd archive is incomplete "
                    "or corrupted."
                )

        # Report geometry warnings without blocking export
        for note in report.get("warnings", []):

            LOG.warning("FreeCAD: %s", note)

        # Replace destination only after successful validation
        os.replace(output, destination)

    return str(destination)