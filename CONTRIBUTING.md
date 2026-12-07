# Contributing

Feedback, reproducible bug reports, tests and proposed improvements are welcome. Use GitHub Issues to discuss substantial changes before submitting a pull request.

## Bug reports

Include the plugin name and version, Blender version, OS, Python and OCP versions (for CAD Bridge), source format, exact reproduction steps, selected objects, unit scale, error text and screenshots. State expected and actual behavior. For CAD import problems include the target CAD application/version and diagnostic results. Attach a minimal source model only if you have permission to share it.

## Pull requests

- Keep changes focused and identify the affected add-on.
- Explain the technical reason for the change and any compatibility implications.
- Include reproduction steps and relevant test results.
- Preserve the validated closed-solid workflow when changing topology handling.
- Do not bundle third-party dependencies or assets without reviewing their licenses.

The project license must be established before contributions are accepted under specific licensing terms. See [TESTING.md](TESTING.md) for the current test matrix.

## Continuous Integration Resource Management

Contributors are expected to perform reasonable local testing, syntax validation, security review, and regression testing before submitting a pull request.

GitHub Actions must not be treated as a substitute for local development and debugging.

Each pull request must contain one consolidated commit representing a complete, logically cohesive modification.

Repeated submissions of incomplete or insufficiently tested code that unnecessarily consume continuous integration resources may result in the pull request being closed at the maintainer's discretion.

Reasonable corrections resulting from legitimate testing failures or maintainer feedback are permitted. However, contributors are expected to resolve identified issues locally before resubmitting changes for automated validation.

The project maintainer reserves the right to restrict automated workflow execution to protect repository resources and control operational costs.
#SECURITY
NOTE FOR CONTRIBUTIONS READ SECURITY.md
All contributors must read SECURITY.md and follow its code security requirements the file lays out the repository security policy for handling API credential implementations and is non negotiable any pull requests violating those requirements will not be approved.
