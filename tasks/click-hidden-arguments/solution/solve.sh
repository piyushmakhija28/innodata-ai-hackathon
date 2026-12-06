#!/bin/bash
# Reference solution: applies the generated reference patch for
# feature 'Support hidden=True for click.Argument (hide from usage and help)' on click 8.1.8 @ 934813e4d421.
set -euo pipefail
cd /app/repo
patch -p1 <<'HARBOR_REFERENCE_PATCH_EOF'
--- a/src/click/core.py
+++ b/src/click/core.py
@@ -2985,6 +2985,7 @@
         self,
         param_decls: t.Sequence[str],
         required: t.Optional[bool] = None,
+        hidden: bool = False,
         **attrs: t.Any,
     ) -> None:
         if required is None:
@@ -2997,6 +2998,7 @@
             raise TypeError("__init__() got an unexpected keyword argument 'multiple'.")
 
         super().__init__(param_decls, required=required, **attrs)
+        self.hidden = hidden
 
         if __debug__:
             if self.default is not None and self.nargs == -1:
@@ -3038,6 +3040,8 @@
         return name, [arg], []
 
     def get_usage_pieces(self, ctx: Context) -> t.List[str]:
+        if self.hidden:
+            return []
         return [self.make_metavar()]
 
     def get_error_hint(self, ctx: Context) -> str:

HARBOR_REFERENCE_PATCH_EOF
