# Author: William Richmond
# Description: Configuration test using synthetic values; never reads personal .env data.
import os
import unittest
from unittest.mock import patch
from src.encryption import load_storage_key

class EnvironmentTests(unittest.TestCase):
    def test_key_is_loaded_without_credentials_or_dotenv(self):
        with patch.dict(os.environ, {'ENCRYPTION_KEY': 'ab' * 32}):
            self.assertEqual(load_storage_key(), bytes.fromhex('ab' * 32))
