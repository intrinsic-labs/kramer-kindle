"""The puzzles in the Kindle collection, and which offer MARK: read from src/puzzle-list.h, the one list."""
import os
import re

_LIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "puzzle-list.h")
MARKS = {name: mark == "1" for name, mark in re.findall(r"^PUZZLE\((\w+), ([01])\)$", open(_LIST).read(), re.M)}
PUZZLES = list(MARKS)
