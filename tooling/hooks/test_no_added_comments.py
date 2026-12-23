import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import no_added_comments as nac


class CommentDetection(unittest.TestCase):
    def lines(self, name, text):
        return nac.comment_lines(Path(name), text)

    def test_python_comment_flagged_hash_in_string_not(self):
        self.assertEqual(self.lines("a.py", "x = '#no'\ny = 1  # yes\n"), {2})

    def test_python_docstring_allowed(self):
        self.assertEqual(self.lines("a.py", '"""doc # not comment"""\n'), set())

    def test_shebang_allowed(self):
        self.assertEqual(self.lines("a.sh", "#!/usr/bin/env bash\necho $#\n"), set())

    def test_shell_trailing_and_param_count(self):
        self.assertEqual(self.lines("a.sh", 'echo "${#x}" # c\n'), {1})

    def test_yaml_full_line_and_trailing(self):
        self.assertEqual(self.lines("a.yml", "a: 1 # c\n# d\nb: 'x # y'\n"), {1, 2})

    def test_yaml_url_fragment_allowed(self):
        self.assertEqual(self.lines("a.yml", "u: http://x/#frag\n"), set())

    def test_dockerfile_directive_allowed_comment_not(self):
        self.assertEqual(self.lines("Dockerfile", "# syntax=docker/dockerfile:1\n# no\n"), {2})

    def test_helm_block_comment(self):
        self.assertEqual(self.lines("a.tpl", "{{/* why */}}\nx\n"), {1})

    def test_ts_line_block_and_string(self):
        text = "const a = 'http://x'; // c\n/* b\nc */\nconst d = `//x`;\n"
        self.assertEqual(self.lines("a.ts", text), {1, 2, 3})

    def test_json_and_markdown_ignored(self):
        self.assertEqual(self.lines("a.json", "// x\n"), set())
        self.assertEqual(self.lines("a.md", "# heading\n"), set())

    def test_schemas_and_lockfiles_ignored(self):
        self.assertEqual(self.lines("tooling/schemas/a.yml", "# x\n"), set())


if __name__ == "__main__":
    unittest.main()
