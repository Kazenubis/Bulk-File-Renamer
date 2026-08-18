import os
import shutil
import tempfile
import unittest

from renamer import plan_renames, apply_renames


class TestPlanRenames(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="renamer_test_")

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def touch(self, *names):
        for name in names:
            open(os.path.join(self.tmpdir, name), "w").close()

    def test_simple_regex_replace(self):
        self.touch("IMG_001.jpg", "IMG_002.jpg")
        plan = plan_renames(self.tmpdir, r"^IMG_", "vacation_")
        by_name = {p["old_name"]: p for p in plan}
        self.assertEqual(by_name["IMG_001.jpg"]["new_name"], "vacation_001.jpg")
        self.assertEqual(by_name["IMG_001.jpg"]["status"], "ok")

    def test_unchanged_files_are_flagged_unchanged_not_ok(self):
        self.touch("readme.txt")
        plan = plan_renames(self.tmpdir, r"^IMG_", "vacation_")
        self.assertEqual(plan[0]["status"], "unchanged")
        self.assertEqual(plan[0]["new_name"], "readme.txt")

    def test_regex_backreferences_work(self):
        self.touch("report-2026-01.csv")
        plan = plan_renames(self.tmpdir, r"report-(\d+)-(\d+)\.csv", r"\1_\2_report.csv")
        self.assertEqual(plan[0]["new_name"], "2026_01_report.csv")
        self.assertEqual(plan[0]["status"], "ok")

    def test_no_regex_mode_does_plain_text_replace(self):
        self.touch("file (copy).txt")
        plan = plan_renames(self.tmpdir, "(copy)", "final", use_regex=False)
        self.assertEqual(plan[0]["new_name"], "file final.txt")

    def test_invalid_regex_reported_as_error(self):
        self.touch("a.txt")
        plan = plan_renames(self.tmpdir, "(unclosed", "x")
        self.assertEqual(plan[0]["status"], "error")
        self.assertIn("Invalid regex", plan[0]["reason"])

    def test_collision_when_two_files_rename_to_same_target(self):
        self.touch("a1.txt", "a2.txt")
        plan = plan_renames(self.tmpdir, r"\d", "")
        statuses = {p["old_name"]: p["status"] for p in plan}
        self.assertEqual(statuses["a1.txt"], "collision")
        self.assertEqual(statuses["a2.txt"], "collision")

    def test_collision_when_target_already_exists(self):
        self.touch("draft.txt", "final.txt")
        plan = plan_renames(self.tmpdir, "draft", "final")
        by_name = {p["old_name"]: p for p in plan}
        self.assertEqual(by_name["draft.txt"]["status"], "collision")

    def test_dry_run_never_touches_disk(self):
        self.touch("IMG_001.jpg")
        plan_renames(self.tmpdir, r"^IMG_", "vacation_")
        self.assertTrue(os.path.exists(os.path.join(self.tmpdir, "IMG_001.jpg")))
        self.assertFalse(os.path.exists(os.path.join(self.tmpdir, "vacation_001.jpg")))


class TestApplyRenames(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="renamer_test_")

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def touch(self, *names):
        for name in names:
            open(os.path.join(self.tmpdir, name), "w").close()

    def test_applies_ok_entries_and_skips_collisions(self):
        self.touch("IMG_001.jpg", "IMG_002.jpg", "final.txt")
        plan = plan_renames(self.tmpdir, r"^IMG_", "vacation_")
        # add a fabricated collision entry to confirm it's skipped, not applied
        plan.append({"old_name": "final.txt", "new_name": "final.txt", "status": "collision", "reason": "x"})

        renamed, errors = apply_renames(self.tmpdir, plan)

        self.assertEqual(renamed, 2)
        self.assertEqual(errors, [])
        self.assertTrue(os.path.exists(os.path.join(self.tmpdir, "vacation_001.jpg")))
        self.assertTrue(os.path.exists(os.path.join(self.tmpdir, "vacation_002.jpg")))
        self.assertFalse(os.path.exists(os.path.join(self.tmpdir, "IMG_001.jpg")))

    def test_full_plan_then_apply_round_trip(self):
        self.touch("report-2026-01.csv", "report-2026-02.csv")
        plan = plan_renames(self.tmpdir, r"report-(\d+)-(\d+)\.csv", r"\1_\2_report.csv")
        renamed, errors = apply_renames(self.tmpdir, plan)
        self.assertEqual(renamed, 2)
        self.assertEqual(sorted(os.listdir(self.tmpdir)),
                          ["2026_01_report.csv", "2026_02_report.csv"])


if __name__ == "__main__":
    unittest.main()
