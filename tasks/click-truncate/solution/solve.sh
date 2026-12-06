#!/bin/bash
# Reference solution: applies the generated reference patch for
# feature 'Add click.truncate() width-aware string truncation helper' on click 8.1.8 @ 934813e4d421.
set -euo pipefail
cd /app/repo
patch -p1 <<'HARBOR_REFERENCE_PATCH_EOF'
--- a/src/click/__init__.py
+++ b/src/click/__init__.py
@@ -67,6 +67,7 @@
 from .types import UUID as UUID
 from .utils import echo as echo
 from .utils import format_filename as format_filename
+from .utils import truncate as truncate
 from .utils import get_app_dir as get_app_dir
 from .utils import get_binary_stream as get_binary_stream
 from .utils import get_text_stream as get_text_stream

--- a/src/click/utils.py
+++ b/src/click/utils.py
@@ -400,6 +400,30 @@
 
     return f
 
+
+def truncate(s: str, max_length: int, ellipsis: str = "…") -> str:
+    """Truncate a string to a maximum length.
+
+    If ``s`` is longer than ``max_length`` characters, it is cut short and
+    ``ellipsis`` is appended so that the returned string is exactly
+    ``max_length`` characters long. Otherwise ``s`` is returned unchanged.
+
+    :param s: the string to truncate.
+    :param max_length: the maximum length of the returned string, in
+        characters (not bytes or display cells).
+    :param ellipsis: the marker appended to truncated strings.
+    :raises ValueError: if ``max_length`` is smaller than the length of
+        ``ellipsis``.
+
+    .. versionadded:: 8.1.9
+    """
+    if max_length < len(ellipsis):
+        raise ValueError(
+            "max_length must be at least the length of ellipsis"
+        )
+    if len(s) <= max_length:
+        return s
+    return s[: max_length - len(ellipsis)] + ellipsis
 
 def format_filename(
     filename: "t.Union[str, bytes, os.PathLike[str], os.PathLike[bytes]]",

HARBOR_REFERENCE_PATCH_EOF
