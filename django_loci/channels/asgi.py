from channels.auth import AuthMiddlewareStack
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import AllowedHostsOriginValidator
from django.core.asgi import get_asgi_application
from django.urls import path

# Set up Django before importing the consumers, which import models.
# Python 3.14+ starts multiprocessing children with "forkserver" on Linux,
# so a fresh server process (such as the one ChannelsLiveServerTestCase
# starts) imports this module before Django is set up.
django_asgi_app = get_asgi_application()

from django_loci.channels.base import (  # isort: skip  # noqa: E402
    common_location_broadcast_path,
    location_broadcast_path,
)
from django_loci.channels.consumers import (  # isort: skip  # noqa: E402
    CommonLocationBroadcast,
    LocationBroadcast,
)

channel_routing = ProtocolTypeRouter(
    {
        "websocket": AllowedHostsOriginValidator(
            AuthMiddlewareStack(
                URLRouter(
                    [
                        path(
                            location_broadcast_path,
                            LocationBroadcast.as_asgi(),
                            name="LocationChannel",
                        ),
                        path(
                            common_location_broadcast_path,
                            CommonLocationBroadcast.as_asgi(),
                            name="AllLocationChannel",
                        ),
                    ]
                )
            )
        ),
        "http": django_asgi_app,
    }
)
