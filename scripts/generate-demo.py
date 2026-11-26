#!/usr/bin/env python3
"""Generate public UI screenshots offline using an isolated temporary HOME.
Run with Xvfb + a window manager (see docs/adding-videos.md). No real media.
"""
import os
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PIL import Image, ImageDraw, ImageFont, ImageGrab


def preview(v):
    palette = [('#152d4a', '#378d92'), ('#282943', '#9f6c9a'), ('#1c3147', '#d6a35d')]
    idx = int(v.get('id', 'a')[0], 16) % len(palette) if v.get('id', 'a')[0] in 'abcdef0123456789' else 0
    bg, fg = palette[idx]
    img = Image.new('RGB', (256, 120), bg)
    d = ImageDraw.Draw(img)
    d.ellipse((173, 12, 211, 50), fill='#e6bf7b')
    d.polygon([(0, 92), (51, 31), (108, 91), (151, 44), (256, 109), (256, 120), (0, 120)], fill=fg)
    d.polygon([(0, 109), (84, 72), (166, 106), (228, 74), (256, 92), (256, 120), (0, 120)], fill='#263b52')
    return img


def item(i, title, duration):
    return {'id': i*32, 'title': title, 'author': 'Тестовый канал', 'duration': duration, 'url': 'https://example.invalid/video/' + i*32, 'thumbnail': ''}


def settle(root, seconds=.6):
    end = time.monotonic()+seconds
    while time.monotonic()<end:
        root.update()
        time.sleep(.025)


def save(root, name):
    settle(root)
    # Full virtual screen shows the actual decorated application window.
    im = ImageGrab.grab(xdisplay=os.environ['DISPLAY']).convert('RGB')
    im.save(ROOT/'assets/demo'/name, format='GIF')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(prefix='minicinema-demo-') as tmp:
        os.environ['HOME'] = tmp
        os.environ['XDG_DATA_HOME'] = str(Path(tmp)/'.local/share')
        os.environ['XDG_CONFIG_HOME'] = str(Path(tmp)/'.config')
        os.environ['XDG_CACHE_HOME'] = str(Path(tmp)/'.cache')
        import tkinter as tk
        import minicinema as mc
        for p in (mc.DATA, mc.LIB, mc.COVERS): p.mkdir(parents=True, exist_ok=True)
        seeds = [item('a','Большое путешествие (демо)',5274), item('b','Ночь над городом (демо)',6397)]
        results = [item('a','Большое путешествие (демо)',5274),item('b','Путешествие на север (демо)',6010),item('c','Путешествие к морю (демо)',5640), item('d','Горные маршруты (демо)',5400),item('e','Планета с высоты (демо)',4200)]
        with patch.object(mc,'SEEDS',seeds), patch.object(mc,'remote_preview',side_effect=preview), patch.object(mc,'search',return_value=(results,True)), patch.object(mc,'load_video_mode',return_value='legacy'):
            root = tk.Tk(); app=mc.App(root)
            save(root,'01-home.gif')
            app.query.set('Путешествие'); app.start_search(); settle(root)
            save(root,'02-search.gif')
            for q,w,h in [('480',854,480),('720',1280,720)]:
                path=mc.LIB/(mc.download_stem(seeds[0],q)+'.mp4')
                path.write_bytes(b'dummy for screenshot only')
                mc.save_local_meta(path, {'title':'Большое путешествие (демо)','duration':5274,'quality':q,'width':w,'height':h,'codec':'h264','source_author':'Тестовый канал'})
                preview(seeds[0]).save(mc.local_cover_path(path))
            with patch.object(mc,'probe_local',return_value={'width':854,'height':480,'codec':'h264','duration':5274}):
                app.show_library(); settle(root)
                save(root,'04-library.gif')
            app.home(); settle(root)
            app.project_menu.post(root.winfo_rootx()+175, root.winfo_rooty()+45)
            save(root,'05-menu.gif')
            app.project_menu.unpost()
            for task in root.tk.splitlist(root.tk.call('after','info')): root.after_cancel(task)
            root.destroy()
