import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import app
import project

class ProjectTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = app.connect(Path(self.temp.name) / 'test.sqlite3')

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def test_unknown_action(self):
        with self.assertRaises(ValueError):
            project.action(self.db, {'action': 'unsupported'})

    def test_same_content_different_names(self):
        from scanner import scan
        folder = Path(self.temp.name) / 'files'
        folder.mkdir()
        (folder / 'a.txt').write_text('same', encoding='utf-8')
        (folder / 'b.txt').write_text('same', encoding='utf-8')
        (folder / 'c.txt').write_text('else', encoding='utf-8')
        report = scan(folder)
        self.assertEqual(len(report['groups']), 1)
        self.assertEqual(report['redundant_bytes'], 4)
        self.assertEqual(len(list(folder.iterdir())), 3)

    def test_unique_sizes_skip_hashing(self):
        from scanner import scan
        folder = Path(self.temp.name) / 'unique'
        folder.mkdir()
        (folder / 'a').write_bytes(b'a')
        (folder / 'b').write_bytes(b'bb')
        self.assertEqual(scan(folder)['hashed_files'], 0)

    def test_invalid_directory(self):
        from scanner import scan
        with self.assertRaises(ValueError):
            scan(Path(self.temp.name) / 'missing')

class HTTPTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.server = app.create_server(Path(self.temp.name) / 'http.sqlite3')
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.temp.cleanup()

    def test_home_and_state(self):
        with urlopen(self.url) as response:
            self.assertIn(b'<!doctype html>', response.read())
            self.assertIn("frame-ancestors 'none'", response.headers['Content-Security-Policy'])
        with urlopen(self.url + '/api/state') as response:
            self.assertTrue(json.load(response)['token'])

    def test_external_origin_rejected(self):
        request = Request(self.url + '/api/state', headers={'Origin': 'https://example.com'})
        with self.assertRaises(HTTPError) as error:
            urlopen(request)
        self.assertEqual(error.exception.code, 403)

    def test_mutation_requires_token(self):
        request = Request(self.url + '/api/action', data=b'{}', headers={'Content-Type': 'application/json'})
        with self.assertRaises(HTTPError) as error:
            urlopen(request)
        self.assertEqual(error.exception.code, 403)

    def test_malformed_json_returns_400(self):
        with urlopen(self.url + '/api/state') as response:
            token = json.load(response)['token']
        request = Request(self.url + '/api/action', data=b'{bad', headers={'Content-Type': 'application/json', 'X-App-Token': token})
        with self.assertRaises(HTTPError) as error:
            urlopen(request)
        self.assertEqual(error.exception.code, 400)
if __name__ == '__main__':
    unittest.main()
