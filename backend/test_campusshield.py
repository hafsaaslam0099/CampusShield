"""
test_campusshield.py - PHASE 4 (Haymawn Sohail): Unit tests for every pipeline step.

Run:  python -m unittest discover backend
"""
import unittest

from detector import VERIFIED_DOMAINS, analyze_url
from features import FEATURE_NAMES, extract_features
from qr_decoder import QRError, decode_qr
from rules import check_rules, edit_distance
from shortener import is_shortener
from url_utils import InvalidURL, validate_and_parse


class TestInputValidation(unittest.TestCase):
    def test_accepts_https(self):
        self.assertEqual(validate_and_parse("https://lms.nust.edu.pk/login")["host"], "lms.nust.edu.pk")

    def test_adds_missing_scheme(self):
        self.assertEqual(validate_and_parse("nust.edu.pk")["scheme"], "http")

    def test_rejects_bad_input(self):
        for bad in ["", "   ", "javascript:alert(1)", "ftp://files.com", "mailto:a@b.com",
                    "http://", "http://exa mple.com", "http://a..b.com", 12345]:
            with self.assertRaises(InvalidURL, msg=bad):
                validate_and_parse(bad)

    def test_host_is_normalised(self):
        self.assertEqual(validate_and_parse("HTTPS://LMS.NUST.EDU.PK/Login")["host"], "lms.nust.edu.pk")

    def test_at_trick_reveals_real_host(self):
        parts = validate_and_parse("https://lms.nust.edu.pk@evil.xyz/login")
        self.assertEqual(parts["host"], "evil.xyz")
        self.assertTrue(parts["has_userinfo"])

    def test_registered_domain(self):
        self.assertEqual(validate_and_parse("https://a.b.nust.edu.pk")["registered_domain"], "nust.edu.pk")
        self.assertEqual(validate_and_parse("https://login.evil.com")["registered_domain"], "evil.com")


class TestFeatures(unittest.TestCase):
    def test_feature_count(self):
        parts = validate_and_parse("http://192.168.1.1/login")
        self.assertEqual(len(extract_features(parts)), len(FEATURE_NAMES))

    def test_ip_feature(self):
        parts = validate_and_parse("http://192.168.1.1/login")
        values = dict(zip(FEATURE_NAMES, extract_features(parts)))
        self.assertEqual(values["has_ip_host"], 1)
        self.assertEqual(values["uses_https"], 0)


class TestRules(unittest.TestCase):
    def reasons(self, url):
        return " ".join(r["text"] for r in check_rules(validate_and_parse(url), VERIFIED_DOMAINS))

    def test_edit_distance(self):
        self.assertEqual(edit_distance("nust", "nusst"), 1)

    def test_verified_domain(self):
        self.assertIn("verified university", self.reasons("https://lms.nust.edu.pk"))

    def test_lookalike(self):
        self.assertIn("misspelling", self.reasons("http://nusst-edu.com/login"))

    def test_impersonation(self):
        self.assertIn("NOT an official", self.reasons("https://comsats-portal.com/login"))

    def test_edu_pk_disguise(self):
        self.assertIn("disguise", self.reasons("https://lms.nust.edu.pk.secure-login.xyz"))

    def test_no_false_lookalike_for_normal_words(self):
        self.assertNotIn("misspelling", self.reasons("https://www.rust-lang.org/learn"))


class TestShortener(unittest.TestCase):
    def test_detects_shorteners(self):
        self.assertTrue(is_shortener("bit.ly"))
        self.assertTrue(is_shortener("www.tinyurl.com"))
        self.assertFalse(is_shortener("nust.edu.pk"))


class TestQR(unittest.TestCase):
    def test_rejects_non_image(self):
        with self.assertRaises(QRError):
            decode_qr(b"this is not an image")

    def test_rejects_empty(self):
        with self.assertRaises(QRError):
            decode_qr(b"")


class TestFullPipeline(unittest.TestCase):
    def label(self, url):
        return analyze_url(url, follow_shorteners=False)["risk_label"]

    def test_real_portals_are_low_risk(self):
        for url in ["https://lms.nust.edu.pk/login", "https://www.comsats.edu.pk/admissions",
                    "https://accounts.google.com/signin", "https://github.com"]:
            self.assertEqual(self.label(url), "Lower observed risk", url)

    def test_fake_portals_are_high_risk(self):
        for url in ["http://nusst-edu.com/student/login.php",
                    "https://lms.nust.edu.pk.secure-login.xyz/verify",
                    "http://192.168.10.5:8080/comsats/login.php",
                    "https://comsats-portal.000webhostapp.com/login"]:
            self.assertEqual(self.label(url), "Higher risk", url)

    def test_result_has_all_fields(self):
        r = analyze_url("https://lms.nust.edu.pk", follow_shorteners=False)
        for key in ["risk_label", "risk_score", "reasons", "next_step", "host", "shortener"]:
            self.assertIn(key, r)


if __name__ == "__main__":
    unittest.main()
