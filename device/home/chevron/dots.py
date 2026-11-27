"""Three dots in place of the status bar's chevron (runs in Alpine, python3 + libX11).

An override-redirect X window: the window manager neither moves it nor gives it
focus, so the app underneath keeps its keyboard and every touch outside the dots.
It covers the hidden pill's place, centred at the top of the screen (re-centred
when the screen turns), and prints one line, "tap", on stdout when a touch on
it lifts. daemon.sh reads those lines. It reads "hide" and "show" on stdin:
daemon.sh sends them when the Kindle goes to and leaves its sleep screen, which
the dots would otherwise sit on top of. Blocks in select(): no CPU while idle.
"""
import ctypes
import os
import select
import sys

W, H, TOP = 160, 90, 4      # the pill is about 126 x 20 at x 472, y 25 on a 1072-wide screen
DIAMETER, GAP = 11, 19      # dot diameter and centre spacing (screen pixels)
BOUNCE_MS = 400             # a second lift sooner than this is the same tap

EXPOSE, BUTTON_RELEASE, CONFIGURE = 12, 5, 22
EXPOSURE_MASK, BUTTON_PRESS_MASK, BUTTON_RELEASE_MASK = 1 << 15, 1 << 2, 1 << 3
STRUCTURE_MASK = 1 << 17
CW_OVERRIDE_REDIRECT = 1 << 9


def xlib():
    x = ctypes.CDLL('libX11.so.6')
    p, ul, i, ui = ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_uint
    for name, res, args in [
            ('XOpenDisplay', p, [ctypes.c_char_p]),
            ('XDefaultRootWindow', ul, [p]),
            ('XDisplayWidth', i, [p, i]),
            ('XCreateSimpleWindow', ul, [p, ul, i, i, ui, ui, ui, ul, ul]),
            ('XChangeWindowAttributes', i, [p, ul, ul, p]),
            ('XStoreName', i, [p, ul, ctypes.c_char_p]),
            ('XSelectInput', i, [p, ul, ctypes.c_long]),
            ('XMapRaised', i, [p, ul]),
            ('XUnmapWindow', i, [p, ul]),
            ('XConnectionNumber', i, [p]),
            ('XPending', i, [p]),
            ('XMoveWindow', i, [p, ul, i, i]),
            ('XDefaultGC', p, [p, i]),
            ('XFillArc', i, [p, ul, p, i, i, ui, ui, i, i]),
            ('XNextEvent', i, [p, p]),
            ('XFlush', i, [p])]:
        f = getattr(x, name)
        f.restype, f.argtypes = res, args
    return x


def main():
    x = xlib()
    d = x.XOpenDisplay(None)
    if not d:
        sys.exit('no X display')
    root = x.XDefaultRootWindow(d)
    win = x.XCreateSimpleWindow(d, root, (x.XDisplayWidth(d, 0) - W) // 2, TOP, W, H, 0, 0, 0xffffff)
    attrs = (ctypes.c_long * 16)()      # XSetWindowAttributes; override_redirect is its 13th field (32-bit ARM)
    attrs[12] = 1
    x.XChangeWindowAttributes(d, win, CW_OVERRIDE_REDIRECT, attrs)
    x.XStoreName(d, win, b'klinux-dots')
    x.XSelectInput(d, win, EXPOSURE_MASK | BUTTON_PRESS_MASK | BUTTON_RELEASE_MASK)
    x.XSelectInput(d, root, STRUCTURE_MASK)
    # Stay unmapped until daemon.sh supplies the initial power state.
    x.XFlush(d)
    gc = x.XDefaultGC(d, 0)
    event = ctypes.create_string_buffer(256)
    field = ctypes.cast(event, ctypes.POINTER(ctypes.c_int))   # XEvent as 32-bit words
    last = None
    xfd = x.XConnectionNumber(d)
    stdin = sys.stdin.fileno()
    pending = b''
    visible = False
    while True:
        queued = x.XPending(d)
        # Check commands even during a stream of X events. Never mix select()
        # with buffered readline(): its read-ahead can strand the next command.
        ready = select.select([xfd, stdin], [], [], 0 if queued else None)[0]
        if stdin in ready:
            chunk = os.read(stdin, 4096)
            if not chunk:               # power-event stream ended: exit for restart
                return
            pending += chunk
            while b'\n' in pending:
                line, pending = pending.split(b'\n', 1)
                line = line.strip()
                if line == b'hide' and visible:
                    x.XUnmapWindow(d, win)
                    visible = False
                elif line == b'show' and not visible:
                    x.XMapRaised(d, win)
                    visible = True
            x.XFlush(d)
        if not x.XPending(d):
            continue
        x.XNextEvent(d, event)
        kind = field[0]
        if kind == EXPOSE:
            for dx in (-GAP, 0, GAP):
                x.XFillArc(d, win, gc, W // 2 + dx - DIAMETER // 2, H // 2 - DIAMETER // 2, DIAMETER, DIAMETER, 0, 360 * 64)
            x.XFlush(d)
        elif kind == BUTTON_RELEASE and visible:
            now = field[7] & 0xffffffff         # XButtonEvent time (ms) at word 7
            if last is None or (now - last) & 0xffffffff >= BOUNCE_MS:   # one tap, not a bounce
                last = now
                sys.stdout.write('tap\n')
                sys.stdout.flush()
        elif kind == CONFIGURE and field[5] == root:   # XConfigureEvent: window at word 5, width at 8
            x.XMoveWindow(d, win, (field[8] - W) // 2, TOP)
            x.XFlush(d)


if __name__ == '__main__':
    main()
