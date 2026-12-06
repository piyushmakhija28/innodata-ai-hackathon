ID = "click-hidden-arguments"
TITLE = "Support hidden=True for click.Argument (hide from usage and help)"
DIFFICULTY = "medium"
CATEGORY = "feature-development"
TAGS = ["python", "cli", "help-output"]
REGRESSION_TESTS = ["tests/test_arguments.py", "tests/test_basic.py", "tests/test_formatting.py"]

EDITS = [
    {
        "file": "src/click/core.py",
        "position": "replace",
        "anchor": '''    def __init__(
        self,
        param_decls: t.Sequence[str],
        required: t.Optional[bool] = None,
        **attrs: t.Any,
    ) -> None:
        if required is None:
            if attrs.get("default") is not None:
                required = False
            else:
                required = attrs.get("nargs", 1) > 0

        if "multiple" in attrs:
            raise TypeError("__init__() got an unexpected keyword argument 'multiple'.")

        super().__init__(param_decls, required=required, **attrs)
''',
        "payload": '''    def __init__(
        self,
        param_decls: t.Sequence[str],
        required: t.Optional[bool] = None,
        hidden: bool = False,
        **attrs: t.Any,
    ) -> None:
        if required is None:
            if attrs.get("default") is not None:
                required = False
            else:
                required = attrs.get("nargs", 1) > 0

        if "multiple" in attrs:
            raise TypeError("__init__() got an unexpected keyword argument 'multiple'.")

        super().__init__(param_decls, required=required, **attrs)
        self.hidden = hidden
''',
    },
    {
        "file": "src/click/core.py",
        "position": "replace",
        "anchor": '''    def get_usage_pieces(self, ctx: Context) -> t.List[str]:
        return [self.make_metavar()]
''',
        "payload": '''    def get_usage_pieces(self, ctx: Context) -> t.List[str]:
        if self.hidden:
            return []
        return [self.make_metavar()]
''',
    },
]
