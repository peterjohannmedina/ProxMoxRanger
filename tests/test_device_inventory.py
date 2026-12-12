import json
import unittest
from unittest.mock import patch

with patch("logging.basicConfig"), patch("threading.Thread.start"):
    from scripts import pmranger


class DeviceInventoryTest(unittest.TestCase):
    def test_only_mountable_filesystems_are_listed(self):
        inventory = {"blockdevices": [
            {"name": "sda", "type": "disk", "children": [
                {"name": "sda1", "type": "part", "fstype": "swap"},
                {"name": "sda2", "type": "part", "fstype": "swap", "mountpoint": "[SWAP]"},
                {"name": "sda3", "type": "part", "fstype": "ext4", "size": "512M"},
            ]},
            {"name": "sdb", "type": "disk", "fstype": "zfs_member"},
            {"name": "sdc", "type": "disk", "fstype": "LVM2_member"},
            {"name": "sdd", "type": "disk", "fstype": "xfs", "size": "1.5T"},
        ]}
        with patch.object(pmranger, "run_cmd", return_value=(True, json.dumps(inventory))) as run:
            response = pmranger.app.test_client().get("/api/devices")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [(d["name"], d["size"]) for d in response.get_json()["devices"]],
            [("/dev/sda3", "512M"), ("/dev/sdd", "1.5T")],
        )
        run.assert_called_once()  # No filesystem usage lookup for [SWAP].
