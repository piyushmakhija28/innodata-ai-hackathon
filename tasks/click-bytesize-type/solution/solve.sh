#!/bin/bash
# Reference solution: applies the generated reference patch for
# feature 'Add a ByteSize parameter type for human-readable byte sizes' on click 8.1.8 @ 934813e4d421.
set -euo pipefail
cd /app/repo
patch -p1 <<'HARBOR_REFERENCE_PATCH_EOF'
--- a/src/click/__init__.py
+++ b/src/click/__init__.py
@@ -52,6 +52,7 @@
 from .termui import style as style
 from .termui import unstyle as unstyle
 from .types import BOOL as BOOL
+from .types import ByteSize as ByteSize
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
@@ -764,6 +765,85 @@
 def _is_file_like(value: t.Any) -> "te.TypeGuard[t.IO[t.Any]]":
     return hasattr(value, "read") or hasattr(value, "write")
 
+
+class ByteSize(ParamType):
+    """The ``ByteSize`` type converts human-readable byte sizes such as
+    ``1.5GB``, ``512KB`` or ``4 MiB`` into a number of bytes.
+
+    Decimal units (``B``, ``kB``, ``MB``, ``GB``, ``TB``, ``PB``, ``EB``)
+    are powers of 1000; binary units (``KiB``, ``MiB``, ``GiB``, ``TiB``,
+    ``PiB``, ``EiB``) are powers of 1024. Units are case-insensitive and
+    may be separated from the number by whitespace. A bare number is
+    interpreted as bytes.
+
+    :param strict: if true, a value without a unit suffix is rejected.
+
+    .. versionadded:: 8.1.9
+    """
+
+    name = "byte size"
+
+    _DECIMAL_UNITS = {
+        "": 1,
+        "b": 1,
+        "kb": 1000,
+        "mb": 1000**2,
+        "gb": 1000**3,
+        "tb": 1000**4,
+        "pb": 1000**5,
+        "eb": 1000**6,
+    }
+    _BINARY_UNITS = {
+        "kib": 1024,
+        "mib": 1024**2,
+        "gib": 1024**3,
+        "tib": 1024**4,
+        "pib": 1024**5,
+        "eib": 1024**6,
+    }
+
+    def __init__(self, strict: bool = False):
+        self.strict = strict
+
+    def to_info_dict(self) -> t.Dict[str, t.Any]:
+        info_dict = super().to_info_dict()
+        info_dict.update(strict=self.strict)
+        return info_dict
+
+    def convert(
+        self,
+        value: t.Any,
+        param: t.Optional["Parameter"],
+        ctx: t.Optional["Context"],
+    ) -> t.Any:
+        if isinstance(value, bool):
+            self.fail(f"{value!r} is not a valid byte size", param, ctx)
+        if isinstance(value, int):
+            return value
+        if isinstance(value, float):
+            return int(round(value))
+
+        match = re.fullmatch(
+            r"\s*(\d+(?:\.\d+)?)\s*([a-zA-Z]*)\s*", value
+        )
+        if match is None:
+            self.fail(f"{value!r} is not a valid byte size", param, ctx)
+
+        number_text, unit = match.groups()
+        unit_key = unit.lower()
+        units = {**self._DECIMAL_UNITS, **self._BINARY_UNITS}
+        if unit_key not in units:
+            self.fail(f"{value!r} is not a valid byte size", param, ctx)
+        if self.strict and unit_key == "":
+            self.fail(
+                f"{value!r} is not a valid byte size: a unit suffix is required",
+                param,
+                ctx,
+            )
+
+        number = float(number_text)
+        bytes_value = int(round(number * units[unit_key]))
+        return bytes_value
 
 class Path(ParamType):
     """The ``Path`` type is similar to the :class:`File` type, but

HARBOR_REFERENCE_PATCH_EOF
