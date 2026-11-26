"""Offline tests: no network, account, or private media required."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch

import minicinema as mc


class MiniCinemaTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.lib = self.base / 'library'
        self.data = self.base / 'data'
        self.covers = self.data / 'covers'
        for p in (self.lib, self.data, self.covers):
            p.mkdir(exist_ok=True)
        patches = patch.multiple(mc, LIB=self.lib, DATA=self.data, COVERS=self.covers,
                                 HISTORY=self.data / 'history.json')
        patches.start()
        self.addCleanup(patches.stop)
        self.item = {'id': 'a' * 32, 'title': 'Demo film', 'duration': 5400,
                     'author': 'Demo channel', 'url': 'https://rutube.ru/video/' + 'a' * 32 + '/'}

    def test_default_quality_and_format(self):
        self.assertEqual(mc.DEFAULT_QUALITY, '480')
        self.assertEqual(mc.format_rule('480'), 'best[height<=480][vcodec^=avc1]')

    def test_search_normalization_and_duration_filter(self):
        def result(i, duration):
            return {'id': i * 32, 'title': 'Demo ' + i, 'duration': duration,
                    'author': {'name': 'Test'}}
        with patch.object(mc, 'request_json', return_value={'results': [result('a', 5400), result('b', 45), result('a', 5400)], 'next': None}):
            items, more = mc.search('Demo', 1)
        self.assertEqual(len(items), 2)
        self.assertFalse(more)
        self.assertEqual(len(mc.filtered(items, 'Фильмы (от 60 мин)')), 1)

    def test_distinct_quality_variants_and_metadata(self):
        files = []
        for quality in ('480', '720'):
            path = self.lib / (mc.download_stem(self.item, quality) + '.mp4')
            path.write_bytes(b'demo')
            mc.save_local_meta(path, {'title': 'Demo film', 'quality': quality, 'duration': 73})
            files.append(path)
            self.assertEqual(mc.existing_variant(self.item, quality), path)
            self.assertEqual(mc.local_item(path)['quality'], quality)
        self.assertNotEqual(*files)
        self.assertIsNone(mc.existing_variant(self.item, '360'))
        self.assertEqual(mc.local_item(files[0])['title'], 'Demo film')

    def test_library_boundary_and_legacy_name(self):
        outside = self.base / 'outside.mp4'
        outside.write_bytes(b'demo')
        self.assertFalse(mc.in_library(outside))
        legacy = self.lib / ('Demo film [' + 'a' * 32 + '].mp4')
        legacy.write_bytes(b'demo')
        self.assertTrue(mc.in_library(legacy))
        self.assertEqual(mc.local_item(legacy)['remote_id'], 'a' * 32)
        self.assertEqual(mc.local_item(legacy)['title'], 'Demo film')

    def test_escape_helper_and_error_message(self):
        lua = mc.mpv_helper().read_text(encoding='utf-8')
        self.assertIn("mp.add_forced_key_binding('ESC'", lua)
        self.assertIn("mp.command('quit-watch-later')", lua)
        self.assertIn('видеопотока', mc.playback_error(['No video formats found!'], 1))

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe') and mc.Image is not None,
                         'FFmpeg, ffprobe and Pillow are optional for this test')
    def test_real_local_video_and_offline_thumbnail(self):
        path = self.lib / ('Demo [' + 'a'*32 + '] [480p].mp4')
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-f', 'lavfi',
                        '-i', 'color=c=blue:s=320x240:r=10:d=2', '-c:v', 'mpeg4',
                        '-threads', '1', str(path)], check=True, timeout=20)
        first, img = mc.enrich_local(mc.local_item(path))
        self.assertEqual(first['height'], 240)
        self.assertIsNotNone(img)
        self.assertTrue(mc.local_cover_path(path).is_file())
        with patch.object(mc, 'frame_preview', side_effect=AssertionError('should use cached cover')):
            second, img2 = mc.enrich_local(mc.local_item(path))
        self.assertEqual(second['width'], 320)
        self.assertIsNotNone(img2)

    @unittest.skipUnless(os.environ.get('DISPLAY'), 'requires an X11 display or Xvfb')
    def test_gui_small_screen_and_delete_variant(self):
        root = tk.Tk()
        self.addCleanup(root.destroy)
        with patch.object(mc, 'remote_preview', return_value=None), patch.object(mc.App, 'load_local_preview'):
            app = mc.App(root)
            root.geometry('990x520+0+0')
            root.update()
            self.assertEqual(app.quality.get(), '480')
            for button in (app.play_btn, app.dl_btn):
                self.assertTrue(button.winfo_ismapped())
                self.assertLessEqual(button.winfo_rooty() + button.winfo_height(), root.winfo_rooty() + root.winfo_height())
            paths = []
            for quality in ('480', '720'):
                path = self.lib / (mc.download_stem(self.item, quality) + '.mp4')
                path.write_bytes(b'demo')
                mc.save_local_meta(path, {'quality': quality})
                paths.append(path)
            app.show_library()
            root.update()
            self.assertEqual(len(app.rows), 2)
            self.assertTrue(app.delete_btn.winfo_ismapped())
            target = Path(app.chosen()['url'])
            other = next(p for p in paths if p != target)
            with patch.object(mc.messagebox, 'askyesno', return_value=True):
                app.delete_selected()
            self.assertFalse(target.exists())
            self.assertTrue(other.exists())
            self.assertEqual(len(app.rows), 1)
            # Prevent pending periodic callbacks from surviving this test.
            for task in root.tk.splitlist(root.tk.call('after', 'info')):
                root.after_cancel(task)


if __name__ == '__main__':
    unittest.main()
