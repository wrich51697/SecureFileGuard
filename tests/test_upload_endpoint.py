# Author: William Richmond
# Description: HTTP boundary tests with mocked processing; no scanning or mail is performed.
import io
import unittest
from unittest.mock import patch
from fastapi import HTTPException, UploadFile
from src.gateway.endpoints.upload_endpoint import upload_file
from src.file_upload import MAX_FILE_SIZE

class EndpointTests(unittest.TestCase):
    @patch('src.gateway.endpoints.upload_endpoint.process_file')
    @patch('src.gateway.endpoints.upload_endpoint.DatabaseManager')
    def test_valid_upload_keeps_original_name(self, database, process):
        process.return_value = {'status': 'success'}
        file = UploadFile(filename='report.txt', file=io.BytesIO(b'example'))
        self.assertEqual(upload_file(file)['status'], 'success')
        self.assertEqual(process.call_args.kwargs['original_filename'], 'report.txt')
        self.assertTrue(file.file.closed)

    def test_path_names_rejected_and_file_closed(self):
        file = UploadFile(filename='../report.txt', file=io.BytesIO(b'x'))
        with self.assertRaises(HTTPException) as error:
            upload_file(file)
        self.assertEqual(error.exception.status_code, 400)
        self.assertTrue(file.file.closed)

    def test_oversize_rejected_before_processing(self):
        file = UploadFile(filename='report.txt', file=io.BytesIO(b'x' * (MAX_FILE_SIZE + 1)))
        with self.assertRaises(HTTPException) as error:
            upload_file(file)
        self.assertEqual(error.exception.status_code, 413)
