"""The URLs bookmarked in a folder named "Kindle" (any case, at any depth) in
Safari and in Brave. Read only: neither browser's file is ever written.

Safari's file is protected by macOS, so reading it can be refused depending on
what started this process; that is reported in one line and Brave is read
anyway. Only what is inside a Kindle folder is ever returned or shown."""
from __future__ import annotations

import glob
import json
import os
import plistlib
import sys
from typing import Callable, Dict, List, Optional, Tuple

from ..ids import article_id, is_web_url

HOME = os.path.expanduser("~")
SAFARI = os.environ.get("KINDLE_SAFARI_BOOKMARKS", os.path.join(HOME, "Library/Safari/Bookmarks.plist"))
BRAVE = os.environ.get("KINDLE_BRAVE_BOOKMARKS",
                       os.path.join(HOME, "Library/Application Support/BraveSoftware/Brave-Browser/*/Bookmarks"))
FOLDER = "kindle"


def _urls_below(node, children: str, is_url: Callable, url_of: Callable) -> List[str]:
    found: List[str] = []
    stack = [node]
    while stack:
        n = stack.pop()
        if is_url(n):
            found.append(url_of(n))
        stack.extend(reversed(n.get(children) or []))
    return found


def _folders(node, children: str, is_folder: Callable, name_of: Callable, is_url: Callable, url_of: Callable) -> List[str]:
    """Every URL inside any folder named Kindle (a Kindle folder is taken whole, subfolders included)."""
    found: List[str] = []
    stack = [node]
    while stack:
        n = stack.pop()
        if is_folder(n) and name_of(n).strip().lower() == FOLDER:
            found.extend(_urls_below(n, children, is_url, url_of))
        else:
            stack.extend(reversed(n.get(children) or []))
    return found


def safari(path: str = None, say: Callable = lambda line: print(line, file=sys.stderr)):
    """The URLs in Safari's Kindle folders: [] when the file has none, None when it can't be read."""
    path = path or SAFARI
    try:
        with open(path, "rb") as f:
            root = plistlib.load(f)
    except FileNotFoundError:
        return None
    except PermissionError:
        say("Safari's bookmarks can't be read from here (macOS privacy protection); using Brave only.")
        return None
    except (OSError, ValueError, plistlib.InvalidFileException):
        say("Safari's bookmarks file was not understood; skipped.")
        return None
    return _folders(root, "Children", lambda n: n.get("WebBookmarkType") == "WebBookmarkTypeList",
                    lambda n: str(n.get("Title") or ""), lambda n: n.get("WebBookmarkType") == "WebBookmarkTypeLeaf",
                    lambda n: str(n.get("URLString") or ""))


def brave(pattern: str = None):
    """Likewise for Brave: None if no profile file exists or any of them fails to parse."""
    found: List[str] = []
    paths = sorted(glob.glob(pattern or BRAVE))
    if not paths:
        return None
    for path in paths:
        try:
            with open(path, encoding="utf-8") as f:
                roots = (json.load(f).get("roots") or {})
        except (OSError, ValueError, AttributeError):
            return None
        for root in roots.values():
            if isinstance(root, dict):
                found.extend(_folders(root, "children", lambda n: n.get("type") == "folder", lambda n: str(n.get("name") or ""),
                                      lambda n: n.get("type") == "url", lambda n: str(n.get("url") or "")))
    return found


def sources(say: Callable = lambda line: print(line, file=sys.stderr)) -> Dict[str, Optional[List[str]]]:
    """{"safari": [http(s) URLs] | None, "brave": ...}; None means that browser's file could not be read."""
    out: Dict[str, Optional[List[str]]] = {}
    for name, urls in (("safari", safari(say=say)), ("brave", brave())):
        out[name] = None if urls is None else [u for u in urls if is_web_url(u)]
    return out


def folder_ids(found: Dict[str, Optional[List[str]]]) -> Dict[str, Optional[List[str]]]:
    """What the Kindle needs to mirror: the ids in each readable Kindle folder (None stays None)."""
    return {name: None if urls is None else sorted({article_id(u) for u in urls}) for name, urls in found.items()}


def tagged(found: Dict[str, Optional[List[str]]]) -> List[Tuple[str, str]]:
    """(url, source), each article once; a page in both browsers belongs to whichever was read first (Safari)."""
    out, seen = [], set()
    for name in ("safari", "brave"):
        for url in found.get(name) or []:
            if article_id(url) not in seen:
                seen.add(article_id(url))
                out.append((url, name))
    return out
