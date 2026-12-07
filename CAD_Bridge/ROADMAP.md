# Development roadmap

## Current baseline — CAD Bridge v0.1.3

Preserve the verified STL-to-STEP solid workflow and OCP 8 compatibility. The AC3D add-on remains independently maintained.

## Proposed v0.1.4 priorities

- [ ] Reproduce and validate AC3D cockpit conversion end to end.
- [ ] Add topology preflight with clear open/non-manifold diagnostics.
- [ ] Investigate open mesh export as CAD surface bodies, including FaceBuilder models.
- [ ] Add explicit solid, surface and automatic export modes where feasible.
- [ ] Improve existing selected-only/all-scene controls with object names, counts and clearer export scope.
- [ ] Investigate non-blocking dependency installation with progress reporting.
- [ ] Add regression tests for the existing solid conversion path.

## Later research

- Analytical surface reconstruction and geometry simplification.
- Complex shells, cavities and assembly structure.
- Dimensional and tolerance validation.
- Autodesk Inventor and Fusion interoperability.
- Earlier Blender versions, Linux and macOS compatibility.

These are proposed priorities, not guaranteed features or release dates. Preserve original source geometry during experimental conversions.
