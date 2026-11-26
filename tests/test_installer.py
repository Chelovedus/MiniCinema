"""Installer integration tests: mocked downloads/APT/DNF/Zypper, real Python & shortcut code."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]

@unittest.skipIf(os.getuid()==0, 'run installer tests as an unprivileged user')
class InstallerTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='mc-installer-test-')
        self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name)
        self.home=self.base/'home'; self.home.mkdir()
        self.bin=self.base/'bin'; self.bin.mkdir()
        self.fixture=self.base/'fixture'; self.fixture.mkdir()
        self.env=os.environ.copy()
        self.env.update(HOME=str(self.home), XDG_DATA_HOME=str(self.home/'.local/share'),
                        XDG_CONFIG_HOME=str(self.home/'.config'), XDG_CACHE_HOME=str(self.home/'.cache'),
                        PATH=str(self.bin)+':'+os.environ['PATH'], FIXTURE=str(self.fixture),
                        APT_TRACE=str(self.base/'apt.log'))
        self.env.pop('DISPLAY',None)
        self.env.pop('WAYLAND_DISPLAY',None)
        self.write_exe('mpv','#!/bin/sh\nexit 0\n')
        self.write_exe('apt-get','#!/bin/sh\nexit 99\n') # must never call actual APT
        self.write_exe('sudo','#!/bin/sh\nprintf "%s\\n" "$*" >> "$APT_TRACE"\nexit 0\n')
        self.write_exe('dpkg-query','#!/bin/sh\nexit 1\n') # all mocked packages missing
        self.write_exe('xdg-user-dir','#!/bin/sh\nprintf "%s/Desktop\\n" "$HOME"\n')
        self.write_exe('curl', '''#!/bin/sh
set -eu
url= out=
while [ "$#" -gt 0 ]; do
 case "$1" in
   https://*) url="$1" ;;
   -o) shift; out="$1" ;;
 esac
 shift
done
case "$url" in
 */yt-dlp|*/SHA2-256SUMS|*/minicinema.py) cp "$FIXTURE/${url##*/}" "$out" ;;
 *) echo "Unexpected test URL" >&2; exit 99 ;;
esac
''')
        ytdlp=self.fixture/'yt-dlp'; ytdlp.write_text('#!/bin/sh\necho 2026.11.23\n'); ytdlp.chmod(0o755)
        (self.fixture/'SHA2-256SUMS').write_text(hashlib.sha256(ytdlp.read_bytes()).hexdigest()+'  yt-dlp\n')
        shutil.copy2(ROOT/'minicinema.py',self.fixture/'minicinema.py')

    def write_exe(self,name,body):
        p=self.bin/name; p.write_text(body); p.chmod(0o755)

    def invoke(self,script=None,*args,success=True):
        proc=subprocess.run(['bash',str(script or ROOT/'install.sh'),'--no-launch','--shortcut=antix',*args],env=self.env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=30)
        if success: self.assertEqual(proc.returncode,0,proc.stdout)
        else: self.assertNotEqual(proc.returncode,0,proc.stdout)
        return proc.stdout

    def test_fresh_install_with_mocked_apt_and_shortcuts(self):
        self.invoke()
        app=self.home/'.local/share/minicinema-app/minicinema.py'
        self.assertEqual(app.read_bytes(),(ROOT/'minicinema.py').read_bytes())
        self.assertTrue(os.access(self.home/'.local/bin/yt-dlp-cinema',os.X_OK))
        self.assertTrue(os.access(self.home/'Desktop/Кинотеатр',os.X_OK))
        self.assertTrue((self.home/'.local/share/applications/io.github.Chelovedus.MiniCinema.desktop').is_file())
        self.assertTrue((self.home/'.local/share/minicinema/minicinema-icon.png').is_file())
        trace=(self.base/'apt.log').read_text(); self.assertIn('apt-get update',trace); self.assertIn('python3-tk',trace); self.assertNotIn('upgrade',trace)

    def mock_rpm_manager(self, manager, full_ffmpeg=False):
        self.write_exe(manager, '#!/bin/sh\nexit 99\n')  # never execute real manager
        self.write_exe('rpm', '#!/bin/sh\n' + (
            'if [ "${*}" = "-q ffmpeg" ] || [ "${*}" = "-q --whatprovides ffmpeg" ]; then exit 0; fi\n' if full_ffmpeg else '') + 'exit 1\n')

    def test_fedora_dnf_packages(self):
        self.mock_rpm_manager('dnf')
        self.invoke()
        trace=(self.base/'apt.log').read_text()
        self.assertIn('dnf install -y',trace)
        for pkg in ['python3-tkinter','python3-pillow-tk','ffmpeg-free','dejavu-sans-fonts']:
            self.assertIn(pkg,trace)
        self.assertNotIn('apt-get',trace)
        self.assertNotIn('swap',trace)
        self.assertNotIn('upgrade',trace)

    def test_dnf_keeps_full_ffmpeg(self):
        self.mock_rpm_manager('dnf',full_ffmpeg=True)
        self.invoke()
        trace=(self.base/'apt.log').read_text()
        self.assertNotIn('ffmpeg-free',trace)
        self.assertNotIn('swap',trace)

    def test_dnf5_fallback(self):
        self.mock_rpm_manager('dnf5')
        self.invoke()
        self.assertIn('dnf5 install -y',(self.base/'apt.log').read_text())

    def test_zypper_python_version(self):
        import sys
        self.mock_rpm_manager('zypper')
        self.invoke()
        suffix=f'{sys.version_info.major}{sys.version_info.minor}'
        trace=(self.base/'apt.log').read_text()
        self.assertIn('zypper --non-interactive install',trace)
        self.assertIn(f'python{suffix}-tk',trace)
        self.assertIn(f'python{suffix}-Pillow-tk',trace)
        self.assertIn('ffmpeg',trace)
        self.assertNotIn('apt-get',trace)
        self.assertNotIn('addrepo',trace)
        self.assertNotIn('dup',trace)

    def test_remote_update_uses_remote_source_and_preserves_data(self):
        legacy=self.home/'minicinema.py'; legacy.write_bytes((ROOT/'minicinema.py').read_bytes()+b'\n# OLD VERSION MARKER\n')
        desk=self.home/'Desktop'; desk.mkdir(); shortcut=desk/'Кинотеатр'; shortcut.write_text('#!/bin/sh\nexec python3 "$HOME/minicinema.py"\n')
        data=self.home/'.local/share/minicinema'; data.mkdir(parents=True); (data/'history.json').write_text('[]')
        lib=self.home/'Videos/MiniCinema'; lib.mkdir(parents=True); (lib/'test.mp4').write_bytes(b'test')
        remote=self.home/'minicinema-install.sh'; shutil.copy2(ROOT/'install.sh',remote)
        self.invoke(remote,'--skip-deps')
        self.assertEqual(legacy.read_bytes(),(ROOT/'minicinema.py').read_bytes())
        self.assertIn(b'OLD VERSION MARKER',(self.home/'.local/share/minicinema-app/previous.py').read_bytes())
        self.assertEqual((data/'history.json').read_text(),'[]'); self.assertTrue((lib/'test.mp4').exists())
        self.assertIn('exec python3',shortcut.read_text())

    def test_bad_checksum_is_rejected(self):
        (self.fixture/'SHA2-256SUMS').write_text('0'*64+'  yt-dlp\n')
        self.invoke(None,'--skip-deps',success=False)
        self.assertFalse((self.home/'.local/bin/yt-dlp-cinema').exists())
        self.assertFalse((self.home/'.local/share/minicinema-app/minicinema.py').exists())

if __name__=='__main__': unittest.main()
