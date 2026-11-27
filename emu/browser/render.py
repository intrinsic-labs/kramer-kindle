# -*- coding: utf-8 -*-
"""Loads a URL in QtWebKit (Qt 4.8), optionally runs a JS snippet, saves a PNG.
Python 2 + PySide, run under Xvfb. Prints the engine's user agent to stderr and the
snippet's result to stdout. Usage: render.py URL out.png [--width W --height H]
[--js CODE] [--settle MS] [--kindle-stub] [--ua-only]"""
import sys, argparse
from PySide import QtCore, QtGui, QtWebKit, QtNetwork

p = argparse.ArgumentParser()
p.add_argument("url"); p.add_argument("out")
p.add_argument("--width", type=int, default=1072)
p.add_argument("--height", type=int, default=1448)
p.add_argument("--js", default="")
p.add_argument("--settle", type=int, default=1500, help="ms to wait after load and after the snippet")
p.add_argument("--kindle-stub", action="store_true")
a = p.parse_args()

# window.kindle is Amazon's; this stand-in only logs, so pages that call it do not throw.
STUB = ("window.kindle={appmgr:{start:function(u){console.log('kindle.appmgr.start '+u)},"
        "ongo:function(u){console.log('kindle.appmgr.ongo '+u)}}};")

def u8(x):
    """Bytes for a stream that expects UTF-8 (Python 2 would otherwise try ASCII)."""
    return x.encode("utf-8") if isinstance(x, unicode) else str(x)

class Page(QtWebKit.QWebPage):
    def javaScriptConsoleMessage(self, msg, line, src):
        sys.stderr.write(u8(u"[console] %s (%s:%d)\n" % (msg, src.split("/")[-1], line))); sys.stderr.flush()
    def javaScriptAlert(self, f, m): sys.stderr.write(u8(u"[alert] %s\n" % m))

app = QtGui.QApplication(sys.argv[:1])
page = Page()
s = page.settings()
s.setAttribute(QtWebKit.QWebSettings.LocalStorageEnabled, True)
s.setAttribute(QtWebKit.QWebSettings.JavascriptEnabled, True)
s.setAttribute(QtWebKit.QWebSettings.PluginsEnabled, False)
s.setAttribute(QtWebKit.QWebSettings.AcceleratedCompositingEnabled, False)
s.setAttribute(QtWebKit.QWebSettings.OfflineStorageDatabaseEnabled, False)
page.setViewportSize(QtCore.QSize(a.width, a.height))
frame = page.mainFrame()
frame.setScrollBarPolicy(QtCore.Qt.Horizontal, QtCore.Qt.ScrollBarAlwaysOff)
frame.setScrollBarPolicy(QtCore.Qt.Vertical, QtCore.Qt.ScrollBarAlwaysOff)
if a.kindle_stub:
    frame.javaScriptWindowObjectCleared.connect(lambda: frame.evaluateJavaScript(STUB))

state = {"loaded": False, "ok": False}
def loaded(ok):
    state["loaded"], state["ok"] = True, ok
page.loadFinished.connect(loaded)

def wait(ms):
    loop = QtCore.QEventLoop(); QtCore.QTimer.singleShot(ms, loop.quit); loop.exec_()

frame.load(QtCore.QUrl(a.url))
t = 0
while not state["loaded"] and t < 30000: wait(100); t += 100
if not state["ok"]:
    sys.stderr.write("load failed: %s\n" % a.url); sys.exit(4)
ua = frame.evaluateJavaScript("navigator.userAgent")
sys.stderr.write(u8(u"userAgent: %s\n" % ua))
result = None
wait(a.settle)                      # XHRs and timers started at load
if a.js:
    result = frame.evaluateJavaScript(a.js.decode("utf-8"))
    wait(a.settle)
img = QtGui.QImage(a.width, a.height, QtGui.QImage.Format_RGB32)
img.fill(QtGui.QColor("white").rgb())
painter = QtGui.QPainter(img)
page.mainFrame().render(painter)
painter.end()
if not img.save(a.out, "PNG"):
    sys.stderr.write("could not save %s\n" % a.out); sys.exit(5)
if a.js and result is not None:           # after the PNG is safe
    sys.stdout.write(u8(u"js result: %s\n" % result)); sys.stdout.flush()
sys.exit(0)
