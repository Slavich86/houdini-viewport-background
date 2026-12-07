# Viewport Background: agent instructions

This repository contains a Houdini 22 Python shelf package for camera-reference
background compensation under ACES. It is not an HDA or a general color-pipeline
installer.

## Read before acting

- Before installation, update, validation or removal, read `README.md` and
  `docs/INSTALLATION.md` fully. These are required supporting instructions.
- An explicit request to install authorizes ordinary reversible user-level file
  changes and validation. Documentation work alone does not authorize installation.
- Discover the actual Houdini user-preferences directory and active OCIO setup;
  never assume the source machine's home path or a particular build directory.

## Preserve user control

- Preserve the render working space, saved default Display/View, other color
  spaces and existing texture/HDRI rules. Never force ACES 1 or ACES 2 on startup.
- Before adding forced values, automatic overwrites or restricted manual control,
  explain what is controlled, when it is rewritten, and how to disable or undo it,
  even if the user requested that behavior. The existing callback automatically
  rewrites only the reserved inverse background color space; disclose this during
  installation.
- Do not copy the bundled OCIO snapshot over the destination configuration.
  Merge only the reserved color space and alias-path rule as described in the guide.
- Do not override an incompatible custom/studio OCIO setup; explain the conflict
  and obtain the user's decision for that change.
- Back up every existing file before modifying it and record created files.
  Preserve unrelated edits; rollback must not erase later preference changes.
- If sudo, administrator rights or a password is required, stop that operation
  and ask the user how to proceed. Do not restart Houdini, interrupt simulations,
  save a HIP or modify cameras merely to install or check documentation.

## Scope and validation

- Keep the alias rule limited to the destination `viewport_background/plates/`
  tree and JPG/JPEG/PNG. Never add a global inverse-transform JPEG/PNG rule.
- Keep original images untouched. Do not convert, duplicate or publish plates,
  HIP files, local symlinks, caches, credentials or backups.
- Use Houdini's bundled Python/OCIO. Do not install replacement OCIO modules.
- Validate configuration parsing, matching/nonmatching file rules and preserved
  preferences before activation. Follow the guide's restart and UI checks when
  the user can safely run them; report pending checks honestly.
- For code changes, inspect the implementation first. Keep manual view selection
  persistent and ensure the toggle can restore the original camera path.
- Finish with installed/changed paths, backup location, checks actually performed,
  remaining limitations and targeted rollback steps. Do not claim successful UI
  loading or visual matching based only on static file checks.
