from collections.abc import Mapping

# Overrides a restrictive document Referrer-Policy (e.g. same-site) so
# cross-origin tile requests still send a Referer for token validation,
# while keeping the full URL path for path-restricted providers.
TILE_REFERRER_POLICY = "no-referrer-when-downgrade"


def apply_tile_referrer_policy(app_settings):
    """
    Inject referrerPolicy into Leaflet TILES and OVERLAYS options.

    Needed when the document Referrer-Policy (e.g. same-site) would
    otherwise strip the Referer header from cross-origin tile requests
    that require it for token validation. Existing per-layer
    referrerPolicy values are preserved.
    """

    def _inject(layers):
        updated = []
        for layer in layers or []:
            name, url = layer[0], layer[1]
            options = layer[2] if len(layer) > 2 else {}
            if isinstance(options, Mapping):
                options = dict(options)
            elif options:
                # Plain or lazy (gettext_lazy) attribution string.
                options = {"attribution": options}
            else:
                options = {}
            options.setdefault("referrerPolicy", TILE_REFERRER_POLICY)
            updated.append((name, url, options))
        return updated

    app_settings["TILES"] = _inject(app_settings.get("TILES"))
    app_settings["OVERLAYS"] = _inject(app_settings.get("OVERLAYS"))
    return app_settings
