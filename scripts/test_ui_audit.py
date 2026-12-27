#!/usr/bin/env python3
"""Dependency-free tests for the UI audit helper functions."""
import unittest
import ui_audit


class UiAuditTests(unittest.TestCase):
    def test_safe_url_removes_query_and_fragment(self):
        self.assertEqual(ui_audit.safe_url("https://example.test/p?secret=x#section"),
                         "https://example.test/p")

    def test_black_on_white_contrast(self):
        self.assertAlmostEqual(ui_audit.contrast_ratio("rgb(0,0,0)", "rgb(255,255,255)"), 21, places=2)

    def test_white_on_black_contrast(self):
        self.assertAlmostEqual(ui_audit.contrast_ratio("rgb(255,255,255)", "rgb(0,0,0)"), 21, places=2)

    def test_low_normal_text_contrast_is_reported(self):
        rows=[{"selector":"p","foreground":"rgb(150,150,150)",
               "background":"rgb(255,255,255)","font_size":"16px","font_weight":"400"}]
        self.assertEqual(len(ui_audit.contrast_findings(rows,"/",390,"light")),1)

    def test_large_text_uses_lower_threshold(self):
        rows=[{"selector":"h1","foreground":"rgb(100,100,100)",
               "background":"rgb(255,255,255)","font_size":"28px","font_weight":"700"}]
        self.assertEqual(ui_audit.contrast_findings(rows,"/",1440,"light"),[])

    def test_black_text_over_translucent_white_overlay(self):
        self.assertAlmostEqual(
            ui_audit.contrast_ratio("rgb(0,0,0)", "rgb(0,0,0)", "rgba(255,255,255,0.5)"),
            5.32,
            places=1,
        )

    def test_signal_requires_matching_run_and_success_flags(self):
        signal={"schema_version":1,"run_id":"r1","pass":2,"status":"success",
            "playbook_updated":True,"playbook_fetched_back":True,
            "target_context_updated":True,"target_worktree_ready":True,
            "playbook_commit":"a"*40,"target_commit":None,"summary":"UI repaired."}
        ui_audit.validate_signal_shape(signal,"r1",2)
        with self.assertRaises(ValueError):
            ui_audit.validate_signal_shape(signal,"r2",2)
        with self.assertRaises(ValueError):
            ui_audit.validate_signal_shape(dict(signal,playbook_fetched_back=False),"r1",2)

    def test_both_theme_modes_are_required(self):
        ui_audit.validate_required_themes(["light", "dark"])
        ui_audit.validate_required_themes(["dark", "light", "dark"])
        with self.assertRaises(ValueError):
            ui_audit.validate_required_themes(["light"])
        with self.assertRaises(ValueError):
            ui_audit.validate_required_themes(["dark"])
        with self.assertRaises(ValueError):
            ui_audit.validate_required_themes([])

    def test_theme_contract_contains_required_tokens(self):
        self.assertIn("--page",ui_audit.GUIDE_TOKENS)
        self.assertIn("--bg",ui_audit.APP_TOKENS)


if __name__=="__main__":
    unittest.main()
