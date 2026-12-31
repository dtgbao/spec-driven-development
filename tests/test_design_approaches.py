"""Checks the design-approaches skill: how it shows the options, and the form, the paths and the imports of its files."""

import ast
import posixpath
import re
import sys
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / "skills"
SKILL = SKILLS / "design-approaches"
sys.path.insert(0, str(SKILLS / "spec/scripts"))
import spec_lint


class DesignApproachesSkill(unittest.TestCase):
    """The skill works alone: its description says when to use it, and its index has each file."""

    def setUp(self):
        self.text = (SKILL / "SKILL.md").read_text(encoding="utf-8")

    def test_frontmatter(self):
        name, description = re.findall(r'\A---\nname: (.+)\ndescription: "([^"]+)"\n---\n', self.text)[0]
        self.assertEqual(name, SKILL.name)
        self.assertLessEqual(len(description), 1024)
        self.assertRegex(description, r"Use when .+ Use also when .+ Not for ")

    def test_each_path_exists(self):
        paths = re.findall(r"`(references/[^`]+)`", self.text)
        self.assertTrue(paths)
        self.assertEqual([p for p in paths if not (SKILL / p).is_file()], [])

    def test_it_shows_each_part_before_the_question(self):
        before = self.text.split("## After the answer")[0]
        show = before.split("## Show each option\n")[1]
        for part in ("flow diagram", "folder tree", "**Good** and **Bad**", "one table that compares"):
            self.assertIn(part, show)
        self.assertIn("Do not read the code of an option before the answer", show)
        self.assertIn("sed '/^## Code$/,$d' <file>", before)


class DesignApproaches(unittest.TestCase):
    """One file for each design approach. The user sees each option before the question, so Code is the last part."""

    ROOT = SKILL / "references"
    PARTS = ("When to use", "Flow", "Folder hierarchy", "Can import", "Good and Bad", "Code")
    HELPERS = (  # they are no design approach
        "backend/overview",
        "frontend/overview",
        "frontend/flutter/shared",
        "frontend/flutter/mvvm-shared",
        "frontend/flutter/ddd-shared",
    )

    def setUp(self):
        texts = {
            p.relative_to(self.ROOT).with_suffix("").as_posix(): p.read_text(encoding="utf-8")
            for p in self.ROOT.rglob("*.md")
        }
        self.helpers = {name: texts.pop(name) for name in self.HELPERS}
        self.options = texts
        self.code = {n: dict(self.blocks(t)) for n, t in (texts | self.helpers).items()}

    @staticmethod
    def blocks(text):
        """Each file of the code. The overview has app/db.py two times, and the first one is the default."""
        found = re.findall(r"(?ms)^### `([^`]+)`(?: with [^\n]+)?\n\n(?:[^`#\n][^\n]*\n\n)?```\w+\n(.*?)^```", text)
        return reversed(found)

    def full(self, name):
        """The code of an option with the shared files that it names."""
        shared = {"backend": "backend/overview", "frontend/flutter": "frontend/flutter/shared"}
        layers = re.match(r"frontend/flutter/(mvvm|ddd)-", name)
        helper = f"{layers[0]}shared" if layers else shared.get(name.rpartition("/")[0], name)
        return self.code[helper] | self.code[name]

    def tree(self, name):
        block = re.search(r"(?ms)^## Folder hierarchy\n.*?^```text\n(.*?)^```", self.options[name])
        assert block, name
        return [p for _, _, p in spec_lint.tree_paths(list(enumerate(block[1].splitlines())))]

    def listed(self):
        """The rows of the overviews: (file, name, default)."""
        for part in ("backend", "frontend"):
            for line in self.helpers[f"{part}/overview"].split("## Approaches")[1].split("\n## ")[0].splitlines():
                if file := re.search(r"`([\w/-]+)\.md`", line):
                    cells = [c.strip() for c in line.strip("|").split("|")]
                    name = cells[[f"`{file[1]}.md`" == c for c in cells].index(True) - 1]
                    yield f"{part}/{file[1]}", name.removesuffix(" (default)"), name.endswith(" (default)")

    def test_the_overviews_list_each_file_with_its_name(self):
        rows = list(self.listed())
        self.assertEqual(sorted(file for file, _, _ in rows), sorted(self.options))
        for file, name, _ in rows:
            self.assertEqual(self.options[file].split("\n")[0], f"# {name}")

    def test_each_platform_has_two_or_three_options_with_the_default_first(self):
        rows = [r for r in self.listed() if "This is an addition." not in self.options[r[0]]]
        folders = {p.relative_to(self.ROOT).as_posix() for p in self.ROOT.glob("frontend/*/")} | {"backend"}
        self.assertEqual({file.rpartition("/")[0] for file, _, _ in rows}, folders)
        for folder in folders:
            with self.subTest(folder=folder):
                default = [d for file, _, d in rows if file.rpartition("/")[0] == folder]
                # Flutter has three structures, and each one has a file for Riverpod and for BLoC
                self.assertIn(len(default), (6,) if folder == "frontend/flutter" else (2, 3))
                self.assertEqual(default, [True] + [False] * (len(default) - 1))

    def test_each_file_has_the_same_parts_and_the_code_is_last(self):
        for name, text in self.options.items():
            with self.subTest(name=name):
                parts = re.findall(r"(?m)^## (.+)$", text)
                self.assertEqual([p for p in parts if p in self.PARTS], list(self.PARTS))
                self.assertEqual(parts[-1], "Code")
                self.assertRegex(text, r"(?m)^- \*\*Good:\*\* \S.*\n- \*\*Bad:\*\* \S")
                self.assertIn("| Folder | Holds | Can import |", text)
                self.assertLessEqual(len(text.split("\n## Code\n")[0].splitlines()), 100)

    def test_the_backend_overview_has_the_commit_and_the_other_frameworks(self):
        text = self.helpers["backend/overview"]
        for part in ("## Who commits", "## Other languages and frameworks", "NestJS", "Django", "Request-scoped"):
            self.assertIn(part, text)

    def test_the_tree_has_each_file_of_the_code(self):
        for name in self.options:
            if self.code[name]:
                with self.subTest(name=name):
                    self.assertEqual(sorted(p for p in self.tree(name) if not p.endswith("/")), sorted(self.full(name)))

    def test_an_option_with_no_code_names_the_file_that_has_it(self):
        for name, text in self.options.items():
            if not self.code[name] and "/windows/" not in name:
                same = re.search(r"The code is the same as in `([\w-]+)\.md`", text)
                assert same, name
                self.assertTrue(self.code[f"{name.rpartition('/')[0]}/{same[1]}"], name)

    def test_each_import_has_its_file(self):
        script = r'from "((?:\.|@/)[^"]+)"'
        local = {".dart": r"import '((?:package:orders/)?[^:']+)'", ".ts": script, ".tsx": script}
        roots = {"@/": "src/", "package:orders/": "lib/"}  # the short names of the root folder
        for name in self.options:
            files = self.full(name)
            for path, code in files.items():
                stem, kind = posixpath.splitext(path)
                found = []
                for target in re.findall(local.get(kind, r"(?!)"), code):
                    root = next((r for r in roots if target.startswith(r)), None)
                    file = roots[root] + target.removeprefix(root) if root else f"{posixpath.dirname(stem)}/{target}"
                    found.append(posixpath.normpath(file).removesuffix(".dart"))
                if kind == ".py":
                    nodes = [n for n in ast.walk(ast.parse(code)) if isinstance(n, ast.ImportFrom)]
                    found = [str(n.module).replace(".", "/") for n in nodes if str(n.module).startswith("app.")]
                with self.subTest(name=name, path=path):
                    self.assertLessEqual(set(found), {posixpath.splitext(p)[0] for p in files})

    def test_the_service_commits(self):
        """One place commits, and no route or repository. In Hexagonal, the use case has a port and knows no session."""
        owner = {
            "layered": "app/services/order_service.py",
            "ddd-hexagonal": "app/orders/application/use_cases/cancel_order.py",
            "vertical-slice": "app/features/cancel_order/handler.py",
            "cqrs": "app/orders/commands/cancel_order.py",
            "event-driven": "app/orders/service.py",
        }
        for name, path in owner.items():
            files = self.full(f"backend/{name}")
            self.assertEqual([p for p, code in files.items() if ".commit()" in code], [path], name)
        self.assertEqual(self.helpers["backend/overview"].count("await session.commit()"), 1)
        inside = {
            p: c for p, c in self.full("backend/ddd-hexagonal").items() if re.search(r"/(domain|application)/", p)
        }
        self.assertEqual([p for p, code in inside.items() if re.search(r"sqlalchemy|fastapi|app\.db", code)], [])

    def test_the_schemas_stay_at_the_edge(self):
        """Only these files import a DTO. Pydantic is in no rule, table, command or event."""
        users = {
            "layered": ["app/routers/orders.py"],
            "ddd-hexagonal": ["app/orders/presentation/router.py"],
            "vertical-slice": ["app/features/cancel_order/router.py"],
            "cqrs": ["app/orders/queries/list_orders.py", "app/orders/router.py"],
            "event-driven": ["app/orders/router.py"],
        }
        for name, expected in users.items():
            with self.subTest(name=name):
                files = self.full(f"backend/{name}")
                schemas = [p for p, code in files.items() if "from pydantic import" in code]
                self.assertEqual(len(schemas), 1)
                self.assertRegex(schemas[0], r"/schemas(/order)?\.py$")
                self.assertIn("from_attributes=True", files[schemas[0]])
                module = schemas[0].removesuffix(".py").replace("/", ".")
                self.assertEqual(sorted(p for p, code in files.items() if f"from {module} import" in code), expected)
                self.assertTrue(any(".model_validate(" in files[p] for p in expected))

    def test_the_layers_of_flutter_ddd_point_to_the_domain(self):
        """The domain knows no other layer and no framework. Only a repository catches an exception."""
        allowed = {
            "domain": {"domain"},
            "application": {"application", "domain"},
            "infrastructure": {"infrastructure", "domain"},
            "presentation": {"presentation", "application", "domain", "injection"},
        }
        packages = {"domain": {"equatable"}, "application": {"bloc", "equatable"}, "infrastructure": {"http"}}
        for name in ("ddd-riverpod", "ddd-bloc"):
            files = {p: c for p, c in self.full(f"frontend/flutter/{name}").items() if p.startswith("lib/")}
            self.assertEqual({p.split("/")[1] for p in files if p.count("/") > 1}, set(allowed), name)
            for path, code in files.items():
                layer = path.split("/")[1]
                if layer in allowed:
                    with self.subTest(name=name, path=path):
                        own = set(re.findall(r"import 'package:orders/(\w+)", code))
                        self.assertLessEqual(own, allowed[layer])
                        other = set(re.findall(r"import 'package:(\w+)/", code)) - {"orders"}
                        self.assertLessEqual(other, packages.get(layer, other))
            catches = [p for p, code in files.items() if re.search(r"\bcatch \(", code)]
            self.assertEqual(catches, ["lib/infrastructure/orders/order_repository_impl.dart"])

    def test_the_layers_of_flutter_mvvm_follow_the_official_guide(self):
        """View -> view model -> repository -> service. A layer knows only the next one, and only a service catches."""
        allowed = {
            r"ui/\w+/widgets/": r"ui/\w+/(widgets|view_models)/|domain/models/",
            r"ui/\w+/view_models/": r"ui/\w+/view_models/|domain/|data/repositories/\w+/\w+_repository$|config/|utils/",
            r"domain/": r"domain/|utils/",
            r"data/repositories/(\w+)/": r"data/repositories/{0}/|data/services/|domain/models/|utils/",
            r"data/services/": r"data/services/|utils/",
            r"utils/": r"utils/",
        }
        for name in ("mvvm-riverpod", "mvvm-bloc"):
            files = {p: c for p, c in self.full(f"frontend/flutter/{name}").items() if p.startswith("lib/")}
            for path, code in files.items():
                found = [(m, to) for layer, to in allowed.items() if (m := re.match(f"lib/{layer}", path))]
                for layer, targets in found:
                    for target in re.findall(r"import '([^:']+)\.dart'", code):
                        full = posixpath.normpath(f"{posixpath.dirname(path)}/{target}")
                        with self.subTest(name=name, path=path, target=full):
                            self.assertRegex(full, f"^lib/(?:{targets.replace('{0}', (*layer.groups(), '')[0])})")
            catches = [p for p, code in files.items() if re.search(r"\bcatch \(", code)]
            self.assertEqual(catches, ["lib/data/services/api/api_client.dart"])


if __name__ == "__main__":
    unittest.main()
