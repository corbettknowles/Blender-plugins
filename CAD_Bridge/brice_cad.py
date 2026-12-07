# ============================================================
# CAD Bridge (STEP)
# File: brice_cad.py
# Maintainer: Corbett Knowles
# Version: 0.2.0 (development)
# Copyright (C) 2026 Corbett Knowles
# SPDX-License-Identifier: AGPL-3.0-only
#
# Description:
# Native BricsCAD DWG export using external BricsCAD
# command-line automation and AutoLISP scripting.
#
# Supported input formats:
# STEP, STP and OBJ
#
# Target platforms:
# Windows and Linux
#
# Repository:
# https://github.com/corbettknowles/Blender-plugins
# ============================================================

import logging
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


LOG = logging.getLogger(__name__)


def _version_key(path):
    """Extract numeric installation version."""

    return tuple(
        int(n) for n in re.findall(
            r"\d+", str(path.parent)
        )
    )


def _check_executable(path):
    """Validate BricsCAD executable."""

    path = Path(path).expanduser().absolute()

    if not path.is_file():
        raise FileNotFoundError(
            f"BricsCAD executable not found: {path}"
        )

    if not os.access(path, os.X_OK):
        raise PermissionError(
            f"BricsCAD executable is not accessible: {path}"
        )

    return str(path)


def find_bricscad(executable=None):
    """Locate the installed BricsCAD executable."""

    if (
        sys.platform != "win32"
        and not sys.platform.startswith("linux")
    ):
        raise NotImplementedError(
            "BricsCAD automation is currently "
            "targeted at Windows and Linux."
        )

    # User-specified executable
    if executable is not None:
        return _check_executable(executable)

    # Search system PATH
    for name in (
        "bricscad.exe",
        "bricscad",
        "BricsCAD"
    ):

        found = shutil.which(name)

        if found:
            return _check_executable(found)

    candidates = []

    # Windows installation detection
    if sys.platform == "win32":

        roots = [
            os.environ.get("ProgramFiles"),
            os.environ.get("ProgramFiles(x86)")
        ]

        for root in filter(None, roots):

            base = Path(root) / "Bricsys"

            candidates.extend(
                base.glob(
                    "BricsCAD*/bricscad.exe"
                )
            )

    # Linux installation detection
    elif sys.platform.startswith("linux"):

        candidates.extend([
            Path("/usr/bin/bricscad"),
            Path("/usr/local/bin/bricscad"),
        ])

        roots = [
            Path("/opt/bricsys"),
            Path("/opt/Bricsys"),
            Path("/opt/bricscad"),
        ]

        for root in roots:

            if root.is_dir():

                candidates.extend(
                    root.glob("*/bricscad")
                )

                candidates.extend(
                    root.glob("*/*/bricscad")
                )

    candidates.sort(
        key=_version_key,
        reverse=True
    )

    for path in candidates:

        if path.is_file() and os.access(path, os.X_OK):
            return str(path)

    raise FileNotFoundError(
        "BricsCAD was not detected. Install BricsCAD "
        "or specify its executable manually."
    )


def _lisp_string(value):
    """Escape a filesystem path for AutoLISP."""

    value = str(value)

    if any(ord(char) < 32 for char in value):

        raise ValueError(
            "Control characters are not permitted "
            "in BricsCAD script paths."
        )

    value = value.replace("\\", "\\\\")
    value = value.replace('"', '\\"')

    return '"' + value + '"'


def _make_script(source, drawing, marker):
    """Generate the temporary BricsCAD script."""

    source = _lisp_string(source)
    drawing = _lisp_string(drawing)
    marker = _lisp_string(marker)

    lisp = f'''
(defun cadbridge-write-status (message / stream)

    (setq stream (open {marker} "w"))

    (if stream
        (progn
            (write-line message stream)
            (close stream)
        )
    )
)

(defun cadbridge-convert (/ app doc docs model result)

    (vl-load-com)

    (setq app (vlax-get-acad-object))
    (setq doc (vla-get-ActiveDocument app))
    (setq docs (vla-get-Documents app))

    ;; Protect unrelated drawings
    (cond

        ((/= (strcase (vla-get-FullName doc))
             (strcase {drawing}))

            (cadbridge-write-status
                "ERROR: Unexpected active drawing"
            )
        )

        ((/= (vla-get-Count docs) 1)

            (cadbridge-write-status
                "ERROR: Other drawings are open"
            )
        )

        (T

            (setq model (vla-get-ModelSpace doc))

            (if (/= (vla-get-Count model) 0)

                (cadbridge-write-status
                    "ERROR: Template is not empty"
                )

                (progn

                    (setvar "TILEMODE" 1)

                    ;; Import STEP or OBJ
                    (setq result
                        (vl-catch-all-apply
                            'vl-cmdf
                            (list "_.-IMPORT" {source})
                        )
                    )

                    (cond

                        ((vl-catch-all-error-p result)

                            (cadbridge-write-status
                                (strcat
                                    "ERROR: "
                                    (vl-catch-all-error-message result)
                                )
                            )
                        )

                        ((/= 0 (logand 1 (getvar "CMDACTIVE")))

                            (cadbridge-write-status
                                "ERROR: Import command incomplete"
                            )
                        )

                        ((= (vla-get-Count model) 0)

                            (cadbridge-write-status
                                "ERROR: No geometry imported"
                            )
                        )

                        (T

                            ;; Save temporary native DWG
                            (setq result
                                (vl-catch-all-apply
                                    'vla-Save
                                    (list doc)
                                )
                            )

                            (if (vl-catch-all-error-p result)

                                (cadbridge-write-status
                                    (strcat
                                        "ERROR: "
                                        (vl-catch-all-error-message result)
                                    )
                                )

                                (progn

                                    (cadbridge-write-status "OK")
                                    (command "_.QUIT")

                                )
                            )
                        )
                    )
                )
            )
        )
    )

    (princ)
)
'''

    # Write complete LISP expressions on single script lines.
    # Strip comments before joining the expressions.

    lines = []

    for line in lisp.splitlines():

        line = line.strip()

        if line and not line.startswith(";"):
            lines.append(line)

    return (
        "(progn "
        + " ".join(lines)
        + " (cadbridge-convert))\n"
    )


def _validate_dwg(filepath):
    """Check basic native DWG file signature."""

    path = Path(filepath)

    if not path.is_file():

        raise RuntimeError(
            "BricsCAD did not produce a DWG file."
        )

    if path.stat().st_size < 128:

        raise RuntimeError(
            "Generated DWG file is incomplete."
        )

    with path.open("rb") as stream:

        signature = stream.read(6)

    if not re.fullmatch(rb"AC10[0-9]{2}", signature):

        raise RuntimeError(
            "Generated file has an invalid DWG signature."
        )


def export_bricscad(
    source_path,
    filepath,
    blank_dwg,
    bricscad_executable=None,
    *,
    timeout=600
):
    """
    Convert STEP, STP or OBJ geometry into native DWG.

    A blank DWG is required as a temporary drawing template.

    Close existing BricsCAD sessions before starting
    automated conversion.
    """

    source = Path(
        source_path
    ).expanduser().resolve(strict=True)

    destination = Path(
        filepath
    ).expanduser().absolute()

    template = Path(
        blank_dwg
    ).expanduser().resolve(strict=True)

    # Validate input format
    if (
        not source.is_file()
        or source.suffix.lower() not in (
            ".step",
            ".stp",
            ".obj"
        )
    ):

        raise ValueError(
            "A valid STEP, STP or OBJ file is required."
        )

    if source.stat().st_size == 0:

        raise ValueError(
            "Source geometry file is empty."
        )

    # Validate destination format
    if destination.suffix.lower() != ".dwg":

        raise ValueError(
            "Destination must end in .dwg."
        )

    if not destination.parent.is_dir():

        raise FileNotFoundError(
            f"Output directory not found: "
            f"{destination.parent}"
        )

    # Validate blank drawing template
    if template.suffix.lower() != ".dwg":

        raise ValueError(
            "The template must be a blank DWG file."
        )

    _validate_dwg(template)

    if destination.resolve() == template:

        raise ValueError(
            "Output must not overwrite the blank template."
        )

    if timeout <= 0:

        raise ValueError(
            "Timeout must be positive."
        )

    executable = find_bricscad(
        bricscad_executable
    )

    # Temporary conversion workspace
    with tempfile.TemporaryDirectory(
        prefix="cad_bridge_bricscad_",
        dir=destination.parent,
        ignore_cleanup_errors=True
    ) as temp:

        work = Path(temp).resolve()

        drawing = work / "result.dwg"
        script = work / "convert.scr"
        marker = work / "status.txt"

        # Protect the original blank drawing
        shutil.copyfile(template, drawing)

        # Generate the BricsCAD automation script
        script.write_text(
            _make_script(
                source,
                drawing,
                marker
            ),
            encoding="utf-8"
        )

        # Prevent Blender Python environment conflicts
        env = os.environ.copy()

        env.pop("PYTHONHOME", None)
        env.pop("PYTHONPATH", None)

        # Platform-specific startup arguments
        if sys.platform == "win32":

            command = [
                executable,
                str(drawing),
                "/automation",
                "/B",
                str(script)
            ]

        else:

            command = [
                executable,
                str(drawing),
                "-b",
                str(script)
            ]

        LOG.info(
            "Starting BricsCAD conversion: %s",
            source
        )

        # Execute external BricsCAD process
        try:

            result = subprocess.run(
                command,
                cwd=str(work),
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                check=False
            )

        except subprocess.TimeoutExpired as exc:

            status = (
                marker.read_text(
                    encoding="utf-8",
                    errors="replace"
                ).strip()
                if marker.is_file()
                else "No conversion status available."
            )

            raise RuntimeError(
                f"BricsCAD conversion timed out "
                f"after {timeout} seconds.\n"
                f"{status}"
            ) from exc

        # Verify application exit status
        if result.returncode != 0:

            raise RuntimeError(
                f"BricsCAD exited with code "
                f"{result.returncode}:\n"
                f"{result.stdout[-4000:]}"
            )

        # Verify conversion completion marker
        if not marker.is_file():

            raise RuntimeError(
                "BricsCAD did not report successful "
                "conversion. Check licensing, startup "
                "settings and import compatibility."
            )

        status = marker.read_text(
            encoding="utf-8",
            errors="replace"
        ).strip()

        if status != "OK":

            raise RuntimeError(
                f"BricsCAD conversion failed: {status}"
            )

        # Verify generated native drawing
        _validate_dwg(drawing)

        # Replace destination only after success
        os.replace(drawing, destination)

        LOG.info(
            "BricsCAD export completed: %s",
            destination
        )

    return str(destination)