import re
import shlex
import unittest
from contextlib import ExitStack
from unittest.mock import patch

with patch("logging.basicConfig"), patch("threading.Thread.start"):
    from scripts import pmranger


class MountTablesTest(unittest.TestCase):
    def test_only_the_mount_source_selects_the_table(self):
        records = [
            "/dev/nvme0n1p1 on /media/archive type ext4 (rw)",
            "tmpfs on /run/guest/dev/sda type tmpfs (rw)",
        ]

        def inventory(command):
            if command == "hostname":
                return True, "test-host"
            # Apply the application's grep expression to synthetic mount output.
            args = shlex.split(command)
            self.assertEqual(args[:3], ["mount", "|", "grep"])
            pattern = re.compile(args[-1])
            invert = "-v" in args
            lines = [line for line in records if bool(pattern.search(line)) != invert]
            return bool(lines), "\n".join(lines)

        with ExitStack() as stack:
            for name in ("get_devices", "get_shares", "get_system_users",
                         "get_smb_users", "get_share_acls"):
                stack.enter_context(patch.object(pmranger, name, return_value=[]))
            stack.enter_context(patch.object(pmranger, "run_cmd", side_effect=inventory))
            stack.enter_context(patch("socket.socket", side_effect=OSError))
            response = pmranger.app.test_client().get("/shares")

        self.assertEqual(response.status_code, 200)
        tables = response.get_data(as_text=True).split("Mounted Devices", 1)[1]
        devices, system = tables.split("System Filesystems", 1)
        self.assertIn("/media/archive", devices)
        self.assertNotIn("/run/guest/dev/sda", devices)
        self.assertIn("/run/guest/dev/sda", system)
        self.assertNotIn("/media/archive", system)
