# Author: William Richmond
# Description: Explicit opt-in integration probe; never starts a daemon or elevates privileges.
import os
import unittest
from src.malware_scan import MalwareScanner

@unittest.skipUnless(os.getenv('RUN_CLAMAV_INTEGRATION') == '1', 'Opt-in local ClamAV integration check')
class ClamAVIntegrationTests(unittest.TestCase):
    def test_local_daemon_is_reachable(self):
        self.assertIsNotNone(MalwareScanner().connect_to_clamav())
