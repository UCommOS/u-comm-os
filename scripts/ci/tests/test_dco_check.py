"""Unit tests for ``dco_check`` (spec §12.1, TestDco)."""
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import dco_check  # noqa: E402

ADA = "ada@example.org"


def commit(sha="a" * 40, parents=1, name="Ada", email=ADA, message="feat: add a thing\n", trailers=()):
    text = message.rstrip("\n") + "\n"
    if trailers:
        text += "\n" + "".join(f"{trailer}\n" for trailer in trailers)
    return {"sha": sha, "parents": ["0" * 40] * parents, "author_name": name, "author_email": email, "message": text}


def git(repo, *args, env=None):
    full = {"GIT_AUTHOR_NAME": "Ada", "GIT_AUTHOR_EMAIL": ADA, "GIT_COMMITTER_NAME": "Ada", "GIT_COMMITTER_EMAIL": ADA}
    full.update(env or {})
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True, env={**os.environ, **full}).stdout.strip()


class TestDco(unittest.TestCase):
    # ---- the rule ---------------------------------------------------------------
    def test_signed_off_ok(self):
        signed = commit(trailers=["Signed-off-by: Ada <ada@example.org>"])
        self.assertEqual(dco_check.evaluate([signed]), [])

    def test_signoff_with_a_coauthor_trailer(self):
        signed = commit(trailers=["Co-Authored-By: GLM via OpenCode <noreply@z.ai>", "Signed-off-by: Ada <ADA@EXAMPLE.ORG>"])
        self.assertEqual(dco_check.evaluate([signed]), [])  # e-mail addresses compare case-insensitively

    def test_missing_signoff(self):
        [problem] = dco_check.evaluate([commit()])
        self.assertIn("a" * 40, problem)
        self.assertIn("no Signed-off-by", problem)

    def test_signoff_must_match_the_author(self):
        [problem] = dco_check.evaluate([commit(trailers=["Signed-off-by: Grace <grace@example.org>"])])
        self.assertIn("does not match the author", problem)

    def test_trailer_from_another_author_does_not_count(self):
        signed_by_other = commit(trailers=["Co-Authored-By: Grace <grace@example.org>", "Signed-off-by: Grace <grace@example.org>"])
        self.assertEqual(len(dco_check.evaluate([signed_by_other])), 1)

    def test_merge_commits_are_skipped(self):
        merge = commit(parents=2)
        self.assertEqual(dco_check.evaluate([merge]), [])

    def test_signoff_inside_the_body_is_not_a_trailer(self):
        body_only = commit(message="feat: add a thing\n\nWhy: because.\nSigned-off-by: Ada <ada@example.org>\nMore text.\n")
        self.assertEqual(len(dco_check.evaluate([body_only])), 1)

    def test_every_commit_is_reported(self):
        problems = dco_check.evaluate([commit(sha="1" * 40), commit(sha="2" * 40, trailers=["Signed-off-by: Ada <ada@example.org>"]), commit(sha="3" * 40)])
        self.assertEqual([problem.split(":")[0] for problem in problems], ["1" * 40, "3" * 40])

    # ---- reading the commits ------------------------------------------------------
    def test_trailers_are_the_last_paragraph(self):
        message = "feat: x\n\nBody.\n\nSigned-off-by: Ada <ada@example.org>\nCo-Authored-By: Bob <bob@example.org>\n"
        self.assertEqual(dco_check.trailers(message), ["Signed-off-by: Ada <ada@example.org>", "Co-Authored-By: Bob <bob@example.org>"])
        self.assertEqual(dco_check.trailers("feat: x\n"), [])
        self.assertEqual(dco_check.trailers("feat: x\n\nBody only.\n"), [])

    def test_shas_are_validated_before_git_runs(self):
        for base, head in (("abc", "d" * 40), ("a" * 40, "d" * 39), ("A" * 40, "d" * 40), (None, "d" * 40)):
            with self.assertRaises(ValueError):
                dco_check.collect(base, head, repo="/nonexistent")

    def test_collect_reads_a_real_range(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            git(repo, "init", "-q", "-b", "main")
            (repo / "a").write_text("a\n")
            git(repo, "add", "a")
            git(repo, "commit", "-q", "-m", "base: signed", "-s")
            base = git(repo, "rev-parse", "HEAD")
            (repo / "b").write_text("b\n")
            git(repo, "add", "b")
            git(repo, "commit", "-q", "-m", "unsigned")
            unsigned = git(repo, "rev-parse", "HEAD")
            (repo / "c").write_text("c\n")
            git(repo, "add", "c")
            git(repo, "commit", "-q", "-m", "signed", "-s", "--trailer", "Co-Authored-By: Bob <bob@example.org>")
            head = git(repo, "rev-parse", "HEAD")

            commits = dco_check.collect(base, head, repo=str(repo))
            self.assertEqual([c["sha"] for c in commits], [unsigned, head])
            self.assertEqual(commits[0]["author_email"], ADA)
            [problem] = dco_check.evaluate(commits)
            self.assertIn(unsigned, problem)

    # ---- command line ---------------------------------------------------------------
    def run_main(self, **env):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = dco_check.main()
        return code, out.getvalue(), err.getvalue()

    def test_main_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            git(repo, "init", "-q", "-b", "main")
            (repo / "a").write_text("a\n")
            git(repo, "add", "a")
            git(repo, "commit", "-q", "-m", "base", "-s")
            base = git(repo, "rev-parse", "HEAD")
            (repo / "b").write_text("b\n")
            git(repo, "add", "b")
            git(repo, "commit", "-q", "-m", "bad: unsigned")
            bad = git(repo, "rev-parse", "HEAD")
            git(repo, "commit", "-q", "--amend", "-m", "good: signed", "-s")
            good = git(repo, "rev-parse", "HEAD")

            saved = {key: os.environ.get(key) for key in ("DCO_BASE_SHA", "DCO_HEAD_SHA", "DCO_REPOSITORY")}
            try:
                os.environ.update({"DCO_BASE_SHA": base, "DCO_HEAD_SHA": good, "DCO_REPOSITORY": str(repo)})
                code, out, _ = self.run_main()
                self.assertEqual(code, 0, out)
                self.assertIn("1 commits checked", out)

                os.environ["DCO_HEAD_SHA"] = bad
                code, out, _ = self.run_main()
                self.assertEqual(code, 1)
                self.assertIn("no Signed-off-by", out)

                os.environ["DCO_HEAD_SHA"] = "not-a-sha"
                code, _, err = self.run_main()
                self.assertEqual(code, 2)
                self.assertIn("40", err)
            finally:
                for key, value in saved.items():
                    if value is None:
                        os.environ.pop(key, None)
                    else:
                        os.environ[key] = value


if __name__ == "__main__":
    unittest.main()
