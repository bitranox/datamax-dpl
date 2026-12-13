"""How deep the two JSON readers behind a JSON array ``--data`` file go, for the tests that pin it."""

from __future__ import annotations

import sys

#: The rules' nesting limit, the outer array counted: a 1025th level of arrays and objects together
#: is refused, by the walk as by a whole parse.
RULES_DEPTH = 1024

#: Python 3.10 and 3.11 read JSON only as deep as the interpreter's recursion limit lets them
#: (sys.getrecursionlimit, 1000 by default, less the frames already on the stack): about 995 levels,
#: short of the rules'. The element finder then stops with a RecursionError, and the file is refused
#: by name. 3.12 and later read 2000 levels and more (measured 2026-11-04, 3.10 to 3.15, Linux and
#: Windows), so their RecursionError comes only past the rules' limit and reads as their refusal.
READER_STOPS_SHORT_OF_THE_RULES = sys.version_info < (3, 12)

__all__ = ["READER_STOPS_SHORT_OF_THE_RULES", "RULES_DEPTH"]
