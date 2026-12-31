import os
import subprocess
import sys

from django.contrib.auth import get_user_model

from ..models import Location, ObjectLocation
from .base.test_channels import BaseTestChannels
from .testdeviceapp.models import Device


class TestChannels(BaseTestChannels):
    object_model = Device
    location_model = Location
    object_location_model = ObjectLocation
    user_model = get_user_model()

    def test_routing_import_in_new_process(self):
        # Live servers started with "spawn" (macOS) or "forkserver"
        # (Linux, Python >= 3.14) import the ASGI module before Django is set up.
        result = subprocess.run(
            [sys.executable, "-c", "import django_loci.channels.asgi"],
            env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)},
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr
