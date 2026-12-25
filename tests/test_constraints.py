"""제약 사항 확인: 소스 코드에 dict, set, collections가 쓰이지 않았는지 검사한다."""

import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
FORBIDDEN_NODES = (ast.Dict, ast.DictComp, ast.Set, ast.SetComp)
FORBIDDEN_NAMES = ("dict", "set", "frozenset")
FORBIDDEN_MODULES = ("collections", "heapq", "queue")


class ConstraintTest(unittest.TestCase):
    def test_no_forbidden_types(self):
        sources = [ROOT / "main.py"] + sorted((ROOT / "mini_redis").rglob("*.py"))
        self.assertGreater(len(sources), 10)
        for path in sources:
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                where = "{}:{}".format(path.name, getattr(node, "lineno", 0))
                self.assertNotIsInstance(node, FORBIDDEN_NODES, where)
                if isinstance(node, ast.Name):
                    self.assertNotIn(node.id, FORBIDDEN_NAMES, where)
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn(alias.name.split(".")[0], FORBIDDEN_MODULES, where)
                if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                    self.assertNotIn(node.module.split(".")[0], FORBIDDEN_MODULES, where)


if __name__ == "__main__":
    unittest.main()
