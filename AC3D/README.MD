# AC3D Import/Export for Blender

**Current Version:** 1.1.0  
**Developer:** Corbett Knowles  
**Minimum Blender Version:** 4.0.0  
**Current Development Target:** Blender 5.3  
**Release Status:** Development / Pre-release

## Overview

AC3D Import/Export is a standalone Blender add-on designed to provide interoperability between Blender and the AC3D 3D model format (.ac), commonly used in flight simulation, aircraft modeling, game development, and other 3D modeling applications.

Version 1.1.0 introduces significant improvements to the original implementation, including enhanced geometry handling, material preservation, texture management, object hierarchy, and configurable import/export operations.

The add-on is developed as part of the Blender-Plugins project and requires no external Python dependencies.

## Features

### Import

- AC3D (.ac) file support.
- Partial AC3Dc and ACC format support.
- Recursive object hierarchy.
- Parent-child relationships and local transformations.
- Material and transparency handling.
- UV coordinate preservation.
- Automatic texture detection.
- Configurable texture search directories.
- Adjustable import scale.
- Configurable coordinate system conversion.
- Smooth and two-sided surface flags.
- Custom AC3D object metadata.
- Line geometry support.
- Geometry validation and error reporting.

### Export

- AC3Db file format output.
- Export all, selected, or visible objects.
- Optional application of Blender modifiers.
- Configurable export scale.
- Coordinate system conversion.
- Material and UV coordinate export.
- Relative texture paths.
- Object hierarchy preservation.
- Smooth and two-sided surface flags.
- Atomic file writing.
- Geometry validation and diagnostic reporting.

## Blender Compatibility

| Blender Version | Status |
| --- | --- |
| Blender 4.0 | Minimum declared version |
| Blender 4.x | Compatibility testing pending |
| Blender 5.x | Compatibility testing pending |
| Blender 5.3 | Primary development target |

The original minimum Blender version requirement has been retained to preserve intended backward compatibility.

Native runtime validation of version 1.1.0 is currently pending. Compatibility should not be considered fully verified until testing is completed.

## Installation

1. Download `AC3D_1.1.0.zip` from the GitHub Releases section.
2. Open Blender.
3. Navigate to **Edit > Preferences > Add-ons**.
4. Select **Install from Disk**.
5. Locate and select the downloaded ZIP archive.
6. Enable the AC3D Import/Export add-on.
7. Restart Blender if necessary.

If upgrading from an earlier version, disable and remove the previous installation before installing the updated release.

### Download

[Download AC3D Import/Export from GitHub Releases](https://github.com/corbettknowles/Blender-plugins/releases/tag/AC3D-v1.1.0)

## Usage

### Importing AC3D Models

1. Open Blender.
2. Navigate to **File > Import**.
3. Select the AC3D file format.
4. Locate the desired model.
5. Configure the import scale, coordinate orientation, and texture options.
6. Import the model.

### Exporting AC3D Models

1. Prepare the model in Blender.
2. Navigate to **File > Export**.
3. Select the AC3D file format.
4. Configure the export scope, scale, orientation, and modifier settings.
5. Select the destination filename.
6. Export the model.

## FlightGear Compatibility

AC3D is widely used within the FlightGear flight simulator community for aircraft, cockpit, scenery, and other simulation models.

This add-on is intended to support these workflows while preserving supported geometry, material information, texture references, object names, and hierarchical relationships.

Additional FlightGear interoperability and round-trip testing is planned.

## CAD Bridge Integration

AC3D Import/Export can be used alongside the CAD Bridge add-on to facilitate interoperability with traditional CAD applications.

The intended conversion workflow is:

**AC3D → Blender → CAD Bridge → STEP → CAD Application**

Potential applications include:

- Aircraft component modeling.
- Mechanical engineering.
- Reverse engineering.
- CAD interoperability.
- Simulation model conversion.
- Engineering visualization.

STEP solid conversion requires suitable closed mesh geometry. Successful conversion depends on the topology and complexity of the original model.

## Known Limitations

- Full AC3Dc and ACC compatibility is not yet implemented.
- Triangle-strip support remains under development.
- Material shader conversion is approximate.
- Multiple texture layers are not currently supported.
- Exact crease-normal preservation is not yet implemented.
- Packed Blender textures are not automatically extracted.
- Certain transformations may not be supported by external AC3D readers.
- Automatic geometry repair is not currently implemented.
- Complex model round-trip compatibility requires additional testing.

Users should retain backup copies of original models during development testing.

## Development Roadmap

Future development may include:

- Full AC3Dc and ACC format support.
- Batch file import and export.
- Optional automatic geometry repair.
- Advanced normal and crease preservation.
- Improved large-model processing performance.
- Enhanced texture and material conversion.
- Expanded FlightGear compatibility testing.
- Automated regression testing.
- Cross-platform compatibility testing.
- Integration into the planned Blender Engineering Suite.

## Reporting Issues

Please report bugs, compatibility problems, and feature requests through the centralized GitHub issue tracker.

[GitHub Issue Tracker](https://github.com/corbettknowles/Blender-plugins/issues)

When reporting an issue, please include:

- Blender version.
- AC3D add-on version.
- Operating system.
- Import or export operation.
- Error messages or console output.
- Steps required to reproduce the issue.
- Example models, when redistribution is permitted.

## Version History

### Version 1.1.0

- Enhanced AC3D parsing and validation.
- Added recursive object hierarchy support.
- Improved material and texture handling.
- Added configurable import and export scaling.
- Added coordinate system conversion.
- Added selected and visible object export.
- Added optional modifier application.
- Improved surface flag preservation.
- Added atomic export operations.
- Improved diagnostic reporting.
- Retained the declared Blender 4.0 minimum requirement.
- Updated development target to Blender 5.3.

### Version 1.0.0

- Initial modern AC3D import/export implementation.

## Project Information

**Developer:** Corbett Knowles

**Repository:** [Blender-Plugins](https://github.com/corbettknowles/Blender-plugins)

AC3D Import/Export is independently maintained as part of the Blender-Plugins project.

## Licensing

Consult the applicable project license for distribution, modification, and redistribution terms once published.

## AI Assistance Disclosure

Artificial intelligence tools were utilized to assist with technical development, code review, implementation improvements, debugging, and documentation preparation.

Final implementation decisions, runtime validation, release approval, and ongoing project maintenance remain the responsibility of the project developer.

---

AC3D Import/Export is an independent third-party add-on and is not officially affiliated with the Blender Foundation, AC3D, or the FlightGear project.
