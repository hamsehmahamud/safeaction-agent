import unittest
from pathlib import Path

HTML = (
    Path(__file__).resolve().parents[1] / "website" / "index.html"
).read_text(encoding="utf-8")


class WebsiteLiveSectionTests(unittest.TestCase):
    def test_open_issues_show_labels_and_branch_names(self):
        self.assertIn('id="issues"', HTML)
        self.assertIn("i.labels", HTML)
        self.assertIn("branchHtml(i)", HTML)
        self.assertIn("issue-branch", HTML)
        self.assertIn("branch name:", HTML)

    def test_contributors_with_avatars_and_fallback(self):
        self.assertIn('id="contributors"', HTML)
        self.assertIn("avatar_url", HTML)
        self.assertIn("Could not load contributors", HTML)

    def test_pypi_downloads_with_fallback(self):
        self.assertIn('id="stat-downloads"', HTML)
        self.assertIn("pypistats.org", HTML)

    def test_claim_an_issue_cta(self):
        self.assertIn("Claim an issue", HTML)
        self.assertIn("One person per issue", HTML)
        self.assertIn("I will build this", HTML)

    def test_no_cookies_or_tracking(self):
        self.assertNotIn("document.cookie", HTML)
        self.assertNotIn("localStorage", HTML)
        self.assertNotIn("google-analytics", HTML)

    def test_mobile_branch_chip_wraps(self):
        self.assertIn("@media (max-width:640px)", HTML)


if __name__ == "__main__":
    unittest.main()
