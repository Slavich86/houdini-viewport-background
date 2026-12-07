# Viewport Background for Houdini 22

Keep ACES enabled for your CG scene while viewing an sRGB camera reference image without the extra tone-mapped appearance.

**Viewport Background** is a Python shelf tool for **OBJ cameras and Solaris Camera LOPs**. It compensates selected camera backgrounds for the current OCIO Display/View, with separate buttons to preview ACES 1 and ACES 2. It is a shelf package, not an HDA.

## Why use it?

A JPG or PNG exported for display already has its intended appearance. When it is used as a camera background, applying an ACES view transform can change that appearance. Turning off tone mapping may help the reference, but also changes how you see the CG scene.

This tool gives the selected background its own inverse display/view transform. The viewport then applies the normal view transform to the scene. The goal is to preserve the reference appearance while keeping ACES viewing for CG.

Use it for camera matching, lighting reference and comparing a CG scene with an sRGB plate. It is intended for viewport reference work, not final compositing or render-output color management.

## Features

- Enable or disable compensation separately for each selected camera.
- Support sRGB **JPG, JPEG and PNG**, including `$F` frame tokens in filenames.
- Switch between **ACES 1.0 - SDR Video** and **ACES 2.0 - SDR 100 nits (Rec.709)** in the viewport.
- Follow manual Display/View changes in one controlling Scene Viewer.
- Keep original image files untouched: no conversion, EXR export or COP network.
- Use readable project/folder aliases instead of opaque generated filenames.
- Install once in the Houdini 22 user-preferences directory for use across projects.
- Restore the original camera background path with the same toggle.
- Include English hover help for all three shelf buttons.

## Shelf controls

| Button | Action |
| --- | --- |
| **BG On / Off** | Toggle compensation for exactly one selected OBJ camera or Camera LOP. Clicking again restores its original background path. |
| **ACES 1** | Select `sRGB - Display` / `ACES 1.0 - SDR Video` in the controlling viewport and update compensation. |
| **ACES 2** | Select `sRGB - Display` / `ACES 2.0 - SDR 100 nits (Rec.709)` in the controlling viewport and update compensation. |

**ACES 1 and ACES 2 select view transforms within the installed configuration.** They do not replace the entire configuration with an ACES 1.x or Nuke configuration. They do not switch the render working space or configure output files. An ACES 1 button alone does not guarantee a match with another application's complete color pipeline.

Choose your startup **View Transform** in Houdini **Preferences → Color Transform**, then use **Apply / Accept**. The tool must preserve that choice across restarts. A shelf click changes the current viewport; it is not a command to force that view at every startup.

## Requirements and current scope

| Item | Supported / expected |
| --- | --- |
| Houdini | Houdini 22; most recent recorded live check: 22.0.508 |
| Platform | Linux; developed on Fedora / Wayland. Windows and macOS are unverified. |
| Viewport | Developed for Houdini VK, including Solaris |
| Color management | Compatible Houdini 22 ACES 2.0 / OCIO 2.5 configuration, with the named ACES 1 and ACES 2 views available |
| Camera | Native OBJ `cam` or Camera LOP `camera` |
| Background | Existing sRGB `.jpg`, `.jpeg` or `.png` file |
| Python | Houdini's bundled `hou` and `PyOpenColorIO`; included startup folder is `python3.13libs` |

The current code expects an editable configuration at:

```text
$HOUDINI_USER_PREF_DIR/ocio/houdini-config-v3.0.0_aces-v2.0_ocio-v2.5.ocio
```

This filename is part of the current implementation. It does not include an absolute Houdini build path such as `/opt/hfs22.0.508`. Custom studio configurations at other locations need a separate compatibility decision; the tool pauses synchronization if the active OCIO path differs.

## Installation

**Do not copy this entire repository over an existing Houdini preferences directory.** The bundled OCIO file is a source-machine snapshot, with a placeholder background-rule path (`/home/USER/...`) and saved preferences. Installation must adapt that rule and preserve the destination user's existing settings.

Follow the complete [installation and verification guide](docs/INSTALLATION.md). It covers both manual installation and an agent performing the same steps.

The installed layout is:

```text
$HOUDINI_USER_PREF_DIR/
├── packages/
│   ├── viewport_background.json
│   └── ocio.json                  # only when needed; preserve existing OCIO routing
├── ocio/
│   └── houdini-config-v3.0.0_aces-v2.0_ocio-v2.5.ocio
└── viewport_background/
    ├── toggle.py
    ├── python3.13libs/uiready.py
    ├── toolbar/viewport_background.shelf
    └── plates/                   # created on use; local directory symlinks
```

The `viewport_background.json` package adds the tool to the Houdini path. The separate `ocio.json` template selects the editable user OCIO configuration. Do not replace an existing OCIO package without inspecting it.

### Install with an agent

Give your agent access to this repository and ask:

> Read AGENTS.md and docs/INSTALLATION.md in this repository. Inspect my Houdini 22 setup and install Viewport Background in my user preferences. Back up every file you modify, adapt only the background-specific OCIO integration, and preserve my render working space, saved View Transform and texture rules. Validate the installation and report the installed paths and rollback instructions. Do not restart Houdini or change my scene without asking.

[AGENTS.md](AGENTS.md) contains the repository's installation guardrails. It is an instruction file, not an executable installer. No one-click installer is included.

## Using the tool

1. After installation, restart Houdini when your current work permits it.
2. Show the **Viewport BG** shelf from the shelf selection menu if it is not already visible.
3. Set the camera's **Background Image** to your original sRGB JPG/JPEG/PNG or sequence.
4. Open a Scene Viewer with OCIO enabled and select exactly one supported camera node.
5. Click **BG On / Off** to enable compensation for that camera.
6. Use **ACES 1**, **ACES 2**, or the viewport's own Display/View controls to change the preview.
7. Click **BG On / Off** again on that camera to restore its original path.

Repeat the toggle for other cameras as needed. No project-specific path is built into the script. Save your HIP normally if you want to retain the camera state; the tool does not save it automatically.

## How it works

1. The toggle stores the camera's original unexpanded background path in node user data.
2. It creates a directory symlink to the image's existing source folder.
3. The camera receives a readable alias path, for example:

   ```text
   $HOUDINI_USER_PREF_DIR/viewport_background/plates/MyShot/cam_2/plate.$F4.jpg
   ```

4. A dedicated OCIO file rule, `ViewportBackgroundOnly`, assigns only paths under that alias directory to `Viewport Background - Inverse Display View`.
5. That color space applies the inverse of the controlling viewport's Display/View. The viewport's forward transform then compensates for it when displaying the background.
6. A UI callback checks for changes approximately every 0.5 seconds and updates the reserved color space when needed.

The callback reads the latest editable OCIO configuration, changes the reserved color space, serializes the file and reloads OCIO. It does not intentionally change roles, ordinary texture rules or the saved default view. Serialization may change formatting or comments. See the installation guide for backup requirements.

**Images are neither copied nor converted into the home directory.** The `plates` tree contains directory symlinks; original filenames, including long names and frame tokens, remain intact. Folder-name collisions receive readable numeric suffixes.

OCIO file rules are path-based, not aware of “viewport” usage. Isolation comes from routing selected background paths through the reserved alias directory. Ordinary textures and HDRIs keep their original paths and rules. Do not use the reserved aliases as material textures or render inputs.

## Limits and practical notes

- One controlling Scene Viewer determines the shared compensation. Different simultaneous views across viewers or Houdini sessions sharing the same configuration are not supported.
- The inverse compensates the OCIO Display/View, not arbitrary additional Looks, exposure, gamma, monitor differences or an entire Nuke viewer pipeline. Use default exposure/gamma when comparing.
- Matching is intended for display-ready sRGB reference images. Other encodings require separate handling. Exact round-tripping is not guaranteed for every pixel or view transform.
- PNG support refers to the color input; alpha/compositing behavior is not separately validated.
- The background parameter must be a plain path. `$F` in the filename is supported; keyed parameters, parameter references and frame-dependent directories are rejected.
- Local aliases are machine-specific. Moving a HIP to another computer requires the tool and accessible source images there; turn compensation off before transfer when practical.
- This changes the camera background parameter. It does not create a renderer-specific exclusion: if another tool consumes that same parameter, it can also see the alias.
- Some runtime warnings are currently Ukrainian. Shelf hover help and this installation documentation are English.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Shelf missing | Package enabled, correct preferences directory, restart completed; select **Viewport BG** in the shelf menu. |
| Background rule is inactive | Adapted regex matches the expanded destination alias path; reserved rule precedes generic image rules; active OCIO points to the expected editable file. |
| Synchronization pauses after changing OCIO | The current implementation deliberately refuses another OCIO path. Restore the compatible installation or review custom-config support. |
| Toggle rejects the camera | Select one native OBJ camera or Camera LOP; check the background parameter is an ordinary supported file path. |
| File not found | Confirm the evaluated current frame exists and the source folder is accessible. |
| Reference still differs | Check source sRGB encoding, selected Display/View, exposure, gamma and Looks in both applications. |
| ACES view missing | Inspect the installed config; do not substitute a different view silently. |
| View resets after restart | Inspect startup scripts and OCIO packages. Do not add another script that forces the desired view; fix the conflicting writer. |

## Disable or remove

1. Click **BG On / Off** on each enabled camera to restore its original image path, then save the HIP if appropriate.
2. Set `"enable": false` in the tool's `packages/viewport_background.json` and restart Houdini when convenient. This stops its shelf/startup loading; it does not by itself restore camera paths or remove the OCIO rule.
3. For full removal, follow the [rollback instructions](docs/INSTALLATION.md#rollback-and-removal). Preserve later preference changes and existing OCIO routing.

Do not delete symlinks while saved cameras still depend on them. Do not recursively follow symlinks when cleaning up.

## Repository contents

| Path | Purpose |
| --- | --- |
| `viewport_background/toggle.py` | Camera toggle, view switching and inverse-transform synchronization |
| `viewport_background/python3.13libs/uiready.py` | Start the UI callback when Houdini is ready |
| `viewport_background/toolbar/viewport_background.shelf` | Shelf definitions and English hover help |
| `packages/` | Tool package and OCIO routing template |
| `ocio/` | Customized config snapshot; merge/adapt rather than blindly overwrite |
| `docs/INSTALLATION.md` | Detailed installation, validation and rollback procedure |
| `AGENTS.md` | Instructions for an agent working on or installing this package |
| `viewport_background/README.md` | Earlier implementation notes in Ukrainian; use this README and the installation guide for installation |

No source images, HIP files, project symlinks, caches, runtime configs or backups are shipped. The `.gitignore` excludes generated local content.

## License and publication status

No project distribution license has been selected yet. The bundled OCIO configuration retains upstream metadata; review the applicable upstream terms before redistributing it. This documentation does not grant a new license to upstream material.

## References

The mechanism uses standard OCIO transforms and file rules; these references do not certify this particular tool:

- [SideFX: Color management in Houdini](https://www.sidefx.com/docs/houdini/solaris/ocio.html)
- [SideFX: Houdini packages](https://www.sidefx.com/docs/houdini/ref/plugins.html)
- [OpenColorIO: File and viewing rules](https://opencolorio.readthedocs.io/en/latest/guides/authoring/rules.html)
- [SideFX forum: USD Camera background image color profile](https://www.sidefx.com/forum/topic/103239/) — community discussion that motivated this workflow, not a published implementation of this package.
