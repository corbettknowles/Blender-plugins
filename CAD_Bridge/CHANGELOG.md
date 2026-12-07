# Changelog

This file tracks CAD Bridge development. AC3D version history is maintained separately; no unverified version numbers are assigned here.

## CAD Bridge v0.1.3

- Added a user-confirmed integrated cadquery-ocp dependency installer and add-on preferences entry.
- Retained OCP static-method compatibility handling.
- Developer-reported validation: STL pipe exported to STEP and imported into SolidWorks as one solid body, with zero faulty faces and zero gaps.
- Known limitations: open meshes, blocking dependency installation and pending AC3D cockpit interoperability validation.

## CAD Bridge v0.1.2

- Added compatibility handling for OCP static methods with and without the `_s` suffix.
- Addressed the observed `TopoDS.Shell_s` compatibility failure.

## CAD Bridge v0.1.1

- Early development iteration of the STEP bridge.
- Detailed historical changes are not independently documented here.

## CAD Bridge v0.1.0

- Initial experimental STEP import/export prototype using faceted B-rep solid construction and STEP tessellation.

See [ROADMAP.md](ROADMAP.md) for planned work. Planned features are not part of the current release.
