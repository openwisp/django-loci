from copy import deepcopy
from unittest.mock import patch

from django.conf import settings
from django.core.checks import Warning
from django.utils.functional import Promise
from django.utils.translation import gettext_lazy as _

from ...apps import test_geocoding
from ...leaflet import apply_tile_referrer_policy
from .. import TestLociMixin


class BaseTestApps(TestLociMixin):
    @patch("django_loci.apps.geocode", return_value=None)
    @patch.object(settings, "TESTING", False)
    def test_geocode_strict(self, geocode_mocked):
        warning = test_geocoding()
        self.assertEqual(
            warning,
            [
                Warning(
                    "Geocoding service is experiencing issues or is not properly configured"
                )
            ],
        )
        geocode_mocked.assert_called_once()

    def test_apply_tile_referrer_policy(self):
        from django_loci import settings as app_settings

        lazy_attribution = _("Lazy attribution")
        base_settings = {
            "TILES": [
                (
                    "Custom",
                    "https://tiles.example/{z}/{x}/{y}.png?token=abc",
                    {"attribution": "Example"},
                ),
                (
                    "Legacy",
                    "https://legacy.example/{z}/{x}/{y}.png",
                    "Legacy attribution",
                ),
                (
                    "Lazy",
                    "https://lazy.example/{z}/{x}/{y}.png",
                    lazy_attribution,
                ),
                (
                    "LazyDict",
                    "https://lazydict.example/{z}/{x}/{y}.png",
                    {"attribution": lazy_attribution},
                ),
                (
                    "EmptyOpts",
                    "https://empty.example/{z}/{x}/{y}.png",
                    None,
                ),
                (
                    "NoOpts",
                    "https://noopts.example/{z}/{x}/{y}.png",
                ),
            ],
            "OVERLAYS": [
                (
                    "Overlay",
                    "https://overlay.example/{z}/{x}/{y}.png",
                    {"attribution": "Overlay", "referrerPolicy": "origin"},
                )
            ],
        }

        with self.subTest("disabled when policy is unset"):
            result = apply_tile_referrer_policy(deepcopy(base_settings), policy=None)
            self.assertNotIn("referrerPolicy", result["TILES"][0][2])

        with self.subTest("injects policy and preserves existing values"):
            result = apply_tile_referrer_policy(
                deepcopy(base_settings), policy="strict-origin"
            )
            self.assertEqual(result["TILES"][0][2]["referrerPolicy"], "strict-origin")
            self.assertEqual(
                result["TILES"][1][2],
                {
                    "attribution": "Legacy attribution",
                    "referrerPolicy": "strict-origin",
                },
            )
            self.assertEqual(
                result["TILES"][4][2],
                {"referrerPolicy": "strict-origin"},
                msg="Falsy non-mapping options must normalize to an empty dict",
            )
            self.assertEqual(
                result["TILES"][5][2],
                {"referrerPolicy": "strict-origin"},
                msg="Missing options must still receive referrerPolicy",
            )
            self.assertEqual(
                result["OVERLAYS"][0][2]["referrerPolicy"],
                "origin",
                msg="Explicit per-layer referrerPolicy must not be overwritten",
            )

        with self.subTest("preserves gettext_lazy attribution strings"):
            result = apply_tile_referrer_policy(
                deepcopy(base_settings), policy="origin"
            )
            self.assertIsInstance(
                result["TILES"][2][2]["attribution"],
                Promise,
                msg="Legacy lazy attribution must stay lazy",
            )
            self.assertIs(
                result["TILES"][2][2]["attribution"],
                lazy_attribution,
            )
            self.assertEqual(result["TILES"][2][2]["referrerPolicy"], "origin")
            self.assertIs(
                result["TILES"][3][2]["attribution"],
                lazy_attribution,
                msg="Dict lazy attribution must stay lazy",
            )

        with self.subTest("reads DJANGO_LOCI_TILE_REFERRER_POLICY"):
            tiles = {
                "TILES": [("Map", "https://tiles.example/{z}/{x}/{y}.png", {})],
                "OVERLAYS": [],
            }
            with patch.object(
                app_settings, "DJANGO_LOCI_TILE_REFERRER_POLICY", "origin"
            ):
                result = apply_tile_referrer_policy(tiles)
            self.assertEqual(result["TILES"][0][2]["referrerPolicy"], "origin")
