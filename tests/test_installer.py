import io
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'installer'))
from core import unpack, find_games


def archive(name, data=b'test'):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as z:
        z.writestr(name, data)
    return stream.getvalue()


class InstallerTests(unittest.TestCase):
    def test_traversal(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ('../outside', '/absolute', 'C:/file', '..\\outside'):
                with self.assertRaises(ValueError):
                    unpack(archive(name), folder)

    def test_existing_file_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'plugin.dll'
            path.write_bytes(b'old')
            with self.assertRaises(FileExistsError):
                unpack(archive('plugin.dll'), folder)
            self.assertEqual(path.read_bytes(), b'old')

    def test_allowlist(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                unpack(archive('unexpected.exe'), folder, lambda n: n == 'plugin.dll')

    def test_steam_discovery(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            game = root / 'steamapps/common/ASS'
            game.mkdir(parents=True)
            (game / 'GameAssembly.dll').touch()
            (game / 'ASS.exe').touch()
            (game / 'ASS_Data').mkdir()
            (root / 'steamapps/appmanifest_1.acf').write_text('"name" "Airport Security Sucks!"\n"installdir" "ASS"')
            self.assertEqual(find_games([root]), [game])


if __name__ == '__main__':
    unittest.main()
