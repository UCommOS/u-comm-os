"""Unit tests for ``ucomm_backlog.model`` (spec §12.1, TestModel)."""
import json
import tempfile
import unittest
from pathlib import Path

import seedfactory
from ucomm_backlog import model


class TestModel(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "backlog.json"

    def write(self, doc, *, raw=None):
        self.path.write_text(raw if raw is not None else json.dumps(doc), encoding="utf-8")
        return self.path

    def errors(self, seed):
        return model.validate(model.from_doc(seed, sha256="0" * 64))

    def assertMentions(self, errors, *words):
        for word in words:
            self.assertTrue(any(word in error for error in errors), f"no error mentions {word!r}: {errors}")

    # ---- load -----------------------------------------------------------------
    def test_load_valid(self):
        backlog = model.load(self.write(seedfactory.make_seed()))
        self.assertEqual((len(backlog.epics), len(backlog.features), len(backlog.stories)), (2, 2, 5))
        self.assertEqual(backlog.repository, seedfactory.REPOSITORY)
        self.assertEqual(len(backlog.sha256), 64)
        self.assertEqual(model.validate(backlog), [])
        empty = model.load(self.write(seedfactory.empty_seed()))
        self.assertEqual(model.validate(empty), [])
        self.assertEqual(model.creation_order(empty), [])
        self.assertEqual(model.topological_story_order(empty), [])

    def test_load_malformed(self):
        with self.assertRaises(model.SeedError):
            model.load(self.write(None, raw="{not json"))
        seed = seedfactory.make_seed()
        del seed["stories"]
        with self.assertRaisesRegex(model.SeedError, "stories"):
            model.load(self.write(seed))
        seed = seedfactory.make_seed()
        seed["epics"] = {"E00": {}}
        with self.assertRaisesRegex(model.SeedError, "epics"):
            model.load(self.write(seed))
        seed = seedfactory.make_seed()
        seed["stories"][0] = "not a record"
        with self.assertRaisesRegex(model.SeedError, r"stories\[0\]"):
            model.load(self.write(seed))
        seed = seedfactory.make_seed()
        seed["schema_version"] = 2
        with self.assertRaisesRegex(model.SeedError, "schema_version"):
            model.load(self.write(seed))
        seed = seedfactory.make_seed()
        seed["repository"] = "not a slug"
        with self.assertRaisesRegex(model.SeedError, "repository"):
            model.load(self.write(seed))
        with self.assertRaises(model.SeedError):
            model.load(self.path.parent / "missing.json")

    # ---- identifiers ----------------------------------------------------------
    def test_duplicate_id(self):
        seed = seedfactory.make_seed()
        seed["epics"].append(dict(seed["epics"][0]))
        self.assertMentions(self.errors(seed), "duplicate", "E00")

        seed = seedfactory.make_seed()
        seed["epics"][0]["id"] = "E0"
        self.assertMentions(self.errors(seed), "malformed", "E0")

        seed = seedfactory.make_seed()
        seed["stories"][2]["parent"] = "F00.01"
        seed["stories"][2]["epic"] = "E00"
        self.assertMentions(self.errors(seed), "prefix", "S01.01.01")

        seed = seedfactory.make_seed()
        seed["features"][1]["parent"] = "E00"
        self.assertMentions(self.errors(seed), "prefix", "F01.01")

    def test_unresolved_reference(self):
        seed = seedfactory.make_seed()
        seed["features"][0]["parent"] = "E99"
        self.assertMentions(self.errors(seed), "unknown parent", "E99")

        seed = seedfactory.make_seed()
        seed["stories"][0]["dependencies"] = ["S09.09.99"]
        self.assertMentions(self.errors(seed), "unknown dependency", "S09.09.99")

        seed = seedfactory.make_seed()
        seed["stories"][0]["dependencies"] = ["S00.01.01"]
        self.assertMentions(self.errors(seed), "self-dependency", "S00.01.01")

    def test_cycle(self):
        seed = seedfactory.make_seed()
        seed["stories"][0]["dependencies"] = ["S00.01.02"]
        errors = self.errors(seed)
        self.assertMentions(errors, "cycle", "S00.01.01", "S00.01.02")

    # ---- enumerations ---------------------------------------------------------
    def test_enumerations(self):
        seed = seedfactory.make_seed()
        seed["stories"][0]["risk"] = "R9"
        seed["stories"][1]["priority"] = "URGENT"
        seed["epics"][0]["milestone"] = "M7"
        seed["stories"][2]["required"] = "yes"
        seed["stories"][3]["research"] = 0
        errors = self.errors(seed)
        self.assertMentions(errors, "risk", "priority", "milestone", "required", "research")

    # ---- waves and gates ------------------------------------------------------
    def test_waves_and_gates(self):
        seed = seedfactory.make_seed()
        backlog = model.from_doc(seed, sha256="0" * 64)
        self.assertEqual(model.compute_waves(backlog), seed["dependency_waves"])
        self.assertEqual(model.warnings(backlog), [])

        seed["dependency_waves"] = [["S00.01.01", "S00.01.02"]]
        self.assertMentions(self.errors(seed), "dependency_waves")

        seed = seedfactory.make_seed()
        seed["milestone_gates"]["M0"] = "S09.09.99"
        self.assertMentions(self.errors(seed), "gate", "S09.09.99")

        seed = seedfactory.make_seed()
        seed["milestone_gates"]["M1"] = "owner-reviewed evidence"
        self.assertEqual(self.errors(seed), [])

    def test_gate_coverage_warning(self):
        seed = seedfactory.make_seed()
        seed["milestone_gates"]["M1"] = "S01.02.01"
        warnings = model.warnings(model.from_doc(seed, sha256="0" * 64))
        self.assertTrue(any("S01.01.02" in warning for warning in warnings), warnings)

    def test_malformed_records_report_errors_instead_of_crashing(self):
        seed = seedfactory.make_seed()
        del seed["epics"][0]["id"]
        del seed["features"][0]["parent"]
        del seed["stories"][0]["epic"]
        self.assertMentions(self.errors(seed), "malformed", "unknown parent", "unknown epic")

    def test_waves_must_contain_strings(self):
        seed = seedfactory.make_seed()
        seed["dependency_waves"] = [[1, "a"]]
        with self.assertRaisesRegex(model.SeedError, "dependency_waves"):
            model.from_doc(seed, sha256="0" * 64)

    def test_area_labels_must_not_collide(self):
        seed = seedfactory.make_seed()
        seed["epics"][1]["area"] = "Cross-ISA"
        seed["features"][1]["area"] = "Cross ISA"
        self.assertMentions(self.errors(seed), "area:cross-isa")

    def test_gate_ids_must_be_well_formed(self):
        seed = seedfactory.make_seed()
        seed["milestone_gates"]["M0"] = "S00.01.2"
        self.assertMentions(self.errors(seed), "gate", "S00.01.2")

    def test_control_text_and_long_titles_are_rejected(self):
        seed = seedfactory.make_seed()
        seed["stories"][0]["scope"] = "Edit me. <!-- ucomm:managed-end --> sneaky"
        seed["stories"][1]["title"] = "x" * 300
        self.assertMentions(self.errors(seed), "control text", "too long")
        self.assertEqual(model.area_slug("Security/test"), "security-test")

    # ---- ordering -------------------------------------------------------------
    def test_topological_order_puts_dependencies_first(self):
        backlog = model.from_doc(seedfactory.make_seed(), sha256="0" * 64)
        order = model.topological_story_order(backlog)
        self.assertEqual(sorted(order), sorted(s["id"] for s in backlog.stories))
        for story in backlog.stories:
            for dep in story["dependencies"]:
                self.assertLess(order.index(dep), order.index(story["id"]))

    def test_creation_order(self):
        backlog = model.from_doc(seedfactory.make_seed(), sha256="0" * 64)
        self.assertEqual(
            [rec["id"] for rec in model.creation_order(backlog)],
            ["E00", "E01", "F00.01", "F01.01", "S00.01.01", "S00.01.02", "S01.01.01", "S01.01.02", "S01.02.01"],
        )

    def test_import_order_follows_declared_waves(self):
        seed = seedfactory.empty_seed()
        seed["epics"] = [{"id": "E01", "type": "epic", "title": "Beta", "area": "Platform", "milestone": "M1", "priority": "P1"}]
        seed["features"] = [{"id": "F01.01", "type": "feature", "title": "Second", "parent": "E01", "area": "Platform", "milestone": "M1", "priority": "P1"}]
        seed["stories"] = [
            seedfactory.story("S01.01.01", "A", "F01.01", "E01", [], "M1", "R1", "P1", "Platform"),
            seedfactory.story("S01.01.02", "B", "F01.01", "E01", ["S01.01.01"], "M1", "R1", "P1", "Platform"),
            seedfactory.story("S01.01.03", "C", "F01.01", "E01", ["S01.01.02"], "M1", "R1", "P1", "Platform"),
            seedfactory.story("S01.01.04", "D", "F01.01", "E01", ["S01.01.01"], "M1", "R1", "P1", "Platform"),
        ]
        seed["dependency_waves"] = [["S01.01.01"], ["S01.01.02", "S01.01.04"], ["S01.01.03"]]
        backlog = model.from_doc(seed, sha256="0" * 64)
        self.assertEqual(model.validate(backlog), [])
        # wave by wave, not "as soon as ready": D shares B's wave although C is ready earlier
        self.assertEqual(model.topological_story_order(backlog), ["S01.01.01", "S01.01.02", "S01.01.04", "S01.01.03"])


if __name__ == "__main__":
    unittest.main()
