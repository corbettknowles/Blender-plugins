# Installation and troubleshooting

## CAD Bridge v0.1.3

Tested environment: Blender 5.3 on Windows. Install the release ZIP through Edit > Preferences > Add-ons > Install from Disk, then enable CAD Bridge (STEP).

The add-on preferences include an OCP installer. It requests confirmation and requires internet access. It may temporarily block the Blender UI. Manual installation is recommended for predictable setup.

Open PowerShell:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe" -m ensurepip --upgrade
& "C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe" -m pip install --user cadquery-ocp==8.0.1.1.0
```

Adjust the path for your installation. Restart Blender after installing dependencies or updating the add-on. The integrated installer does not pin the OCP version; the manual command above reproduces the tested dependency version.

If necessary, check OCP in Blender's Python Console:

```python
import site
site.addsitedir(site.getusersitepackages())
import OCP
from OCP.STEPControl import STEPControl_Writer
```

If an older `Shell_s` error persists after upgrading, fully close and restart Blender to avoid stale modules. If no mesh is found, select the intended mesh in Object Mode. For closed/manifold errors, inspect topology; do not automatically fill intentional openings.

## AC3D add-on

Install its own archive separately through Blender's add-on interface. Retain its existing metadata and follow its original instructions. Its source archive was not available for inspection when this guide was prepared.
