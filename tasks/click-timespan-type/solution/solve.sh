#!/bin/bash
# Reference solution: applies the generated reference patch for
# feature 'Add a TimeSpan parameter type for durations like 1h30m' on click 8.1.8 @ 934813e4d421.
set -euo pipefail
cd /app/repo
patch -p1 <<'HARBOR_REFERENCE_PATCH_EOF'
--- a/src/click/__init__.py
+++ b/src/click/__init__.py
@@ -52,6 +52,7 @@
 from .termui import style as style
 from .termui import unstyle as unstyle
 from .types import BOOL as BOOL
+from .types import TimeSpan as TimeSpan
 from .types import Choice as Choice
 from .types import DateTime as DateTime
 from .types import File as File

--- a/src/click/types.py
+++ b/src/click/types.py
@@ -1,4 +1,5 @@
 import os
+import re
 import stat
 import sys
 import typing as t
@@ -764,6 +765,56 @@
 def _is_file_like(value: t.Any) -> "te.TypeGuard[t.IO[t.Any]]":
     return hasattr(value, "read") or hasattr(value, "write")
 
+
+class TimeSpan(ParamType):
+    """The ``TimeSpan`` type converts human-readable durations such as
+    ``90s``, ``15m``, ``1h30m`` or ``2d`` into a number of seconds.
+
+    Supported units are ``s`` (seconds), ``m`` (minutes), ``h`` (hours)
+    and ``d`` (days). Units are case-insensitive and may be combined in
+    any order; each chunk contributes its value in seconds. Whitespace
+    is allowed between chunks. Fractional numbers are allowed and the
+    total is rounded to the nearest whole second.
+
+    .. versionadded:: 8.1.9
+    """
+
+    name = "time span"
+
+    _UNITS = {
+        "s": 1,
+        "m": 60,
+        "h": 3600,
+        "d": 86400,
+    }
+
+    def convert(
+        self,
+        value: t.Any,
+        param: t.Optional["Parameter"],
+        ctx: t.Optional["Context"],
+    ) -> t.Any:
+        if isinstance(value, bool):
+            self.fail(f"{value!r} is not a valid time span", param, ctx)
+        if isinstance(value, int):
+            return value
+
+        text = value.strip() if isinstance(value, str) else value
+        if not isinstance(text, str) or not text:
+            self.fail(f"{value!r} is not a valid time span", param, ctx)
+
+        if re.fullmatch(
+            r"(?:\d+(?:\.\d+)?\s*[smhd]\s*)+", text, flags=re.IGNORECASE
+        ) is None:
+            self.fail(f"{value!r} is not a valid time span", param, ctx)
+
+        total_seconds = 0.0
+        for number_text, unit in re.findall(
+            r"(\d+(?:\.\d+)?)\s*([smhd])", text, flags=re.IGNORECASE
+        ):
+            total_seconds += float(number_text) * self._UNITS[unit.lower()]
+
+        return int(round(total_seconds))
 
 class Path(ParamType):
     """The ``Path`` type is similar to the :class:`File` type, but

HARBOR_REFERENCE_PATCH_EOF
