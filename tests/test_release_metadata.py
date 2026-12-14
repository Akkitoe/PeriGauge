"""The Windows executable must identify the product and its release version."""

import unittest

from perigauge import __version__
from scripts.freeze import windows_version


class ReleaseMetadataTests(unittest.TestCase):
    def test_windows_resources(self):
        info = windows_version(__version__)
        self.assertIn("StringStruct('ProductName', 'PeriGauge')", info)
        for field in ("FileVersion", "ProductVersion"):
            self.assertIn(f"StringStruct('{field}', '{__version__}')", info)
        version = tuple(map(int, __version__.split("."))) + (0,)
        self.assertIn(f"filevers={version}", info)
        self.assertIn(f"prodvers={version}", info)
