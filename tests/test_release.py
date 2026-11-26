"""Offline regression tests for the public release (no external services)."""
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import minicinema as mc


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        self.data = self.home / '.local/share/minicinema'
        self.lib = self.home / 'Videos/MiniCinema'
        self.covers = self.data / 'covers'
        for p in (self.lib, self.data, self.covers):
            p.mkdir(parents=True, exist_ok=True)
        p = patch.multiple(mc, HOME=self.home, LIB=self.lib, DATA=self.data,
                           COVERS=self.covers, HISTORY=self.data/'history.json',
                           LOG=self.data/'mpv.log', APP_LOG=self.data/'app.log',
                           DOWNLOAD_LOG=self.data/'download.log')
        p.start(); self.addCleanup(p.stop)
        p = patch.dict(os.environ, {'XDG_DATA_HOME':str(self.home/'.local/share'), 'XDG_CONFIG_HOME':str(self.home/'.config'), 'XDG_STATE_HOME':str(self.home/'.local/state')})
        p.start(); self.addCleanup(p.stop)

    def test_modern_quality_rules(self):
        for q in mc.QUALITIES:
            self.assertIn('height<='+q, mc.format_rule(q, 'modern'))
            self.assertIn('bestaudio', mc.format_rule(q, 'modern'))
        with patch.object(mc.platform, 'machine', return_value='i686'):
            self.assertEqual(mc.default_video_mode(), 'legacy')
        self.assertIn('--hwdec=auto-safe', mc.video_output_args('modern'))
        self.assertEqual(mc.DEFAULT_QUALITY, '480')

    def test_single_instance_and_release(self):
        a = mc.acquire_instance(); self.assertIsNotNone(a)
        try:
            self.assertIsNone(mc.acquire_instance())
            self.assertTrue((self.data/'activate.request').exists())
        finally:
            a.close()
        b = mc.acquire_instance(); self.assertIsNotNone(b); b.close()

    def test_shortcut_modes_preserve_unmanaged_file(self):
        desk = self.home/'Desktop'; desk.mkdir()
        app = self.home/'minicinema.py'; app.write_text('# test')
        old = desk/'Кинотеатр'; old.write_text('unrelated file')
        result=mc.install_shortcut('antix',app_path=app,desktop=desk)
        self.assertFalse(result['created']); self.assertEqual(old.read_text(),'unrelated file')
        self.assertTrue(result['icon'].is_file()); self.assertTrue(result['menu'].is_file())
        result=mc.install_shortcut('desktop',app_path=app,desktop=desk)
        self.assertTrue(result['created']); self.assertIn('Terminal=false',result['desktop'].read_text())
        result=mc.install_shortcut('rox',app_path=app,desktop=desk)
        self.assertTrue((result['desktop']/'.DirIcon').is_file())
        self.assertTrue(os.access(result['desktop']/'AppRun',os.X_OK))

    def populate(self):
        for name in ('a.mp4','a.mp4.minicinema.jpg','a.mp4.minicinema.json','b.mp4.part','b.mp4.part-Frag32.part','b.mp4.ytdl','keep.txt'):
            (self.lib/name).write_text('test')
        (self.lib/'.minicinema-downloads').mkdir()
        (self.lib/'.minicinema-downloads'/'audio.m4a').write_text('test')
        for name in ('history.json','settings.json','app.log','mpv.log','download.log','instance.lock','minicinema-icon.png','launch-minicinema'):
            (self.data/name).write_text('test')
        for name in ('covers','cache','watch_later'):
            d=self.data/name; d.mkdir(exist_ok=True); (d/'test').write_text('test')
        (self.home/'outside.mp4').write_text('do not remove')
        (self.lib/'outside.mp4').symlink_to(self.home/'outside.mp4')

    def test_cache_cleanup(self):
        self.populate(); _, errors=mc.cleanup_data('cache'); self.assertFalse(errors)
        for name in ('a.mp4','a.mp4.minicinema.json','keep.txt'): self.assertTrue((self.lib/name).exists())
        for name in ('b.mp4.part','b.mp4.part-Frag32.part','b.mp4.ytdl','.minicinema-downloads'): self.assertFalse((self.lib/name).exists())
        for name in ('history.json','settings.json','app.log','watch_later'): self.assertTrue((self.data/name).exists())
        for name in ('covers','cache'): self.assertFalse((self.data/name).exists())

    def test_delete_videos_does_not_delete_history(self):
        self.populate(); _, errors=mc.cleanup_data('videos'); self.assertFalse(errors)
        self.assertFalse((self.lib/'a.mp4').exists()); self.assertFalse((self.lib/'b.mp4.part').exists())
        self.assertTrue((self.data/'history.json').exists()); self.assertTrue((self.data/'watch_later').exists())
        self.assertTrue((self.home/'outside.mp4').exists()); self.assertTrue((self.lib/'keep.txt').exists())

    def test_history_cleanup(self):
        self.populate(); _, errors=mc.cleanup_data('history'); self.assertFalse(errors)
        self.assertFalse((self.data/'history.json').exists()); self.assertFalse((self.data/'watch_later').exists())
        self.assertTrue((self.lib/'a.mp4').exists()); self.assertTrue((self.data/'settings.json').exists())

    def test_reset_preserves_installed_assets_and_unrelated_files(self):
        self.populate(); _, errors=mc.cleanup_data('reset'); self.assertFalse(errors)
        self.assertEqual({p.name for p in self.data.iterdir()},{'instance.lock','minicinema-icon.png','launch-minicinema'})
        self.assertFalse((self.lib/'a.mp4').exists()); self.assertTrue((self.home/'outside.mp4').exists())
        self.assertTrue((self.lib/'keep.txt').exists())

    def test_home_thumbnail_fallback_and_disk_cache(self):
        if mc.Image is None: self.skipTest('Pillow unavailable')
        v=dict(mc.SEEDS[0])
        blob=io.BytesIO(); mc.Image.new('RGB',(320,180),'#437293').save(blob,format='PNG')
        with patch.object(mc,'lookup_thumbnail',return_value='https://example.invalid/preview.png'), patch.object(mc,'fetch_preview',return_value=mc.image_from_bytes(blob.getvalue())) as fetch:
            first=mc.remote_preview(v)
            self.assertIsNotNone(first); self.assertEqual(fetch.call_count,1)
        with patch.object(mc,'lookup_thumbnail',side_effect=AssertionError('unexpected network lookup')):
            self.assertIsNotNone(mc.remote_preview(v))

if __name__=='__main__': unittest.main()
