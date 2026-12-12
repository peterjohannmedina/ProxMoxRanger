import json
import shlex
import unittest
from unittest.mock import patch

with patch("logging.basicConfig"), patch("threading.Thread.start"):
    from scripts import pmranger


class DeviceUsageTest(unittest.TestCase):
    def test_usage_for_mountpoint_with_spaces(self):
        mountpoint = "/media/Media Archive"
        device = {
            "name": "sdb1", "type": "part", "fstype": "ext4",
            "size": "2T", "mountpoint": mountpoint,
        }

        def inventory(command):
            args = shlex.split(command)
            if args[0] == "lsblk":
                return True, json.dumps({"blockdevices": [device]})
            if args[:3] == ["df", "-h", mountpoint]:
                return True, f"/dev/sdb1 2T 1.5T 512G 75% {mountpoint}"
            return False, ""

        with patch.object(pmranger, "run_cmd", side_effect=inventory):
            response = pmranger.app.test_client().get("/api/devices")

        self.assertEqual(response.status_code, 200)
        row, = response.get_json()["devices"]
        self.assertEqual(
            (row["size"], row["used"], row["available"], row["usage_percent"]),
            ("2T", "1.5T", "512G", "75%"),
        )
