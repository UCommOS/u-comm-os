"""Unit tests for ``check_links`` (spec §12.1, TestLinks)."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_links  # noqa: E402


class TestCheckLinks(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def write(self, relative, text):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def broken(self):
        return [(file.relative_to(self.root).as_posix(), line, target) for file, line, target, _ in check_links.check([self.root])]

    def test_relative_links_resolve(self):
        self.write("README.md", "[guide](docs/guide.md) [dir](docs/) [enc](docs/a%20b.md) ![logo](img/logo.svg)\n")
        self.write("docs/guide.md", "# Guide\n")
        self.write("docs/a b.md", "text\n")
        self.write("img/logo.svg", "<svg/>\n")
        self.assertEqual(self.broken(), [])

    def test_broken_link_reports_file_line_and_target(self):
        self.write("README.md", "fine [a](a.md)\nbroken [b](missing.md)\n")
        self.write("a.md", "text\n")
        self.assertEqual(self.broken(), [("README.md", 2, "missing.md")])

    def test_external_links_and_anchors_are_ignored(self):
        self.write("README.md", "[u](https://example.org/x) [m](mailto:a@example.org) [a](#top) [s](a.md#top) [q](a.md?x=1) [p](//cdn.example.org/x)\n")
        self.write("a.md", "text\n")
        self.assertEqual(self.broken(), [])

    def test_fenced_code_and_inline_code_are_skipped(self):
        self.write("README.md", "```md\n[not a link](nope.md)\n```\n[real](real.md)\n\n~~~\n[x](zzz.md)\n~~~\n\n`[y](yyy.md)`\n")
        self.write("real.md", "text\n")
        self.assertEqual(self.broken(), [])

    def test_reference_definitions_are_checked(self):
        self.write("README.md", "See [the guide][guide].\n\n[guide]: missing.md\n[ok]: real.md\n")
        self.write("real.md", "text\n")
        self.assertEqual(self.broken(), [("README.md", 3, "missing.md")])

    def test_line_numbers_survive_fenced_blocks(self):
        self.write("README.md", "```\ncode\ncode\ncode\n```\n[b](missing.md)\n")
        self.assertEqual(self.broken(), [("README.md", 6, "missing.md")])

    def test_directories_are_walked_and_build_output_is_skipped(self):
        self.write("docs/deep/page.md", "[x](missing.md)\n")
        self.write("target/README.md", "[x](also-missing.md)\n")
        self.write(".ucomm-backlog/report.md", "[x](also-missing.md)\n")
        self.write("plans/task/spec.md", "[record](inspection-record.md)\n")
        self.write("plans/task/inspection-record.md", "text\n")
        self.assertEqual(self.broken(), [("docs/deep/page.md", 1, "missing.md")])

    def test_missing_root_is_an_error_not_a_pass(self):
        # A renamed directory must fail the check instead of checking nothing.
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            code = check_links.main([str(self.root / "no-such-directory"), str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("no-such-directory", err.getvalue())
        self.assertNotIn("0 broken", out.getvalue())

    def test_unusual_but_valid_markdown(self):
        self.write("README.md", '[a](foo_(bar).md) [b](<b c.md>) [![alt](img.png)](link.md)\n\n[guide]: real.md "The guide"\n')
        for name in ("foo_(bar).md", "b c.md", "img.png", "link.md", "real.md"):
            self.write(name, "text\n")
        self.assertEqual(self.broken(), [])  # none of these is a false positive

        self.write("README.md", '[a](foo_(bar).md) [b](<b c.md>) [![alt](img.png)](link.md)\n\n[guide]: real.md "The guide"\n[x](zzz.md)\n')
        (self.root / "img.png").unlink()
        (self.root / "link.md").unlink()
        self.assertEqual(
            self.broken(),
            [("README.md", 1, "img.png"), ("README.md", 1, "link.md"), ("README.md", 4, "zzz.md")],  # none is missed
        )

    def test_main_exit_codes(self):
        self.write("README.md", "[b](missing.md)\n")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = check_links.main([str(self.root)])
        self.assertEqual(code, 1)
        self.assertIn("README.md:1: target does not exist: missing.md", out.getvalue())
        self.assertIn("1 broken relative link(s)", out.getvalue())
        self.write("missing.md", "text\n")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = check_links.main([str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("0 broken", out.getvalue())

    def test_main_without_roots_is_a_usage_error(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as context:
                check_links.main([])
        self.assertEqual(context.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
