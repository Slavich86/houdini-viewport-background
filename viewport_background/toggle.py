"""Toggle an OBJ camera or Camera LOP reference plate without changing texture file rules."""
import json
import os
import re
import time
from pathlib import Path

import hou
import PyOpenColorIO as ocio

KEY = "viewport_background_original_v1"
SPACE = "Viewport Background - Inverse Display View"
DISPLAY = "sRGB - Display"
VIEW = "ACES 2.0 - SDR 100 nits (Rec.709)"
VIEWS = ("ACES 1.0 - SDR Video", VIEW, "Un-tone-mapped")
_last = None
_next_check = 0.0
_busy = False
_viewer_name = None


def _viewer(kwargs=None):
    pane = (kwargs or {}).get("pane")
    if isinstance(pane, hou.SceneViewer):
        return pane
    if _viewer_name:
        pane = hou.ui.findPaneTab(_viewer_name)
        if isinstance(pane, hou.SceneViewer):
            return pane
    return hou.ui.paneTabOfType(hou.paneTabType.SceneViewer)


def sync(viewer=None):
    """Update only the reserved plate color space for the controlling viewer."""
    global _last, _busy, _viewer_name
    viewer = viewer or _viewer()
    if viewer is None or _busy:
        return False
    _viewer_name = viewer.name()
    display, view, using = (viewer.getOCIODisplay(), viewer.getOCIOView(), viewer.usingOCIO())
    if not using:
        return False
    path = Path(hou.expandString(hou.getenv("OCIO") or ""))
    # Follow Houdini's editable user configuration, never a per-process copy.
    expected = Path(hou.homeHoudiniDirectory()) / "ocio" / "houdini-config-v3.0.0_aces-v2.0_ocio-v2.5.ocio"
    if path.resolve() != expected.resolve():
        raise hou.Error("OCIO змінено користувачем; автоматична корекція фону призупинена.")
    stamp = path.stat()
    signature = (display, view, str(path), stamp.st_mtime_ns, stamp.st_size)
    if signature == _last:
        return False
    cfg = ocio.Config.CreateFromFile(str(path))
    if display not in cfg.getDisplays() or view not in cfg.getViews(display):
        raise hou.Error("Вибраний Display/View відсутній у поточній OCIO-конфігурації.")
    cs = cfg.getColorSpace(SPACE)
    if cs is None:
        raise hou.Error("Пакет Viewport BG не активний; перезапустіть Houdini.")
    cs.setTransform(ocio.DisplayViewTransform(
        src="ACES2065-1", display=display, view=view,
        direction=ocio.TRANSFORM_DIR_INVERSE), ocio.COLORSPACE_DIR_TO_REFERENCE)
    cfg.addColorSpace(cs)
    cfg.validate()
    cfg.getProcessor(SPACE, "scene_linear")
    # Preserve all preferences, roles and file rules from the latest saved file.
    # Only the reserved background color space changes here.
    temp = path.with_name(path.name + ".viewport_bg." + str(os.getpid()) + ".tmp")
    _busy = True
    try:
        temp.write_text(cfg.serialize(), encoding="utf-8")
        temp.replace(path)
        hou.Color.reloadOCIO()
        viewer.setOCIODisplayView(display, view)
        stamp = path.stat()
        _last = (display, view, str(path), stamp.st_mtime_ns, stamp.st_size)
        hou.hscript("glcache -c")
    finally:
        _busy = False
        if temp.exists():
            temp.unlink()
    return True


def _tick():
    global _next_check
    now = time.monotonic()
    if now < _next_check or _busy:
        return
    _next_check = now + 0.5
    try:
        sync()
        hou.session._viewport_bg_sync_error = None
    except Exception as error:
        message = str(error)
        if getattr(hou.session, "_viewport_bg_sync_error", None) != message:
            hou.ui.setStatusMessage("Viewport BG: " + message, severity=hou.severityType.Warning)
            hou.session._viewport_bg_sync_error = message


def start(kwargs=None):
    """Install one UI callback; no network scans or scene callbacks are needed."""
    global _viewer_name
    old = getattr(hou.session, "_viewport_bg_ui_callback", None)
    if old is not None:
        try:
            hou.ui.removeEventLoopCallback(old)
        except hou.Error:
            pass
    pane = _viewer(kwargs)
    if pane is not None:
        _viewer_name = pane.name()
    hou.ui.addEventLoopCallback(_tick)
    hou.session._viewport_bg_ui_callback = _tick


def set_mode(mode, kwargs=None):
    viewer = _viewer(kwargs)
    if viewer is None:
        raise hou.Error("Відкрийте Scene Viewer.")
    start(kwargs)
    view = VIEWS[0] if mode == 1 else VIEW
    viewer.setUsingOCIO(True)
    viewer.setOCIODisplayView(DISPLAY, view)
    sync(viewer)
    hou.ui.setStatusMessage("Viewport BG: " + view)
    return view


def _readable_directory(root, source):
    """Use scene/folder names; disambiguate only when targets differ."""
    def readable(text):
        return re.sub(r"[^\w.-]+", "_", text).strip("._")[:96] or "images"

    scene = readable(Path(hou.hipFile.name()).stem)
    parent = root / "plates" / scene
    folder = readable(source.parent.name)
    directory = parent / folder
    index = 2
    while os.path.lexists(directory):
        if directory.is_symlink() and os.readlink(directory) == str(source.parent):
            return directory
        directory = parent / (folder + "_" + str(index))
        index += 1
    return directory


def toggle(kwargs=None):
    kwargs = kwargs or {}
    start(kwargs)
    cameras = [n for n in hou.selectedNodes()
               if ((n.type().category() == hou.lopNodeTypeCategory()
                    and n.type().name().split("::")[0] == "camera")
                   or (n.type().category() == hou.objNodeTypeCategory()
                       and n.type().name().split("::")[0] == "cam"))]
    if len(cameras) != 1:
        raise hou.Error("Виберіть одну камеру OBJ або Camera LOP, для якої треба перемкнути фон.")
    camera = cameras[0]
    parm_name = ("vm_background" if camera.type().category() == hou.objNodeTypeCategory()
                 else "xn__houdinibackgroundimage_xcb")
    parm = camera.parm(parm_name)
    if parm is None or parm.keyframes() or parm.getReferencedParm() != parm:
        raise hou.Error("Фон має бути звичайним шляхом без ключів і посилань на параметри. $F дозволено.")
    raw = parm.unexpandedString()
    saved = camera.userData(KEY)
    state = json.loads(saved) if saved else None
    if state and raw == state["alias"]:
        with hou.undos.group("Вимкнути корекцію фону viewport"):
            parm.set(state["original"], follow_parm_reference=False)
            # Retain the snapshot so Undo can restore the alias and still allow OFF.
        hou.hscript("glcache -c")
        hou.ui.setStatusMessage("Фон viewport: корекцію вимкнено, початковий шлях відновлено.")
        return {"enabled": False, "camera": camera.path(), "path": parm.unexpandedString()}

    viewer = _viewer(kwargs)
    if viewer is None or not viewer.usingOCIO():
        raise hou.Error("Увімкніть OCIO у viewport.")
    sync(viewer)
    source = Path(parm.eval())
    if not source.is_file() or source.suffix.lower() not in (".jpg", ".jpeg", ".png"):
        raise hou.Error("Background Image має вказувати на наявний sRGB JPG/JPEG/PNG.")
    root = Path(hou.expandString("$HOUDINI_USER_PREF_DIR")) / "viewport_background"
    # Refuse double wrapping aliases, including one saved without its user data.
    if str(source).startswith(str(root / "plates") + os.sep):
        raise hou.Error("Фон уже використовує службове посилання. Спочатку відновіть початковий шлях.")
    next_source = Path(hou.expandStringAtFrame(raw, hou.frame() + 1))
    if next_source.parent != source.parent:
        raise hou.Error("Тека послідовності змінюється з кадром. Цей перемикач підтримує $F у назві файла.")
    basename = os.path.basename(raw)
    if hou.expandString(basename) != source.name:
        raise hou.Error("Складний вираз шляху: використайте звичайну назву файла з $F за потреби.")
    directory = _readable_directory(root, source)
    cfg = ocio.Config.CreateFromFile(hou.expandString(hou.getenv("OCIO") or ""))
    alias_path = str(directory / source.name)
    if cfg.getColorSpaceFromFilepath(alias_path)[0] != SPACE:
        raise hou.Error("Пакет Viewport Background OCIO не активний. Перезапустіть Houdini з увімкненим пакетом.")
    directory.parent.mkdir(parents=True, exist_ok=True)
    if os.path.lexists(directory):
        if not directory.is_symlink() or os.readlink(directory) != str(source.parent):
            raise hou.Error("Службова тека зайнята іншим файлом; змін не внесено.")
    else:
        directory.symlink_to(source.parent, target_is_directory=True)
    alias = "$HOUDINI_USER_PREF_DIR/viewport_background/" + directory.relative_to(root).as_posix() + "/" + basename
    data = json.dumps({"original": raw, "alias": alias}, ensure_ascii=False)
    old_data = saved
    try:
        with hou.undos.group("Увімкнути корекцію фону viewport"):
            camera.setUserData(KEY, data)
            parm.set(alias, follow_parm_reference=False)
    except Exception:
        if old_data is None:
            camera.destroyUserData(KEY)
        else:
            camera.setUserData(KEY, old_data)
        raise
    hou.hscript("glcache -c")
    hou.ui.setStatusMessage("Фон viewport: корекцію ввімкнено. ACES для CG залишається активним.")
    return {"enabled": True, "camera": camera.path(), "path": parm.unexpandedString()}


def run(kwargs=None):
    try:
        return toggle(kwargs)
    except (hou.Error, OSError, ValueError) as error:
        hou.ui.displayMessage(str(error), title="Фон viewport", severity=hou.severityType.Warning)
