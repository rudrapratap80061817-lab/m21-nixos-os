#!/usr/bin/env python3
import signal, sys
import os, fcntl, struct, time, traceback, subprocess
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk

LOG = "/tmp/m21-kb.log"
def log(msg):
    with open(LOG, "a") as f:
        f.write(f"{time.strftime('%H:%M:%S')} {msg}\n")

UI_SET_EVBIT, UI_SET_KEYBIT, UI_DEV_CREATE = 0x40045564, 0x40045565, 0x5501
KEYMAP = {
 "1":2,"2":3,"3":4,"4":5,"5":6,"6":7,"7":8,"8":9,"9":10,"0":11,"-":12,"=":13,"BKSP":14,
 "TAB":15,"q":16,"w":17,"e":18,"r":19,"t":20,"y":21,"u":22,"i":23,"o":24,"p":25,"/":53,
 "a":30,"s":31,"d":32,"f":33,"g":34,"h":35,"j":36,"k":37,"l":38,";":39,"ENTER":28,
 "z":44,"x":45,"c":46,"v":47,"b":48,"n":49,"m":50,",":51,".":52,
 "SPACE":57,"ESC":1,"UP":103,"DOWN":108,"LEFT":105,"RIGHT":106
}

fd = None
try:
    fd = os.open("/dev/uinput", os.O_WRONLY | os.O_NONBLOCK)
    fcntl.ioctl(fd, UI_SET_EVBIT, 0); fcntl.ioctl(fd, UI_SET_EVBIT, 1)
    for k in range(1, 128): fcntl.ioctl(fd, UI_SET_KEYBIT, k)
    os.write(fd, struct.pack("80s4HI" + "64i"*4, b"M21-Custom-KB", 3, 1, 1, 1, 0, *([0]*256)))
    fcntl.ioctl(fd, UI_DEV_CREATE)
    log("uinput OK")
except Exception as e:
    log(f"uinput ERR: {e}")

def emit(t, c, v):
    if fd is None: return
    os.write(fd, struct.pack("llHHi", 0, 0, t, c, v))
    os.write(fd, struct.pack("llHHi", 0, 0, 0, 0, 0))

# M21V63_HELPER_START
def _m21_kb_y(sh, kh=430):
    try:
        st = open('/tmp/m21-panel-state').read().strip() if os.path.exists('/tmp/m21-panel-state') else 'shown'
    except Exception:
        st = 'shown'
    return max(0, sh - kh - (0 if st == 'hidden' else 80))
# M21V63_HELPER_END


# M21_KB103_START
import ctypes as _kb_ct

class _KBXAttr(_kb_ct.Structure):
    _fields_ = [
        ("x", _kb_ct.c_int), ("y", _kb_ct.c_int),
        ("width", _kb_ct.c_int), ("height", _kb_ct.c_int),
        ("border_width", _kb_ct.c_int), ("depth", _kb_ct.c_int),
        ("visual", _kb_ct.c_void_p), ("root", _kb_ct.c_ulong),
        ("c_class", _kb_ct.c_int), ("bit_gravity", _kb_ct.c_int),
        ("win_gravity", _kb_ct.c_int), ("backing_store", _kb_ct.c_int),
        ("backing_planes", _kb_ct.c_ulong), ("backing_pixel", _kb_ct.c_ulong),
        ("save_under", _kb_ct.c_int), ("colormap", _kb_ct.c_ulong),
        ("map_installed", _kb_ct.c_int), ("map_state", _kb_ct.c_int),
        ("all_event_masks", _kb_ct.c_long), ("your_event_mask", _kb_ct.c_long),
        ("do_not_propagate_mask", _kb_ct.c_long), ("override_redirect", _kb_ct.c_int),
        ("screen", _kb_ct.c_void_p),
    ]

_kb_x11 = _kb_ct.cdll.LoadLibrary("libX11.so.6")
_kb_x11.XOpenDisplay.restype = _kb_ct.c_void_p
_kb_x11.XOpenDisplay.argtypes = [_kb_ct.c_char_p]
_kb_x11.XDefaultScreen.argtypes = [_kb_ct.c_void_p]
_kb_x11.XDisplayHeight.argtypes = [_kb_ct.c_void_p, _kb_ct.c_int]
_kb_x11.XGetWindowAttributes.argtypes = [_kb_ct.c_void_p, _kb_ct.c_ulong, _kb_ct.POINTER(_KBXAttr)]
_kb_x11.XMoveWindow.argtypes = [_kb_ct.c_void_p, _kb_ct.c_ulong, _kb_ct.c_int, _kb_ct.c_int]
_kb_x11.XFlush.argtypes = [_kb_ct.c_void_p]
_kb_dpy = None

def _kb103_place(win):
    global _kb_dpy
    try:
        if not win.get_visible():
            return True
        gw = win.get_window()
        if not gw:
            return True
        if _kb_dpy is None:
            _kb_dpy = _kb_x11.XOpenDisplay(None)
        if not _kb_dpy:
            return True
        scr = _kb_x11.XDefaultScreen(_kb_dpy)
        sh = _kb_x11.XDisplayHeight(_kb_dpy, scr)
        xid = gw.get_xid()
        attr = _KBXAttr()
        if _kb_x11.XGetWindowAttributes(_kb_dpy, xid, _kb_ct.byref(attr)) == 0:
            return True
        kh = attr.height
        if kh < 80:
            return True
        st = open("/tmp/m21-panel-state").read().strip() if os.path.exists("/tmp/m21-panel-state") else "shown"
        bar_h = 0 if st == "hidden" else 80
        ty = max(0, sh - kh - bar_h)
        if attr.x != 0 or attr.y != ty:
            _kb_x11.XMoveWindow(_kb_dpy, xid, 0, ty)
            _kb_x11.XFlush(_kb_dpy)
    except Exception:
        pass
    return True
# M21_KB103_END

from gi.repository import GLib
class M21KB(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.POPUP, title="M21 Keyboard")
        GLib.timeout_add(50, _kb103_place, self)
        try:
            self.set_icon_from_file("/usr/local/share/m21-icons/keyboard.png")
        except Exception:
            pass
        self.shift = False
        self.ctrl = False
        self.set_accept_focus(False)
        self.set_focus_on_map(False)
        # M21V55_INIT_START
        try:
            _scr = Gdk.Screen.get_default()
            _sw = _scr.get_width() if _scr else 2340
            _sh = _scr.get_height() if _scr else 1080
            _st = open('/tmp/m21-panel-state').read().strip() if os.path.exists('/tmp/m21-panel-state') else 'shown'
            _ph = 0 if _st == 'hidden' else 66
            self.set_default_size(_sw, 430)
            self.set_size_request(_sw, 430)
            self.resize(_sw, 430)
            self.move(0, _m21_kb_y(_sh, 430))
        except Exception:
            pass
        # M21V55_INIT_END
        self.set_keep_above(True)
        self.set_skip_taskbar_hint(True)
        self.set_decorated(False)
        self.set_type_hint(Gdk.WindowTypeHint.UTILITY)
        scr = Gdk.Screen.get_default()
        sw, sh = scr.get_width(), scr.get_height()
        kh = 280 if sw > sh else 420
        self.move(10, sh - kh - 50)

        css = Gtk.CssProvider()
        css.load_from_data(b"""
            window { background: #161616; border: 2px solid #0078d4; }
            button { background: #2c2c2c; color: #fff; font-size: 20px; font-weight: bold;
                     border: 1px solid #444; border-radius: 6px; padding: 6px 2px; }
            button:active, button.on { background: #0078d4; }
        """)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, 600)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box.set_margin_top(6); box.set_margin_bottom(6); box.set_margin_start(4); box.set_margin_end(4)
        self.add(box)

        rows = [
            ["ESC","1","2","3","4","5","6","7","8","9","0","-","=","BKSP"],
            ["TAB","q","w","e","r","t","y","u","i","o","p","/"],
            ["CTRL","a","s","d","f","g","h","j","k","l",";","ENTER"],
            ["SHFT","z","x","c","v","b","n","m",",",".","UP"],
            ["LEFT","DOWN","RIGHT","SPACE","SPACE","SPACE","HIDE"]
        ]
        self.sbtns, self.cbtn = [], None
        for r in rows:
            hb = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            for k in r:
                b = Gtk.Button(label=k)
                b.set_can_focus(False)
                if k == "SHFT": self.sbtns.append(b)
                if k == "CTRL": self.cbtn = b
                b.connect("clicked", self.on_key, k)
                hb.pack_start(b, True, True, 0)
            box.pack_start(hb, True, True, 0)
        # M21V56_START
        def _m21_toggle(*_args):
            try:
                if self.get_visible():
                    self.hide()
                else:
                    _scr = Gdk.Screen.get_default()
                    _sw = _scr.get_width() if _scr else 2340
                    _sh = _scr.get_height() if _scr else 1080
                    _st = open('/tmp/m21-panel-state').read().strip() if os.path.exists('/tmp/m21-panel-state') else 'shown'
                    _ph = 0 if _st == 'hidden' else 66
                    self.resize(_sw, 430)
                    self.move(0, _m21_kb_y(_sh, 430))
                    self.show_all()
                    self.move(0, _m21_kb_y(_sh, 430))
            except Exception:
                pass
            return True
        try:
            from gi.repository import GLib as _M21GLib
            _M21GLib.unix_signal_add(_M21GLib.PRIORITY_HIGH, signal.SIGUSR1, _m21_toggle)
        except Exception:
            pass
        # M21V56_END
        # M21V56_HIDDEN_START
        if '--hidden' in sys.argv:
            self.realize()
            self.hide()
        else:
            self.show_all()
        # M21V56_HIDDEN_END

        log("window shown OK")

    def on_key(self, btn, k):
        if k == "HIDE":
            self.iconify(); return
        if k == "SHFT":
            self.shift = not self.shift
            for sb in self.sbtns:
                (sb.get_style_context().add_class if self.shift else sb.get_style_context().remove_class)("on")
            return
        if k == "CTRL":
            self.ctrl = not self.ctrl
            (self.cbtn.get_style_context().add_class if self.ctrl else self.cbtn.get_style_context().remove_class)("on")
            return
        code = KEYMAP.get(k)
        if not code: return
        if fd is not None:
            if self.ctrl: emit(1, 29, 1)
            if self.shift: emit(1, 42, 1)
            emit(1, code, 1); time.sleep(0.015); emit(1, code, 0)
            if self.shift:
                emit(1, 42, 0); self.shift = False
                for sb in self.sbtns: sb.get_style_context().remove_class("on")
            if self.ctrl:
                emit(1, 29, 0); self.ctrl = False
                self.cbtn.get_style_context().remove_class("on")
        else:
            log("NO uinput fd!")

try:
    M21KB()
    Gtk.main()
except Exception:
    log(traceback.format_exc())
