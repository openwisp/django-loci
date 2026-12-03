from collections.abc import Mapping

# Matches Leaflet's current TileLayer default and keeps sending an origin
# referrer for cross-origin HTTPS tiles when the document policy is
# restrictive (e.g. same-site), which token-based tile providers need.
TILE_REFERRER_POLICY = "strict-origin-when-cross-origin"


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
