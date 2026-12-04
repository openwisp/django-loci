from copy import deepcopy
from unittest.mock import patch

from django.apps import apps
from django.conf import settings
from django.core.checks import Warning
from django.utils.functional import Promise
from django.utils.translation import gettext_lazy as _

from ...apps import test_geocoding
from ...leaflet import TILE_REFERRER_POLICY, apply_tile_referrer_policy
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
                ),
                (
                    "OverlayDefault",
                    "https://overlay-default.example/{z}/{x}/{y}.png",
                    {},
                ),
            ],
        }

        with self.subTest("injects default policy automatically"):
            result = apply_tile_referrer_policy(deepcopy(base_settings))
            self.assertEqual(
                result["TILES"][0][2]["referrerPolicy"], TILE_REFERRER_POLICY
            )
            self.assertEqual(
                result["TILES"][1][2],
                {
                    "attribution": "Legacy attribution",
                    "referrerPolicy": TILE_REFERRER_POLICY,
                },
            )
            self.assertEqual(
                result["TILES"][4][2],
                {"referrerPolicy": TILE_REFERRER_POLICY},
                msg="Falsy non-mapping options must normalize to an empty dict",
            )
            self.assertEqual(
                result["TILES"][5][2],
                {"referrerPolicy": TILE_REFERRER_POLICY},
                msg="Missing options must still receive referrerPolicy",
            )
            self.assertEqual(
                result["OVERLAYS"][0][2]["referrerPolicy"],
                "origin",
                msg="Explicit per-layer referrerPolicy must not be overwritten",
            )
            self.assertEqual(
                result["OVERLAYS"][1][2].get("referrerPolicy"),
                TILE_REFERRER_POLICY,
                msg="Overlays without an explicit policy must receive the default",
            )

        with self.subTest("preserves gettext_lazy attribution strings"):
            result = apply_tile_referrer_policy(deepcopy(base_settings))
            self.assertIsInstance(
                result["TILES"][2][2]["attribution"],
                Promise,
                msg="Legacy lazy attribution must stay lazy",
            )
            self.assertIs(
                result["TILES"][2][2]["attribution"],
                lazy_attribution,
            )
            self.assertEqual(
                result["TILES"][2][2]["referrerPolicy"], TILE_REFERRER_POLICY
            )
            self.assertIs(
                result["TILES"][3][2]["attribution"],
                lazy_attribution,
                msg="Dict lazy attribution must stay lazy",
            )

    def test_ready_applies_tile_referrer_policy(self):
        import leaflet

        config = apps.get_app_config("django_loci")
        tiles_backup = leaflet.app_settings["TILES"]
        overlays_backup = leaflet.app_settings["OVERLAYS"]
        try:
            leaflet.app_settings["TILES"] = [
                ("Map", "https://tiles.example/{z}/{x}/{y}.png", {})
            ]
            leaflet.app_settings["OVERLAYS"] = [
                ("Overlay", "https://overlay.example/{z}/{x}/{y}.png", {})
            ]
            with (
                patch.object(config, "__setmodels__"),
                patch.object(config, "_load_receivers"),
                patch("django_loci.base.admin.restore_readonly_widget_rendering"),
            ):
                config.ready()
            self.assertEqual(
                leaflet.app_settings["TILES"][0][2]["referrerPolicy"],
                TILE_REFERRER_POLICY,
                msg="LociConfig.ready() must apply referrerPolicy to TILES",
            )
            self.assertEqual(
                leaflet.app_settings["OVERLAYS"][0][2]["referrerPolicy"],
                TILE_REFERRER_POLICY,
                msg="LociConfig.ready() must apply referrerPolicy to OVERLAYS",
            )
        finally:
            leaflet.app_settings["TILES"] = tiles_backup
            leaflet.app_settings["OVERLAYS"] = overlays_backup
