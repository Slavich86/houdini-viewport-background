"""Start automatic plate compensation when the Houdini UI becomes ready."""
import runpy
import hou

runpy.run_path(hou.expandString("$HOUDINI_USER_PREF_DIR/viewport_background/toggle.py"))["start"]()
