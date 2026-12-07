# ============================================================
# CAD Bridge (STEP)
# File: __init__.py
# Author: Corbett Knowles
# Version: 0.2.0
#
# Description:
# Blender add-on registration, user interface,
# and dependency management.
#
# Repository:
# https://github.com/corbettknowles/Blender-plugins
#
# License: See LICENSE file.
# Copyright (C) 2026 Corbett Knowles
# ============================================================


# ============================================================
# 01. ADD-ON METADATA
# ============================================================

bl_info = {
    'name': 'CAD Bridge (STEP)',
    'author': 'CAD Bridge contributors',
    'version': (0, 2, 0),
    'blender': (5, 0, 0),
    'location': 'File > Import / Export',
    'category': 'Import-Export',
}


# ============================================================
# 02. PYTHON AND BLENDER IMPORTS
# ============================================================

import importlib
import sys
import tempfile
from pathlib import Path

import bpy

from bpy_extras.io_utils import ImportHelper, ExportHelper

from bpy.props import (
    StringProperty,
    FloatProperty,
    BoolProperty,
    EnumProperty,
    IntProperty,
)


# ============================================================
# 03. CAD MODULE LOADING AND RELOAD
# ============================================================
#
# Reload existing modules when Blender reloads the add-on.
# Explicit module bindings support static code analysis.
# SolidWorks is restricted to Microsoft Windows.
#
# ============================================================

def _load_cad_module(name):

    existing = globals().get(name)

    if existing is not None:
        return importlib.reload(existing)

    return importlib.import_module(
        '.' + name,
        __package__
    )


STEP = _load_cad_module('STEP')

solidworks = (
    _load_cad_module('solidworks')
    if sys.platform == 'win32'
    else None
)

free_cad = _load_cad_module('free_cad')
brice_cad = _load_cad_module('brice_cad')
open_shape = _load_cad_module('open_shape')


# ============================================================
# 04. OCP DEPENDENCY INSTALLATION
# ============================================================

class InstallOCP(bpy.types.Operator):

    bl_idname = 'wm.cad_bridge_install_ocp'
    bl_label = 'Install CAD Bridge OCP dependency'

    bl_description = (
        'Download and install cadquery-ocp using '
        'Blender Python; internet required'
    )

    # --------------------------------------------------------
    # 04A. Installation confirmation
    # --------------------------------------------------------

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(
            self,
            event
        )

    # --------------------------------------------------------
    # 04B. Dependency installation execution
    # --------------------------------------------------------

    def execute(self, context):

        if not bpy.app.online_access:
            self.report(
                {'ERROR'},
                'Blender online access is disabled.'
            )
            return {'CANCELLED'}

        try:
            STEP.install_ocp()

        except Exception as exc:

            print(
                'CAD Bridge dependency installation:',
                repr(exc)
            )

            self.report({'ERROR'}, str(exc))

            return {'CANCELLED'}

        self.report(
            {'INFO'},
            'OCP installed and verified. '
            'Retry STEP import or export.'
        )

        return {'FINISHED'}


# ============================================================
# 05. ADD-ON PREFERENCES AND DEPENDENCY CHECKS
# ============================================================

# ------------------------------------------------------------
# 05A. Add-on preferences
# ------------------------------------------------------------

class CADBridgePreferences(bpy.types.AddonPreferences):

    bl_idname = __package__

    def draw(self, context):

        layout = self.layout

        layout.label(
            text='STEP dependency: cadquery-ocp '
                 '(internet required to install)'
        )

        layout.operator(InstallOCP.bl_idname)


# ------------------------------------------------------------
# 05B. Open CASCADE dependency verification
# ------------------------------------------------------------

def check_dependency(operator):

    try:

        STEP.require_ocp()

        return True

    except ImportError as exc:

        print(
            'CAD Bridge dependency:',
            repr(exc)
        )

        operator.report(
            {'WARNING'},
            'OCP unavailable. Confirm installation, '
            'then retry STEP operation.'
        )

        if bpy.app.online_access:

            bpy.ops.wm.cad_bridge_install_ocp(
                'INVOKE_DEFAULT'
            )

        else:

            operator.report(
                {'ERROR'},
                'Enable online access or install '
                'OCP manually.'
            )

        return False


# ============================================================
# 06. STEP EXPORT OPERATOR
# ============================================================

class ExportSTEP(bpy.types.Operator, ExportHelper):

    bl_idname = 'export_scene.cad_bridge_step'
    bl_label = 'Export STEP solid'
    filename_ext = '.step'

    # --------------------------------------------------------
    # 06A. STEP export properties
    # --------------------------------------------------------

    filter_glob: StringProperty(
        default='*.step;*.stp',
        options={'HIDDEN'}
    )

    mm_per_unit: FloatProperty(
        name='Millimeters per Blender unit',
        default=1000,
        min=0.000001
    )

    tolerance: FloatProperty(
        name='Sewing tolerance (mm)',
        default=0.0001,
        min=0.0000001
    )

    selected_only: BoolProperty(
        name='Selected objects only',
        default=True
    )

    # --------------------------------------------------------
    # 06B. STEP open mesh handling
    # --------------------------------------------------------

    open_meshes: EnumProperty(
        name='Open / non-solid meshes',
        default='SKIP',
        items=[
            (
                'SKIP',
                'Skip',
                'Export only closed single-shell '
                'solids and report the rest'
            ),
            (
                'SURFACE',
                'Export as surfaces',
                'Also sew open meshes into surface '
                'bodies. Slow: roughly 2 s per '
                '1,000 faces, so use it on selected '
                'panels, not a whole 200k-face scene'
            ),
            (
                'ERROR',
                'Stop with error',
                'Abort on the first mesh that '
                'is not a closed solid'
            )
        ]
    )

    # --------------------------------------------------------
    # 06C. STEP export execution
    # --------------------------------------------------------

    def execute(self, context):

        if not check_dependency(self):
            return {'CANCELLED'}

        try:

            stats = STEP.export_step(
                context,
                self.filepath,
                self.mm_per_unit,
                self.tolerance,
                self.selected_only,
                self.open_meshes
            )

        except Exception as exc:

            self.report({'ERROR'}, str(exc))

            return {'CANCELLED'}

        # ----------------------------------------------------
        # 06D. STEP export statistics and warnings
        # ----------------------------------------------------

        skipped = stats['skipped']

        note = (
            f"; skipped {len(skipped)} non-solid meshes "
            f"(first: {', '.join(skipped[:3])})"
            if skipped
            else ''
        )

        if skipped:

            self.report(
                {'WARNING'},
                f"STEP exported {stats['solids']} solids "
                f"+ {stats['surfaces']} surfaces, "
                f"{stats['faces']} faces{note}"
            )

        elif stats['faces'] > STEP.FACE_WARN:

            self.report(
                {'WARNING'},
                f"STEP exported with {stats['faces']} "
                "planar faces; curved meshes become "
                "faceted solids and may be slow in CAD. "
                "Decimate or use a lower-poly mesh."
            )

        else:

            self.report(
                {'INFO'},
                f"STEP export completed: "
                f"{stats['solids']} solids + "
                f"{stats['surfaces']} surfaces, "
                f"{stats['faces']} faces"
            )

        return {'FINISHED'}


# ============================================================
# 07. STEP IMPORT OPERATOR
# ============================================================

class ImportSTEP(bpy.types.Operator, ImportHelper):

    bl_idname = 'import_scene.cad_bridge_step'
    bl_label = 'Import STEP geometry'
    filename_ext = '.step'

    # --------------------------------------------------------
    # 07A. STEP import properties
    # --------------------------------------------------------

    filter_glob: StringProperty(
        default='*.step;*.stp',
        options={'HIDDEN'}
    )

    mm_per_unit: FloatProperty(
        name='Millimeters per Blender unit',
        default=1000,
        min=0.000001
    )

    deflection: FloatProperty(
        name='Mesh deflection (mm)',
        default=0.1,
        min=0.00001
    )

    # --------------------------------------------------------
    # 07B. STEP import execution
    # --------------------------------------------------------

    def execute(self, context):

        if not check_dependency(self):
            return {'CANCELLED'}

        try:

            STEP.import_step(
                context,
                self.filepath,
                self.mm_per_unit,
                self.deflection
            )

        except Exception as exc:

            self.report({'ERROR'}, str(exc))

            return {'CANCELLED'}

        return {'FINISHED'}


# ============================================================
# 08. NATIVE SOLIDWORKS EXPORT OPERATOR
# ============================================================
#
# Platform: Microsoft Windows only.
#
# Supported conversion routes:
#
# MESH - Direct OBJ import through SolidWorks.
# STEP - B-rep conversion through Open CASCADE.
#
# ============================================================

class ExportSLDPRT(bpy.types.Operator, ExportHelper):

    bl_idname = 'export_scene.cad_bridge_sldprt'
    bl_label = 'Export native SolidWorks part'
    filename_ext = '.sldprt'

    # --------------------------------------------------------
    # 08A. SolidWorks export properties
    # --------------------------------------------------------

    filter_glob: StringProperty(
        default='*.sldprt',
        options={'HIDDEN'}
    )

    mm_per_unit: FloatProperty(
        name='Millimeters per Blender unit',
        default=1000,
        min=0.000001
    )

    tolerance: FloatProperty(
        name='Sewing tolerance (mm)',
        default=0.0001,
        min=0.0000001
    )

    selected_only: BoolProperty(
        name='Selected objects only',
        default=True
    )

    # --------------------------------------------------------
    # 08B. SolidWorks conversion route selection
    # --------------------------------------------------------

    route: EnumProperty(
        name='Route',
        default='MESH',
        items=[
            (
                'MESH',
                'Mesh (SolidWorks imports it)',
                'Blender writes an OBJ and SolidWorks '
                'imports it through its API. Open meshes '
                'are fine; no OpenCASCADE needed. Body '
                'type follows your SolidWorks '
                'mesh-import setting'
            ),
            (
                'STEP',
                'B-rep (STEP via OpenCASCADE)',
                'Convert meshes to B-rep solids/surfaces '
                'first. Closed solids only unless the '
                'option below allows surfaces'
            )
        ]
    )

    # --------------------------------------------------------
    # 08C. SolidWorks open mesh handling
    # --------------------------------------------------------

    open_meshes: EnumProperty(
        name='Open meshes (STEP route only)',
        default='SKIP',
        items=[
            (
                'SKIP',
                'Skip',
                'Export only closed single-shell '
                'solids and report the rest'
            ),
            (
                'SURFACE',
                'Export as surfaces',
                'Also sew open meshes into surface '
                'bodies. Slow: roughly 2 s per '
                '1,000 faces, so use it on selected '
                'panels, not a whole 200k-face scene'
            ),
            (
                'ERROR',
                'Stop with error',
                'Abort on the first mesh that '
                'is not a closed solid'
            )
        ]
    )

    # --------------------------------------------------------
    # 08D. SolidWorks platform verification
    # --------------------------------------------------------

    @classmethod
    def poll(cls, context):

        return sys.platform == 'win32'

    # --------------------------------------------------------
    # 08E. SolidWorks export execution
    # --------------------------------------------------------

    def execute(self, context):

        if sys.platform != 'win32':

            self.report(
                {'ERROR'},
                'SolidWorks export requires Windows.'
            )

            return {'CANCELLED'}

        try:

            result = solidworks.export_part(
                context,
                self.filepath,
                self.mm_per_unit,
                self.tolerance,
                self.selected_only,
                self.open_meshes,
                self.route
            )

        except Exception as exc:

            self.report({'ERROR'}, str(exc))

            return {'CANCELLED'}

        # ----------------------------------------------------
        # 08F. SolidWorks export statistics
        # ----------------------------------------------------

        if result.get('route') == 'MESH':

            self.report(
                {'INFO'},
                "Saved part via SolidWorks mesh import "
                f"(solid bodies: "
                f"{result.get('solid_bodies')}, "
                f"surface bodies: "
                f"{result.get('surface_bodies')}; "
                "graphics bodies are not counted); "
                f"warnings={result['warnings']}"
            )

            return {'FINISHED'}

        self.report(
            {
                'WARNING'
                if result.get('faces', 0) > STEP.FACE_WARN
                else 'INFO'
            },
            f"Saved {result['solid_bodies']} solid bodies, "
            f"{result.get('faces', '?')} faces; "
            f"warnings={result['warnings']}"
        )

        return {'FINISHED'}


# ============================================================
# 09. EXTENDED CAD EXPORT OPERATOR
# ============================================================
#
# FreeCAD:
# Native FCStd document export.
#
# BricsCAD:
# Native DWG document export.
#
# Onshape:
# Authenticated cloud CAD document integration.
#
# ============================================================

class CADBRIDGE_OT_ExternalExport(bpy.types.Operator):

    bl_idname = 'cadbridge.external_export'
    bl_label = 'CAD Bridge External Export'

    bl_description = (
        'Export geometry to an external CAD platform'
    )

    bl_options = {'INTERNAL'}

    # --------------------------------------------------------
    # 09A. CAD platform selection
    # --------------------------------------------------------

    target: EnumProperty(
        name='CAD Platform',
        items=[
            (
                'FREECAD',
                'FreeCAD',
                'Export native FCStd document'
            ),
            (
                'BRICSCAD',
                'BricsCAD',
                'Export native DWG drawing'
            ),
            (
                'ONSHAPE',
                'Onshape',
                'Upload geometry to Onshape'
            ),
        ],
        default='FREECAD'
    )

    # --------------------------------------------------------
    # 09B. Geometry source selection
    # --------------------------------------------------------

    source_mode: EnumProperty(
        name='Geometry Source',
        items=[
            (
                'SELECTED',
                'Selected Blender Objects',
                'Export selected meshes through OBJ'
            ),
            (
                'FILE',
                'Existing CAD File',
                'Use an existing STEP, OBJ or STL file'
            ),
        ],
        default='SELECTED'
    )

    # --------------------------------------------------------
    # 09C. Source and destination file properties
    # --------------------------------------------------------

    source_path: StringProperty(
        name='Source File',
        subtype='FILE_PATH'
    )

    filepath: StringProperty(
        name='Output File',
        subtype='FILE_PATH'
    )

    executable: StringProperty(
        name='CAD Executable',
        subtype='FILE_PATH',
        description='Leave blank for automatic detection'
    )

    blank_dwg: StringProperty(
        name='Blank DWG Template',
        subtype='FILE_PATH'
    )

    document_url: StringProperty(
        name='Onshape Workspace URL'
    )

    # --------------------------------------------------------
    # 09D. Conversion and geometry properties
    # --------------------------------------------------------

    timeout: IntProperty(
        name='Timeout (seconds)',
        default=600,
        min=30,
        max=7200
    )

    millimeters_per_unit: FloatProperty(
        name='Millimeters per Blender Unit',
        default=1000.0,
        min=0.000001
    )

    validate_geometry: BoolProperty(
        name='Validate B-rep Geometry',
        default=True
    )

    strict_geometry: BoolProperty(
        name='Strict Geometry Validation',
        default=False
    )

    flatten_assemblies: BoolProperty(
        name='Flatten Assemblies',
        default=False
    )

    # --------------------------------------------------------
    # 09E. File overwrite and cloud authorization
    # --------------------------------------------------------

    overwrite: BoolProperty(
        name='Overwrite Existing File',
        default=False,
        options={'SKIP_SAVE'}
    )

    confirm_upload: BoolProperty(
        name='Authorize Cloud Upload',
        default=False,
        description=(
            'Authorize transfer of geometry to Onshape'
        ),
        options={'SKIP_SAVE'}
    )

    # --------------------------------------------------------
    # 09F. Mesh measurement units
    # --------------------------------------------------------

    mesh_units: EnumProperty(
        name='Existing Mesh Units',
        items=[
            ('millimeter', 'Millimeters', ''),
            ('centimeter', 'Centimeters', ''),
            ('meter', 'Meters', ''),
            ('inch', 'Inches', ''),
            ('foot', 'Feet', ''),
            ('yard', 'Yards', ''),
        ],
        default='millimeter'
    )

    # --------------------------------------------------------
    # 09G. Configuration dialog invocation
    # --------------------------------------------------------

    def invoke(self, context, event):

        self.confirm_upload = False
        self.overwrite = False

        return context.window_manager.invoke_props_dialog(
            self,
            width=550
        )

    # --------------------------------------------------------
    # 09H. External CAD configuration interface
    # --------------------------------------------------------

    def draw(self, context):

        layout = self.layout

        layout.prop(self, 'target')
        layout.prop(self, 'source_mode')

        # Existing source file selection

        if self.source_mode == 'FILE':

            layout.prop(self, 'source_path')

            if self.target == 'ONSHAPE':

                layout.prop(self, 'mesh_units')

        # Selected Blender object configuration

        else:

            layout.prop(
                self,
                'millimeters_per_unit'
            )

            layout.label(
                text='Selected objects exported '
                     'as OBJ mesh geometry'
            )

        layout.separator()

        # ----------------------------------------------------
        # 09H-1. FreeCAD configuration
        # ----------------------------------------------------

        if self.target == 'FREECAD':

            layout.prop(self, 'filepath')
            layout.prop(self, 'executable')

            if self.source_mode == 'FILE':

                layout.prop(
                    self,
                    'validate_geometry'
                )

                layout.prop(
                    self,
                    'strict_geometry'
                )

        # ----------------------------------------------------
        # 09H-2. BricsCAD configuration
        # ----------------------------------------------------

        elif self.target == 'BRICSCAD':

            layout.prop(self, 'filepath')
            layout.prop(self, 'executable')
            layout.prop(self, 'blank_dwg')

            layout.label(
                text='Close existing BricsCAD sessions.'
            )

            layout.label(
                text='Use a millimeter DWG template '
                     'for millimeter OBJ.'
            )

        # ----------------------------------------------------
        # 09H-3. Onshape cloud configuration
        # ----------------------------------------------------

        elif self.target == 'ONSHAPE':

            layout.prop(
                self,
                'document_url'
            )

            layout.prop(
                self,
                'flatten_assemblies'
            )

            box = layout.box()

            box.label(
                text='External cloud upload',
                icon='ERROR'
            )

            box.label(
                text='Geometry will be transferred '
                     'to Onshape.'
            )

            box.label(
                text='Free-plan documents are public.'
            )

            box.prop(
                self,
                'confirm_upload'
            )

        # ----------------------------------------------------
        # 09H-4. Common export configuration
        # ----------------------------------------------------

        if self.target != 'ONSHAPE':

            layout.prop(
                self,
                'overwrite'
            )

        layout.prop(
            self,
            'timeout'
        )

    # --------------------------------------------------------
    # 09I. File path resolution
    # --------------------------------------------------------

    def _resolve_path(self, value):

        if not value.strip():

            raise ValueError(
                'A required file path is missing.'
            )

        return Path(
            bpy.path.abspath(value)
        ).expanduser().resolve()

    # --------------------------------------------------------
    # 09J. Output path and extension validation
    # --------------------------------------------------------

    def _output_path(self, extension):

        destination = self._resolve_path(
            self.filepath
        )

        if not destination.suffix:

            destination = destination.with_suffix(
                extension
            )

        elif (
            destination.suffix.lower()
            != extension.lower()
        ):

            raise ValueError(
                f'Output must end in {extension}'
            )

        if (
            destination.exists()
            and not self.overwrite
        ):

            raise FileExistsError(
                f'Output already exists: {destination}'
            )

        if not destination.parent.is_dir():

            raise FileNotFoundError(
                'Output directory does not exist.'
            )

        return destination

    # --------------------------------------------------------
    # 09K. Temporary OBJ geometry generation
    # --------------------------------------------------------

    def _export_obj(self, context, directory):

        if context.mode != 'OBJECT':

            raise RuntimeError(
                'Switch Blender to Object Mode.'
            )

        selected = context.selected_objects

        if not selected:

            raise RuntimeError(
                'Select at least one mesh object.'
            )

        if any(
            obj.type != 'MESH'
            for obj in selected
        ):

            raise RuntimeError(
                'Select only mesh objects.'
            )

        # ----------------------------------------------------
        # 09K-1. OBJ scale validation
        # ----------------------------------------------------

        scale = (
            bpy.ops.wm.obj_export
            .get_rna_type()
            .properties['global_scale']
        )

        if not (
            scale.hard_min
            <= self.millimeters_per_unit
            <= scale.hard_max
        ):

            raise ValueError(
                'OBJ scale is outside Blender '
                'exporter limits.'
            )

        # ----------------------------------------------------
        # 09K-2. Temporary OBJ destination
        # ----------------------------------------------------

        destination = (
            Path(directory) / 'geometry.obj'
        )

        # ----------------------------------------------------
        # 09K-3. Blender OBJ export execution
        # ----------------------------------------------------

        result = bpy.ops.wm.obj_export(
            filepath=str(destination),
            export_selected_objects=True,
            apply_modifiers=True,
            export_materials=False,
            export_triangulated_mesh=True,
            export_animation=False,
            forward_axis='Y',
            up_axis='Z',
            global_scale=self.millimeters_per_unit,
        )

        # ----------------------------------------------------
        # 09K-4. Temporary OBJ verification
        # ----------------------------------------------------

        if 'FINISHED' not in result:

            raise RuntimeError(
                'Temporary OBJ export failed.'
            )

        if (
            not destination.is_file()
            or destination.stat().st_size == 0
        ):

            raise RuntimeError(
                'Temporary OBJ geometry is missing.'
            )

        return destination

    # --------------------------------------------------------
    # 09L. Platform and network authorization checks
    # --------------------------------------------------------

    def _check_target(self):

        # BricsCAD platform verification

        if self.target == 'BRICSCAD':

            if (
                sys.platform != 'win32'
                and not sys.platform.startswith('linux')
            ):

                raise RuntimeError(
                    'BricsCAD automation requires '
                    'Windows or Linux.'
                )

        # Onshape cloud authorization

        elif self.target == 'ONSHAPE':

            if not bpy.app.online_access:

                raise RuntimeError(
                    'Blender online access is disabled.'
                )

            if not self.confirm_upload:

                raise RuntimeError(
                    'Cloud upload was not authorized.'
                )

            open_shape.parse_document_url(
                self.document_url
            )

    # --------------------------------------------------------
    # 09M. CAD conversion backend dispatch
    # --------------------------------------------------------

    def _convert(self, source):

        extension = source.suffix.lower()

        allowed = (
            '.step',
            '.stp',
            '.obj'
        )

        if self.target == 'ONSHAPE':

            allowed += ('.stl',)

        if extension not in allowed:

            raise ValueError(
                'Supported source formats: '
                + ', '.join(allowed)
            )

        if source.stat().st_size == 0:

            raise ValueError(
                'Source file is empty.'
            )

        # Resolve optional CAD executable path

        executable = None

        if (
            self.target != 'ONSHAPE'
            and self.executable.strip()
        ):

            executable = str(
                self._resolve_path(
                    self.executable
                )
            )

        # ----------------------------------------------------
        # 09M-1. FreeCAD native FCStd export
        # ----------------------------------------------------

        if self.target == 'FREECAD':

            return free_cad.export_freecad(
                source,
                self._output_path('.FCStd'),
                freecad_executable=executable,
                timeout=self.timeout,
                strict_geometry=self.strict_geometry,
                validate_geometry=self.validate_geometry,
            )

        # ----------------------------------------------------
        # 09M-2. BricsCAD native DWG export
        # ----------------------------------------------------

        if self.target == 'BRICSCAD':

            return brice_cad.export_bricscad(
                source,
                self._output_path('.dwg'),
                blank_dwg=self._resolve_path(
                    self.blank_dwg
                ),
                bricscad_executable=executable,
                timeout=self.timeout,
            )

        # ----------------------------------------------------
        # 09M-3. Onshape cloud CAD export
        # ----------------------------------------------------

        if self.target == 'ONSHAPE':

            self._check_target()

            units = (
                'millimeter'
                if self.source_mode == 'SELECTED'
                else self.mesh_units
            )

            result = open_shape.export_onshape(
                source,
                self.document_url,
                timeout=self.timeout,
                flatten_assemblies=self.flatten_assemblies,
                mesh_units=units,
                confirm_upload=True,
            )

            return result['document_url']

        # Unsupported CAD target

        raise RuntimeError(
            'Unsupported CAD target.'
        )

    # --------------------------------------------------------
    # 09N. Main external CAD export execution
    # --------------------------------------------------------

    def execute(self, context):

        wm = context.window_manager

        progress_started = False

        try:

            # ------------------------------------------------
            # 09N-1. Initial platform verification
            # ------------------------------------------------

            self._check_target()

            # ------------------------------------------------
            # 09N-2. Progress indicator initialization
            # ------------------------------------------------

            wm.progress_begin(0, 100)

            progress_started = True

            wm.progress_update(10)

            # ------------------------------------------------
            # 09N-3. Existing CAD source file conversion
            # ------------------------------------------------

            if self.source_mode == 'FILE':

                source = self._resolve_path(
                    self.source_path
                )

                if not source.is_file():

                    raise FileNotFoundError(
                        f'Source not found: {source}'
                    )

                result = self._convert(source)

            # ------------------------------------------------
            # 09N-4. Selected Blender geometry conversion
            # ------------------------------------------------

            else:

                with tempfile.TemporaryDirectory(
                    prefix='cad_bridge_export_'
                ) as directory:

                    source = self._export_obj(
                        context,
                        directory
                    )

                    wm.progress_update(30)

                    result = self._convert(source)

            # ------------------------------------------------
            # 09N-5. Successful export notification
            # ------------------------------------------------

            wm.progress_update(100)

            print(
                '[CAD Bridge] Export completed:',
                result
            )

            self.report(
                {'INFO'},
                f'Export completed: {result}'
            )

            return {'FINISHED'}

        # ----------------------------------------------------
        # 09N-6. Export failure handling
        # ----------------------------------------------------

        except Exception as exc:

            print(
                '[CAD Bridge] Export failed:',
                repr(exc)
            )

            self.report(
                {'ERROR'},
                str(exc)
            )

            return {'CANCELLED'}

        # ----------------------------------------------------
        # 09N-7. Authorization and progress cleanup
        # ----------------------------------------------------

        finally:

            self.confirm_upload = False
            self.overwrite = False

            if progress_started:

                wm.progress_end()


# ============================================================
# 10. ADDITIONAL CAD FORMATS SUBMENU
# ============================================================

class CADBRIDGE_MT_ExternalExport(bpy.types.Menu):

    bl_idname = 'CADBRIDGE_MT_external_export'

    bl_label = 'CAD Bridge - Additional CAD Formats'

    def draw(self, context):

        layout = self.layout

        layout.operator_context = 'INVOKE_DEFAULT'

        # ----------------------------------------------------
        # 10A. FreeCAD menu registration
        # ----------------------------------------------------

        layout.operator(
            CADBRIDGE_OT_ExternalExport.bl_idname,
            text='FreeCAD (.FCStd)'
        ).target = 'FREECAD'

        # ----------------------------------------------------
        # 10B. BricsCAD menu registration
        # ----------------------------------------------------

        if (
            sys.platform == 'win32'
            or sys.platform.startswith('linux')
        ):

            layout.operator(
                CADBRIDGE_OT_ExternalExport.bl_idname,
                text='BricsCAD (.dwg)'
            ).target = 'BRICSCAD'

        # ----------------------------------------------------
        # 10C. Onshape menu registration
        # ----------------------------------------------------

        layout.operator(
            CADBRIDGE_OT_ExternalExport.bl_idname,
            text='Onshape (Cloud)'
        ).target = 'ONSHAPE'


# ============================================================
# 11. CLASS LIST AND MAIN MENU INTEGRATION
# ============================================================

# ------------------------------------------------------------
# 11A. Complete Blender class registration list
# ------------------------------------------------------------

classes = (
    InstallOCP,
    CADBridgePreferences,
    ExportSTEP,
    ImportSTEP,
    ExportSLDPRT,
    CADBRIDGE_OT_ExternalExport,
    CADBRIDGE_MT_ExternalExport,
)


# ------------------------------------------------------------
# 11B. Main Blender export menu
# ------------------------------------------------------------

def menu_export(self, context):

    self.layout.operator_context = 'INVOKE_DEFAULT'

    # Independent STEP export

    self.layout.operator(
        ExportSTEP.bl_idname,
        text='STEP CAD Solid (.step)'
    )

    # Native SolidWorks export: Windows only

    if sys.platform == 'win32':

        self.layout.operator(
            ExportSLDPRT.bl_idname,
            text='SolidWorks Part (.sldprt)'
        )

    # Additional external CAD formats

    self.layout.menu(
        CADBRIDGE_MT_ExternalExport.bl_idname
    )


# ------------------------------------------------------------
# 11C. Main Blender import menu
# ------------------------------------------------------------

def menu_import(self, context):

    self.layout.operator_context = 'INVOKE_DEFAULT'

    self.layout.operator(
        ImportSTEP.bl_idname,
        text='STEP CAD Geometry (.step)'
    )


# ============================================================
# 12. REGISTRATION STATE AND UNREGISTRATION
# ============================================================
#
# Track successfully registered classes and menu callbacks.
# These lists allow rollback if registration fails.
#
# ============================================================

_registered_classes = []

_registered_menus = []


# ------------------------------------------------------------
# 12A. Main add-on unregistration
# ------------------------------------------------------------

def unregister():

    # Remove registered menu callbacks

    while _registered_menus:

        menu, callback = _registered_menus[-1]

        menu.remove(callback)

        _registered_menus.pop()

    # Unregister classes in reverse registration order

    while _registered_classes:

        bpy.utils.unregister_class(
            _registered_classes[-1]
        )

        _registered_classes.pop()


# ============================================================
# 13. MAIN ADD-ON REGISTRATION
# ============================================================

def register():

    try:

        # ----------------------------------------------------
        # 13A. Register Blender classes
        # ----------------------------------------------------

        for cls in classes:

            bpy.utils.register_class(cls)

            _registered_classes.append(cls)

        # ----------------------------------------------------
        # 13B. Register import and export menu callbacks
        # ----------------------------------------------------

        for menu, callback in (
            (
                bpy.types.TOPBAR_MT_file_export,
                menu_export
            ),
            (
                bpy.types.TOPBAR_MT_file_import,
                menu_import
            ),
        ):

            menu.append(callback)

            _registered_menus.append(
                (menu, callback)
            )

    # --------------------------------------------------------
    # 13C. Rollback incomplete registration
    # --------------------------------------------------------

    except Exception:

        unregister()

        raise

    # --------------------------------------------------------
    # 13D. Successful registration notification
    # --------------------------------------------------------

    print(
        '[CAD Bridge] 0.2.0 registered'
    )


# ============================================================
# END OF FILE
# CAD Bridge (STEP)
# __init__.py
# Version 0.2.0
# Copyright (C) 2026 Corbett Knowles
# ============================================================