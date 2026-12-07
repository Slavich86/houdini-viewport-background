# Installation and verification

This procedure is for a human or an agent installing the current Linux / Houdini 22 release. It deliberately separates copying the shelf from merging OCIO settings. There is no automatic installer in this repository.

## 1. Inspect the destination

Use the running Houdini session or its matching bundled Python to determine:

- Houdini version, bundled Python version and user-preferences directory.
- Expanded active `OCIO` path and whether its configuration is editable.
- Existing packages, environment settings and startup scripts that select OCIO or a view.
- Current scene-linear role, default Display/View, active views and existing file rules.

In Houdini's Python Shell, these read-only expressions help identify the installation:

```python
import hou
print(hou.applicationVersionString())
print(hou.homeHoudiniDirectory())
print(hou.expandString(hou.getenv("OCIO") or ""))
```

Use the discovered preferences directory below as `PREFS`. On a typical Linux Houdini 22 installation it is `~/houdini22.0`, but environment overrides are possible.

The current implementation requires:

```text
PREFS/ocio/houdini-config-v3.0.0_aces-v2.0_ocio-v2.5.ocio
```

It also expects `ACES2065-1`, the `scene_linear` role and the named Display/Views listed in the README. Check the actual configuration rather than assuming compatibility from the Houdini version alone.

If the user has an incompatible custom/studio configuration or a different required OCIO path, stop that integration step and explain the conflict. Do not silently switch them to the bundled snapshot. Supporting a different path requires a reviewed code/config change, not just changing the environment variable: `toggle.py` checks the expected path.

## 2. Explain the automatic behavior and back up

Before activation, tell the user:

> This package runs a UI callback that updates the reserved background inverse color space when the controlling viewport's Display/View changes. It writes the editable OCIO file and reloads it. Your saved default view, working-space role and ordinary texture rules must remain yours to edit. Disable the tool package and restart to stop the callback; restore camera paths with BG On / Off before removing its aliases.

An installation request covers the documented integration; do not repeatedly ask to approve routine reversible steps. Ask for a decision if inspection reveals a conflicting custom setup or a change outside this scope. Stop for sudo, administrator rights or a password.

Back up every destination file that will be modified, including existing package JSON files and the active editable OCIO configuration. Store backups outside `packages/` and automatic startup/script discovery. Record original paths, backup paths and newly created files in an installation record. Preserve a semantic snapshot of roles, saved views and file rules for comparison after the merge.

Do not change the running scene, restart Houdini, interrupt a simulation or save a HIP as part of file installation.

## 3. Install the shelf files

Copy the repository's `viewport_background/` directory to `PREFS/viewport_background/`. If it already exists, inspect and back it up before a targeted update; preserve local images/links and unrelated files.

Install `packages/viewport_background.json` at `PREFS/packages/viewport_background.json`, after comparing any existing file. Its `hpath` must remain:

```json
"$HOUDINI_USER_PREF_DIR/viewport_background"
```

The package does not itself select OCIO. The shelf scripts and startup callback resolve `toggle.py` through the preferences directory.

The included startup directory is `python3.13libs`. Verify it matches the destination Houdini Python version. A different Python version is an unverified installation that requires adapting startup discovery and checking the scripts, not blindly copying a mismatched folder.

## 4. Prepare the editable OCIO configuration

Choose the applicable case:

| Destination state | Action |
| --- | --- |
| Compatible user configuration already at the expected path | Merge the reserved additions into that file. |
| Compatible stock Houdini configuration in a read-only installation directory | Make an editable copy at the expected preferences path, preserving its existing settings, then merge into the copy. |
| Custom/studio configuration, conflicting file at the expected path, or missing required transforms | Explain the conflict and obtain a decision before replacing routing or adapting the implementation. |

Treat the repository's `ocio/` file as the source of the reserved color-space definition, not as a replacement for another user's preferences. It contains source-machine defaults and a placeholder rule path (`/home/USER/...`) that must not be installed unchanged.

Use Houdini's bundled `PyOpenColorIO` to load, modify, validate and serialize the configuration. Do not process OCIO YAML with a generic loader that discards its tagged transforms. Do not install a different OCIO Python package.

### Reserved color space

Copy only the color space named:

```text
Viewport Background - Inverse Display View
```

It uses an inverse `DisplayViewTransform`, with `src="ACES2065-1"`, as its `to_scene_reference` transform. Initialize it for the destination's current supported Display/View. The UI callback subsequently follows the controlling viewer.

If an existing object with this name is present, check that it belongs to this tool. A conflicting unrelated definition requires a decision; do not overwrite it merely because its name matches.

### Reserved file rule

Add one rule named `ViewportBackgroundOnly` before ordinary JPG/JPEG/PNG rules. OCIO uses the first matching file rule. Keep every other rule's contents and relative order, including the final default rule.

Its color space must be `Viewport Background - Inverse Display View`. Its regex must match only supported images below the destination's expanded `PREFS/viewport_background/plates/` tree.

For a Linux destination, construct the regex from the real path rather than editing the username by hand:

```python
import re
from pathlib import Path

# prefs is the discovered absolute Houdini user-preferences directory.
alias_root = str(Path(prefs) / "viewport_background" / "plates") + "/"
regex = re.escape(alias_root) + r".*\.([jJ][pP][eE]?[gG]|[pP][nN][gG])"
```

Pass this value to the OCIO API and let OCIO serialization handle YAML escaping. The snippet constructs a regex only; it is not a complete installer. Validate it with OCIO's actual file-rule lookup.

Never broaden it to all JPEG or PNG files. The rule is path-based: the reserved directory is what separates selected camera backgrounds from ordinary textures.

### Preserve existing settings

Do not change:

- `scene_linear` or any other role;
- saved/default Display/View selection or active view ordering;
- existing displays, looks, transforms or unrelated color spaces;
- ordinary texture/HDRI rules and their precedence relative to one another.

Use a temporary candidate file and validate before replacing the destination. OCIO serialization may reformat the file or remove comments, so retain the original backup and compare semantic data rather than relying only on text diffs.

## 5. Route OCIO without conflicting packages

If OCIO already resolves to the expected editable file, retain the existing routing. An additional `ocio.json` is unnecessary.

If a stock configuration needs routing to its editable copy and no conflicting user setup exists, use the repository's `packages/ocio.json` as a template. Its value is:

```text
$HOUDINI_USER_PREF_DIR/ocio/houdini-config-v3.0.0_aces-v2.0_ocio-v2.5.ocio
```

Inspect any existing destination `ocio.json` and other OCIO setters first. Merge deliberately; do not overwrite another package or depend on accidental filename ordering. Verify the effective environment after a permitted restart. Do not edit the Houdini installation directory or add a startup script that forces a view.

## 6. Validate before activation

Use the destination Houdini's bundled OCIO module to perform these checks on the candidate configuration:

1. Parse it, call `validate()`, and build the processor from the reserved color space to `scene_linear`.
2. Resolve representative expanded alias paths ending in `.jpg`, `.JPEG` and `.PNG`. Each must resolve to the reserved color space.
3. Resolve ordinary image paths outside the alias tree. Their results must match the pre-install configuration. Include JPEG, PNG and representative HDRI/EXR paths from the destination's existing rules.
4. Check an unsupported extension under the alias tree does not select the reserved space.
5. Compare roles, saved view settings, all unrelated color spaces and the nonreserved file rules against the pre-install snapshot. Only the reserved color space and reserved rule may differ semantically.
6. Parse installed JSON files and check the package/shelf/startup paths exist.

Example read-only checks against the prepared file:

```python
import PyOpenColorIO as ocio

cfg = ocio.Config.CreateFromFile(config_path)
cfg.validate()
cfg.getProcessor("Viewport Background - Inverse Display View", "scene_linear")
print(cfg.getColorSpaceFromFilepath(alias_jpg_path))
```

`config_path` and `alias_jpg_path` must be actual destination values. Compare results with the original configuration rather than assuming a universal ordinary-texture color space.

These checks do not prove Houdini loaded the package or that a reference visually matches. Record UI checks as pending if the user's running work prevents them.

## 7. Verify in Houdini when convenient

A restart must wait for the user's permission and a safe point in their work.

1. Verify the effective `OCIO` path and show the **Viewport BG** shelf.
2. Confirm the user's saved Render Working Space and View Transform remain as they were before installation.
3. When authorized to test a scene, select one supported camera with an existing sRGB reference. Toggle compensation on, inspect the readable alias and compare its appearance under ACES with the source reference.
4. Switch **ACES 1** and **ACES 2**. Confirm the background updates and the working-space role/output settings remain unchanged.
5. Toggle off and verify the exact original unexpanded path is restored. Include a PNG and a `$F` sequence when those are part of the user's workflow.
6. Change View Transform manually in Preferences, use Apply / Accept, then check persistence after a later permitted restart. Do not leave a temporary test preference in place unless requested.
7. Check representative textures/HDRIs still use their original file-rule results and normal appearance.

Do not force-cook simulations or render a scene merely to validate installation. Visual matching must be assessed under comparable display, exposure, gamma and Look settings.

## Rollback and removal

1. While the tool is still available, restore original paths on affected cameras using **BG On / Off**. Existing saved HIP files may also contain aliases; address those before removing links.
2. Disable only the tool package with `"enable": false`, then restart Houdini when authorized. This stops the callback in the next session.
3. For full removal, remove only this tool's reserved file rule and color space after confirming no remaining aliases need them. Keep the latest user preferences and all unrelated OCIO content.
4. Remove the shelf/startup/tool files and generated directory symlinks only when no saved scenes need them. Unlink directory symlinks without traversing their targets; never remove source image folders.
5. Undo OCIO routing only if this installation created or changed it and reverting it still fits the current setup. Do not disable another user's existing OCIO package.
6. Restore selected originals from the installation record only if that will not erase later edits. Otherwise merge out this tool's additions from the current files.

Report what was installed, what was backed up, what was verified, what remains pending, and the exact paths needed to reverse the installation.

## Official references

- [SideFX: Houdini packages](https://www.sidefx.com/docs/houdini/ref/plugins.html)
- [SideFX: Color management in Houdini](https://www.sidefx.com/docs/houdini/solaris/ocio.html)
- [OpenColorIO: File and viewing rules](https://opencolorio.readthedocs.io/en/latest/guides/authoring/rules.html)
