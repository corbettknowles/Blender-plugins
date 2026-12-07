# Blender-Plugins

Open-source Blender plugins for CAD interoperability and 3D file format conversion, featuring CAD Bridge STEP (.step/.stp) and AC3D (.ac) import/export support.

## Available add-ons

| Add-on | Purpose | Validation |
| --- | --- | --- |
| CAD Bridge v0.1.3 | STEP import and export using Open CASCADE Technology (OCCT) | Blender 5.3 and SolidWorks |
| AC3D Import/Export | Import and export AC3D models | Import tested in Blender 5.3; original import tested using Space Shuttle fuselage geometry |

## CAD Bridge — STEP Import/Export

CAD Bridge connects Blender's polygonal modeling environment with traditional CAD applications. It converts suitable closed meshes into faceted boundary representation (B-rep) solid geometry for STEP export and tessellates imported STEP geometry into Blender meshes.

## Technical and Platform Limitations

See [LIMITATIONS.md](LIMITATIONS.md) for architectural
restrictions, platform compatibility, and unsupported functionality.

### Tested environment

- Blender 5.3
- Blender Python 3.13.13
- Windows
- `cadquery-ocp` 8.0.1.1.0 (Open CASCADE 8 Python bindings)
- SolidWorks (STEP import and geometry diagnostics)

Earlier Blender versions, Linux, macOS and Autodesk CAD applications have not yet been validated for CAD Bridge.

### Installation

1. Download the CAD Bridge v0.1.3 ZIP archive from the repository when published.
2. In Blender, open **Edit > Preferences > Add-ons** and choose **Install from Disk** from the add-on menu.
3. Select the ZIP archive and enable CAD Bridge.
4. Install the required OCP dependency using the integrated installer or the manual procedure below.
5. Restart Blender after installing dependencies or updating the add-on.

#### Recommended manual dependency installation (Windows)

Although CAD Bridge includes an integrated dependency installer, installing `cadquery-ocp` separately is recommended because the integrated installer may temporarily block the Blender interface.

Open PowerShell and run:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe" -m ensurepip --upgrade
& "C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe" -m pip install --user cadquery-ocp==8.0.1.1.0
```

Adjust the executable path to match your Blender installation. Restart Blender when installation completes. Use Blender's bundled Python rather than an unrelated system Python installation.

If OCP is not detected, the following commands in Blender's Python Console can help diagnose user-site package visibility:

```python
import site
site.addsitedir(site.getusersitepackages())
import OCP
```

### Usage

**STEP export:** Import or create a closed mesh in Blender. In Object Mode, select the intended mesh object and ensure unrelated objects (including the default cube) are not selected. Use the CAD Bridge STEP exporter from Blender's export menu, check the unit conversion setting, and save the STEP file. Open the result in your CAD application and inspect the imported geometry.

**STEP import:** Use the CAD Bridge STEP importer from Blender's import menu to open a `.step` or `.stp` file. Imported CAD faces are tessellated into polygonal geometry for use in Blender.

Blender and CAD applications may use different unit conventions. Verify scale against known dimensions before using converted geometry for engineering or manufacturing.

### SolidWorks validation

The developer tested an STL pipe converted to STEP using CAD Bridge v0.1.3. SolidWorks recognized the imported geometry as a solid body, and Import Diagnostics reported:

| Diagnostic | Result |
| --- | ---: |
| Faulty faces | 0 |
| Gaps between faces | 0 |
| Solid bodies | 1 |

STEP reimport into Blender was also successfully tested. These are initial functional tests, not a certification of dimensional accuracy or arbitrary geometry compatibility.

### Known limitations

- STEP solid export currently requires closed, watertight mesh geometry.
- FaceBuilder-generated head meshes containing open boundaries are currently unsupported for solid STEP export. This is a topology limitation, not a restriction on the native `.blend` file format.
- Exported geometry is faceted B-rep geometry; smooth analytical surface reconstruction is not currently guaranteed.
- Original CAD sketches, parametric constraints and feature history are not reconstructed.
- Complex assemblies, nested cavities and disconnected shells require further validation.
- The integrated dependency installer may temporarily block Blender's interface.
- Dimensional accuracy, broader platform compatibility and complex geometry remain subject to further testing.

## AC3D Import/Export

The AC3D add-on provides import/export support for the `.ac` file format, used in 3D modeling and simulation workflows, including FlightGear.

Install the AC3D add-on separately using Blender's add-on installation interface. It retains its existing version and compatibility metadata. AC3D import was successfully tested with Space Shuttle fuselage geometry during initial development and retested in Blender 5.3.

## Cross-plugin interoperability

Both add-ons use Blender's internal mesh representation, enabling the following intended workflow:

```text
AC3D (.ac) -> AC3D importer -> Blender mesh -> CAD Bridge -> STEP -> CAD application
```

End-to-end AC3D cockpit conversion has not yet been conclusively validated. An initial SolidWorks test displayed a cube rather than the intended cockpit; object selection or source loading may have contributed, but the cause has not been established. Independent testing is pending. Closed mesh requirements apply to this workflow.

## Reproducing the tests

For the baseline STEP test, import the original STL pipe, select it, export it to STEP, then open the result in SolidWorks. Inspect the solid body count, run Import Diagnostics, and compare dimensions and volume against the source geometry.

For cross-plugin testing, import the original AC3D cockpit into a clean Blender scene, select the intended cockpit geometry, export to STEP, and inspect the resulting CAD geometry. Report any selection, topology or conversion errors.

## Development roadmap

- Open mesh export as CAD surface bodies, including FaceBuilder compatibility.
- Automatic detection of open and closed geometry.
- Clearer object selection and export scope controls.
- Non-blocking dependency installation and progress reporting.
- Improved diagnostics and error messages.
- Analytical surface reconstruction and geometry simplification research.
- Additional Blender versions, operating systems and CAD application validation, including Autodesk Inventor or Fusion.

## Reporting issues

Please use GitHub Issues to report reproducible problems or request features. Include the add-on version, Blender version, operating system, OCP version (for CAD Bridge), source file format, reproduction steps, error messages and relevant screenshots. Share source models only if you have permission to redistribute them.
## SECURITY
NOTE PLEASE READ SECURITY.md
## Project status and licensing

CAD Bridge v0.1.3 is an early development release. Review converted geometry before relying on it for engineering or manufacturing. The project is intended for open-source distribution; consult the applicable license files once published. Third-party dependencies and test assets retain their respective licenses.
