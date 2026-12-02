from collections.abc import Mapping

_UNSET = object()


def apply_tile_referrer_policy(app_settings, policy=_UNSET):
    """
    Inject referrerPolicy into Leaflet TILES and OVERLAYS options.

    Needed when the document Referrer-Policy (e.g. same-site) would
    otherwise strip the Referer header from cross-origin tile requests
    that require it for token validation. Existing per-layer
    referrerPolicy values are preserved.
    """
    if policy is _UNSET:
        from . import settings as app_settings_module

        policy = app_settings_module.DJANGO_LOCI_TILE_REFERRER_POLICY
    if not policy:
        return app_settings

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
            options.setdefault("referrerPolicy", policy)
            updated.append((name, url, options))
        return updated

    app_settings["TILES"] = _inject(app_settings.get("TILES"))
    app_settings["OVERLAYS"] = _inject(app_settings.get("OVERLAYS"))
    return app_settings
