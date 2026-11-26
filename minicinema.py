#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Project: https://github.com/Chelovedus/MiniCinema
# MIT License
#
# Copyright (c) 2026 Chelovedus
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

# MiniCinema 0.6.3 — лёгкий кинотеатр для старых и современных Linux ПК.
# Python standard library + Tk; Pillow optional. No API key required.
import io
import argparse
import base64
import fcntl
import webbrowser
import hashlib
import tempfile
from collections import deque
import logging
from logging.handlers import RotatingFileHandler
import platform
import shlex
import json
import os
from pathlib import Path
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

HOME = Path.home()
DATA = HOME / '.local/share/minicinema'
LIB = HOME / 'Videos/MiniCinema'
HISTORY = DATA / 'history.json'
LOG = DATA / 'mpv.log'
DOWNLOAD_LOG = DATA / 'download.log'
APP_LOG = DATA / 'app.log'
COVERS = DATA / 'covers'
LIB_LOCK = threading.RLock()
VERSION = '0.6.3'
REPOSITORY_URL = 'https://github.com/Chelovedus/MiniCinema'
DEFAULT_QUALITY = '480'
QUALITIES = ('360', '480', '720', '1080', '1440', '2160')
VIDEO_MODES = ('legacy', 'modern')
ICON_PNG_B64 = (
    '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'
)
PLAY_MARKER = 'MINICINEMA_PLAYBACK_STARTED'
logger = logging.getLogger('minicinema')
player_log = logging.getLogger('minicinema.mpv')
download_log = logging.getLogger('minicinema.download')
API = 'https://rutube.ru/api/search/video/'
CHANNEL_NAMES = {'25963146': 'Мосфильм', '12056': 'Союзмультфильм'}
VIDEO_EXTS = {'.mp4', '.mkv', '.avi', '.mov', '.m4v', '.webm', '.ts', '.mpg', '.mpeg'}
SEEDS = [
    {'id': 'de108b940b59e5e9d361077328ca9201', 'title': 'Иван Васильевич меняет профессию (1973)', 'duration': 5274, 'author_id': '25963146', 'author': 'Мосфильм', 'url': 'https://rutube.ru/video/de108b940b59e5e9d361077328ca9201/'},
    {'id': '779300d33a00c2cdce1c7a7d07c4206b', 'title': 'Твоё имя (2016)', 'duration': 6397, 'author_id': '', 'author': 'Анимач — аниме онлайн', 'url': 'https://rutube.ru/video/779300d33a00c2cdce1c7a7d07c4206b/'},
]
try:
    from PIL import Image, ImageTk
except ImportError:
    Image = ImageTk = None


# One append-only, rotating application log + separate child process logs.
# Log meaningful actions, not keystrokes, environment dumps or API keys.
def setup_logging():
    logger.setLevel(logging.DEBUG)
    logger.propagate = False
    fmt = logging.Formatter('%(asctime)s %(levelname)-7s [%(name)s] %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
    for log, path in ((logger, APP_LOG), (player_log, LOG), (download_log, DOWNLOAD_LOG)):
        if not log.handlers:
            h = RotatingFileHandler(path, maxBytes=2 * 1024 * 1024, backupCount=3, encoding='utf-8', errors='replace')
            h.setFormatter(fmt)
            log.addHandler(h)
        log.setLevel(logging.DEBUG)
    if not any(type(h) is logging.StreamHandler for h in logger.handlers):
        h = logging.StreamHandler(sys.stdout)
        h.setLevel(logging.DEBUG)
        h.setFormatter(fmt)
        logger.addHandler(h)
    logger.info('========== MiniCinema %s | запуск | PID=%d ==========', VERSION, os.getpid())
    logger.info('Python=%s; архитектура=%s; DISPLAY=%r; рабочая папка=%s', platform.python_version(), platform.machine(), os.environ.get('DISPLAY'), Path.cwd())
    logger.info('MPV=%s; yt-dlp=%s; Pillow=%s; каталог=%s; журнал=%s', shutil.which('mpv'), ytdlp(), Image is not None, LIB, APP_LOG)


def describe_item(v):
    if not v:
        return 'ничего не выбрано'
    return f"название={v.get('title')!r}; автор={v.get('author')!r}; id={v.get('id')}; источник={v.get('url')}; длительность={v.get('duration')}"


def playback_error(lines, code):
    joined = '\n'.join(lines).lower()
    if 'no video formats found' in joined:
        return ('Источник не отдал ни одного доступного видеопотока. '
                'Это может быть удалённый ролик, ограничение доступа или ошибка yt-dlp. '
                'Попробуй другой результат или фильм на главной.')
    if 'requested format is not available' in joined or 'no matching formats' in joined:
        return ('У источника нет подходящего формата с выбранным ограничением качества. '
                'Попробуй другой источник или другое качество.')
    if 'cannot open display' in joined or 'failed to open a display' in joined or 'error opening/initializing the selected video_out' in joined:
        return 'Не удалось открыть экран / видеовывод. Проверь DISPLAY=:0 и настройки MPV.'
    if 'timed out' in joined or 'connection refused' in joined or 'temporary failure in name resolution' in joined:
        return 'Сетевой запрос не удался. Проверь подключение и попробуй снова.'
    return f'Не удалось запустить или воспроизвести видео (код выхода MPV: {code}).'


def child_output(proc, childlog, event_queue, kind):
    # Read both stdout and stderr continuously in a worker so Tk never blocks.
    # Keep useful diagnostic lines; rate-limit repetitive playback/progress status.
    tail = deque(maxlen=40)
    important = deque(maxlen=20)
    last_progress = 0.0
    cache_empty = False
    started = False
    code = None
    begin = time.monotonic()
    try:
        for raw in proc.stdout:
            line = raw.strip()
            if not line:
                continue
            if PLAY_MARKER in line and kind == 'play' and not started:
                started = True
                event_queue.put(('play_started', proc))
            is_progress = (re.match(r'^(?:(?:\(Paused\)|\(\.\.\.\))\s+)?(?:AV:|A:|V:|Cache:)', line) is not None if kind == 'play' else line.startswith('[download]') and '%' in line)
            if kind == 'play' and is_progress:
                match = re.search(r'\bCache:\s*(\d+(?:\.\d+)?)s', line)
                if match:
                    seconds = float(match.group(1))
                    if seconds <= 0.1 and not cache_empty:
                        cache_empty = True
                        childlog.info('Буфер исчерпан (в том числе возможно после перемотки): %s', line)
                    elif seconds >= 1.0 and cache_empty:
                        cache_empty = False
                        childlog.info('Буфер снова наполняется: %s', line)
            if is_progress:
                if time.monotonic() - last_progress < (15 if kind == 'play' else 1):
                    continue
                last_progress = time.monotonic()
                if kind == 'download':
                    event_queue.put(('progress', proc, line[:200]))
            tail.append(line)
            if re.search(r'error|fail|no video formats|not available|timed out|denied', line, re.I):
                important.append(line)
                childlog.warning('%s', line)
            else:
                childlog.info('%s', line)
    except Exception:
        childlog.exception('Ошибка чтения вывода процесса PID=%s', proc.pid)
    finally:
        if proc.stdout:
            proc.stdout.close()
        code = proc.wait()
        childlog.info('Процесс завершён: PID=%s код=%s время=%.2f с', proc.pid, code, time.monotonic() - begin)
        # Preserve the first reason even if follow-up lines overflow the tail.
        event_queue.put((kind + '_done', proc, code, started, list(important) + list(tail)))


def ytdlp():
    custom = HOME / '.local/bin/yt-dlp-cinema'
    return str(custom) if custom.is_file() and os.access(custom, os.X_OK) else shutil.which('yt-dlp')


def format_rule(quality, mode='legacy'):
    quality = str(quality)
    if quality not in QUALITIES or mode not in VIDEO_MODES:
        raise ValueError('Некорректное качество или видеорежим')
    cap = f'[height<={quality}]'
    if mode == 'legacy':
        # Keep the verified H.264 combined stream selection on old netbooks.
        return f'best{cap}[vcodec^=avc1]'
    # Modern sources may offer 1080p/4K as separate video and audio tracks,
    # and high resolutions are often available only as VP9/HEVC/AV1.
    return f'bestvideo*{cap}+bestaudio/best{cap}'


def default_video_mode():
    machine = platform.machine().lower()
    if re.fullmatch(r'i[3-6]86', machine) or machine == 'x86':
        return 'legacy'
    # Pineview may also be running a 64-bit OS.
    for path in Path('/sys/class/drm').glob('card*/device/device'):
        try:
            if path.read_text().strip().lower() in ('0xa001', '0xa011') and (path.parent / 'vendor').read_text().strip().lower() == '0x8086':
                return 'legacy'
        except OSError:
            continue
    return 'modern'


def load_video_mode():
    try:
        mode = json.loads((DATA / 'settings.json').read_text(encoding='utf-8')).get('video_mode')
        if mode in VIDEO_MODES:
            return mode
    except (OSError, ValueError, AttributeError):
        pass
    return default_video_mode()


def video_output_args(mode):
    if mode == 'legacy':
        return ['--vo=xv', '--hwdec=no']
    if mode == 'modern':
        return ['--vo=gpu,', '--hwdec=auto-safe']
    raise ValueError('Некорректный видеорежим')


def normalize(raw):
    if not isinstance(raw, dict):
        return None
    obj = raw.get('object') or raw
    if not isinstance(obj, dict):
        return None
    author = obj.get('author') or {}
    if not isinstance(author, dict):
        author = {}
    aid = str(author.get('id') or obj.get('channel_id') or '')
    name = str(author.get('name') or author.get('title') or obj.get('feed_name') or 'Канал не указан')
    vid = str(obj.get('id') or obj.get('video_id') or '')
    url = str(obj.get('video_url') or '')
    match = re.fullmatch(r'https://(?:www\.)?rutube\.ru/video/([a-fA-F0-9]{32})/?(?:\?.*)?', url)
    if match:
        vid = match.group(1)
    if not re.fullmatch(r'[a-fA-F0-9]{32}', vid):
        return None
    vid = vid.lower()
    title = str(obj.get('title') or obj.get('name') or '').strip()
    try:
        duration = int(obj.get('duration') or 0)
    except (TypeError, ValueError):
        duration = 0
    if not title or duration <= 0 or obj.get('is_live') or obj.get('is_paid'):
        return None
    seed = next((s for s in SEEDS if s['id'] == vid), None)
    if seed:
        aid = seed.get('author_id') or aid
        name = seed.get('author') or name
    return {'id': vid, 'title': title, 'duration': duration, 'author_id': aid,
            'author': CHANNEL_NAMES.get(aid, name),
            'url': f'https://rutube.ru/video/{vid}/',
            'thumbnail': str(obj.get('thumbnail_url') or obj.get('picture_url') or obj.get('poster_url') or '')}


def request_json(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'})
    logger.debug('HTTP GET %s', url)
    start = time.monotonic()
    with urllib.request.urlopen(req, timeout=20) as response:
        blob = response.read(8 * 1024 * 1024)
        logger.debug('HTTP %s: %d байт, %.2f с', response.status, len(blob), time.monotonic() - start)
        return json.loads(blob)


def search(query, page):
    data = request_json(API + '?' + urllib.parse.urlencode({'query': query, 'page': page, 'limit': 20}))
    seen, items = set(), []
    for raw in data.get('results', []):
        v = normalize(raw)
        if v and v['id'] not in seen:
            seen.add(v['id'])
            items.append(v)
    logger.info('Поиск: ответов=%d, валидных=%d, страница=%d', len(data.get('results', [])), len(items), page)
    return items, bool(data.get('next') or len(data.get('results', [])) >= 20)


def filtered(items, mode):
    mins = {'Фильмы (от 60 мин)': 60, 'Видео (от 15 мин)': 15, 'Все видео': 0}[mode]
    return [v for v in items if v.get('duration', 0) >= mins * 60]


def duration_text(seconds):
    if not seconds:
        return '—'
    hours, rem = divmod(seconds, 3600)
    mins, sec = divmod(rem, 60)
    return f'{hours}:{mins:02d}:{sec:02d}' if hours else f'{mins}:{sec:02d}'


def load_history():
    try:
        items = json.loads(HISTORY.read_text(encoding='utf-8'))
        return [v for v in items if isinstance(v, dict) and (v.get('local') or re.fullmatch(r'[a-f0-9]{32}', str(v.get('id', ''))))][:50]
    except FileNotFoundError:
        logger.info('История ещё не создана')
        return []
    except (OSError, ValueError, TypeError):
        logger.exception('Не удалось прочитать историю %s', HISTORY)
        return []


# Metadata and a small JPEG sit beside each downloaded file.  They survive
# restarts, work offline and are independent for every quality variant.
NAME_SUFFIX = re.compile(r'\s*\[([a-f0-9]{32})\](?:\s*\[(360|480|720|1080|1440|2160)p\])?$', re.I)


def metadata_path(path):
    return path.with_name(path.name + '.minicinema.json')


def local_cover_path(path):
    return path.with_name(path.name + '.minicinema.jpg')


def atomic_bytes(path, blob):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.mc-', delete=False) as f:
            tmp = Path(f.name)
            f.write(blob)
        tmp.replace(path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def in_library(path):
    try:
        return (path.is_file() and not path.is_symlink() and
                path.resolve().parent == LIB.resolve() and path.suffix.lower() in VIDEO_EXTS)
    except OSError:
        return False


def read_meta(path):
    try:
        obj = json.loads(metadata_path(path).read_text(encoding='utf-8'))
        return obj if isinstance(obj, dict) else {}
    except (OSError, ValueError):
        return {}


def save_local_meta(path, values):
    with LIB_LOCK:
        if not in_library(path):
            return
        meta = read_meta(path)
        meta.update(values)
        atomic_bytes(metadata_path(path), json.dumps(meta, ensure_ascii=False, indent=2).encode('utf-8'))


def local_item(path):
    path = Path(path).absolute()
    meta = read_meta(path) if in_library(path) else {}
    match = NAME_SUFFIX.search(path.stem)
    clean_title = path.stem[:match.start()].strip() if match else path.stem
    item = {'id': str(path), 'title': meta.get('title') or clean_title or path.stem,
            'author': 'На диске', 'duration': int(meta.get('duration') or 0),
            'local': True, 'url': str(path), 'thumbnail': meta.get('thumbnail') or '',
            'remote_id': meta.get('remote_id') or (match.group(1).lower() if match else ''),
            'quality': str(meta.get('quality') or (match.group(2) if match else '') or ''),
            'width': meta.get('width'), 'height': meta.get('height'), 'codec': meta.get('codec'),
            'source_author': meta.get('source_author') or ''}
    try:
        item['size'] = path.stat().st_size
    except OSError:
        item['size'] = 0
    return item


def quality_label(v):
    if v.get('quality'):
        return f"до {v['quality']}p"
    if v.get('height'):
        return f"{v['height']}p"
    return '—'


def size_label(size):
    return f'{size / 1024**3:.2f} ГБ' if size >= 1024**3 else f'{size / 1024**2:.1f} МБ'


def download_stem(v, quality):
    vid = str(v['id'])
    if not re.fullmatch(r'[a-f0-9]{32}', vid) or str(quality) not in QUALITIES:
        raise ValueError('Некорректный ID или качество загрузки')
    name = re.sub(r'[^\w .()\-]', '_', v['title']).strip(' .') or 'Фильм'
    name = name.encode('utf-8')[:110].decode('utf-8', 'ignore')
    return f'{name} [{vid}] [{quality}p]'


def existing_variant(v, quality):
    # The id and requested quality, not the mutable display title, identify a version.
    suffix = f"[{v['id']}] [{quality}p]"
    return next((p for p in LIB.iterdir() if in_library(p) and p.stem.endswith(suffix)), None)


def image_from_bytes(blob):
    with Image.open(io.BytesIO(blob)) as img:
        if img.width * img.height > 5000000:
            raise ValueError('Слишком большой размер изображения')
        img.thumbnail((210, 118))
        return img.convert('RGB')


def jpeg_bytes(img):
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=85)
    return buf.getvalue()


def https_thumbnail(value):
    if not isinstance(value, str):
        return ''
    value = value.strip()
    if value.startswith('//'):
        value = 'https:' + value
    elif value.startswith('http://'):
        value = 'https://' + value[7:]
    return value if value.startswith('https://') else ''


def lookup_thumbnail(vid):
    # Home entries have a video ID, but no thumbnail URL. Ask only for
    # metadata, not for video formats or playback URLs.
    if not re.fullmatch(r'[a-f0-9]{32}', vid):
        return ''
    logger.debug('Запрос адреса превью по ID=%s', vid)
    obj = request_json(f'https://rutube.ru/api/video/{vid}/?format=json')
    if not isinstance(obj, dict):
        return ''
    obj = obj.get('object') or obj
    if not isinstance(obj, dict):
        return ''
    for field in ('thumbnail_url', 'picture_url', 'poster_url'):
        thumb = https_thumbnail(obj.get(field))
        if thumb:
            return thumb
    return ''


def fetch_preview(thumb):
    req = urllib.request.Request(thumb, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=6) as response:
        blob = response.read(2 * 1024 * 1024 + 1)
    if len(blob) > 2 * 1024 * 1024:
        raise ValueError('Слишком большой файл превью')
    return image_from_bytes(blob)


def remote_preview(v):
    if Image is None:
        return None
    thumb = https_thumbnail(v.get('thumbnail'))
    vid = str(v.get('remote_id') or v.get('id') or '')
    valid_id = bool(re.fullmatch(r'[a-f0-9]{32}', vid))
    # Cache by video ID. A changing CDN URL must not cause a new download every time.
    key = vid if valid_id else hashlib.sha256(thumb.encode()).hexdigest()
    cache = COVERS / (key + '.jpg')
    try:
        img = image_from_bytes(cache.read_bytes())
        logger.debug('Превью из кеша id=%s', vid)
        return img
    except (OSError, ValueError):
        pass
    img = None
    if thumb:
        try:
            logger.debug('Загрузка превью id=%s', vid)
            img = fetch_preview(thumb)
        except (OSError, ValueError) as exc:
            if not valid_id or v.get('local'):
                raise
            logger.warning('Старый адрес превью не сработал id=%s: %s', vid, exc)
    # For local files preserve offline behavior: if no thumbnail or cache
    # exists, enrich_local can generate a frame without waiting for the API.
    if img is None and valid_id and not v.get('local'):
        fresh = lookup_thumbnail(vid)
        if fresh:
            logger.debug('Загрузка превью по данным API id=%s', vid)
            img = fetch_preview(fresh)
    if img is None:
        logger.debug('Превью недоступно id=%s', vid)
        return None
    try:
        atomic_bytes(cache, jpeg_bytes(img))
    except OSError:
        logger.exception('Не удалось сохранить кеш превью')
    logger.debug('Превью готово id=%s', vid)
    return img


def probe_local(path):
    exe = shutil.which('ffprobe')
    if not exe:
        return {}
    try:
        result = subprocess.run([exe, '-v', 'error', '-select_streams', 'v:0',
            '-show_entries', 'stream=width,height,codec_name:format=duration',
            '-of', 'json', str(path)], capture_output=True, timeout=12, check=True)
        obj = json.loads(result.stdout)
        stream = next(iter(obj.get('streams') or []), {})
        meta = {'width': stream.get('width'), 'height': stream.get('height'), 'codec': stream.get('codec_name')}
        try:
            meta['duration'] = max(0, int(float(obj.get('format', {}).get('duration') or 0)))
        except (ValueError, TypeError):
            pass
        logger.debug('Файл на диске: %s; %s', path, meta)
        return {k: v for k, v in meta.items() if v}
    except (OSError, subprocess.SubprocessError, ValueError):
        logger.warning('Не удалось прочитать параметры %s', path, exc_info=True)
        return {}


def frame_preview(path, duration):
    exe = shutil.which('ffmpeg')
    if not exe or Image is None:
        return None
    # Seek before decoding. Avoid reading/decoding the whole film on Atom.
    for sec in (min(10, max(0, int(duration or 0)//3)), 0):
        try:
            result = subprocess.run([exe, '-nostdin', '-v', 'error', '-ss', str(sec), '-threads', '1',
                '-i', str(path), '-map', '0:v:0', '-frames:v', '1', '-an', '-sn',
                '-vf', 'scale=210:118:force_original_aspect_ratio=decrease', '-threads', '1',
                '-c:v', 'mjpeg', '-f', 'image2pipe', 'pipe:1'], capture_output=True, timeout=18, check=True)
            if result.stdout:
                return image_from_bytes(result.stdout)
        except (OSError, subprocess.SubprocessError, ValueError):
            logger.debug('Не удалось получить кадр %s на %ss', path, sec)
    return None


def enrich_local(v):
    path = Path(v['url'])
    item = local_item(path)
    if not item.get('width') or not item.get('height') or not item.get('duration'):
        probed = probe_local(path)
        if probed:
            save_local_meta(path, probed)
            item.update(probed)
    if Image is None:
        return item, None
    try:
        img = image_from_bytes(local_cover_path(path).read_bytes()) if in_library(path) else None
    except (OSError, ValueError):
        img = None
    if img is None:
        try:
            img = remote_preview(item) if item.get('remote_id') else None
        except Exception as exc:
            logger.warning('Не удалось получить обложку: %s', exc)
        if img is None:
            img = frame_preview(path, item.get('duration'))
        if img is not None:
            with LIB_LOCK:
                if in_library(path):
                    atomic_bytes(local_cover_path(path), jpeg_bytes(img))
                    logger.info('Обложка сохранена: %s', local_cover_path(path))
    return item, img


# Cleanup is restricted to MiniCinema's own directories. Never follow a
# symlink to a different directory or delete the user's global mpv config.
CLEANUP_LABELS = {
    'cache': 'Удалить кэш',
    'videos': 'Удалить ВСЕ скачанные видео',
    'history': 'Удалить историю',
    'reset': 'Удалить все личные данные',
}
CLEANUP_TEXT = {
    'cache': ('Удалить временные файлы, незавершённые загрузки и кеш обложек?\n\n'
              'Готовые видео, история, позиции просмотра, настройки и журналы останутся. '
              'Незавершённые загрузки придётся начать заново.'),
    'videos': ('Удалить ВСЕ видео из папки «Мои фильмы», их обложки, метаданные и незавершённые загрузки?\n\n'
               'История просмотров и позиции сохранятся. Это действие нельзя отменить.'),
    'history': ('Удалить историю MiniCinema и сохранённые позиции просмотра?\n\n'
                'Скачанные видео, настройки, кеш и диагностические журналы останутся.'),
    'reset': ('Удалить все личные данные MiniCinema: видео, обложки, незавершённые загрузки, '
              'историю, позиции, настройки и журналы?\n\n'
              'Программа и ярлыки останутся. MiniCinema закроется после очистки. '
              'Следующий запуск будет как первый. Это действие нельзя отменить.'),
}


def resume_dir():
    return DATA / 'watch_later'


def migrate_resume(history):
    # Previous releases used the shared mpv directory. Copy matching entries
    # once; never remove or change another application's watch-later files.
    marker = DATA / 'resume-migrated'
    if marker.exists():
        return
    old = [HOME / '.config/mpv/watch_later', HOME / '.mpv/watch_later',
           Path(os.environ.get('XDG_CONFIG_HOME') or HOME / '.config') / 'mpv/watch_later',
           Path(os.environ.get('XDG_STATE_HOME') or HOME / '.local/state') / 'mpv/watch_later']
    if os.environ.get('MPV_HOME'):
        old.append(Path(os.environ['MPV_HOME']) / 'watch_later')
    target = resume_dir()
    for item in history:
        value = item.get('url')
        if not isinstance(value, str) or not value:
            continue
        if item.get('local'):
            value = os.path.abspath(value)
        elif not value.startswith(('https://', 'http://')):
            continue
        key = hashlib.md5(os.fsencode(value), usedforsecurity=False).hexdigest().upper()
        dest = target / key
        if dest.exists():
            continue
        for folder in reversed(old):
            source = folder / key
            try:
                if source.is_symlink() or not source.is_file() or source.stat().st_size > 65536:
                    continue
                atomic_bytes(dest, source.read_bytes())
                break
            except OSError:
                logger.warning('Не удалось перенести сохранённую позицию', exc_info=True)
    atomic_bytes(marker, b'1\n')


def child_environment():
    env = os.environ.copy()
    # Keep new MPV and yt-dlp caches inside this application, not global.
    env['XDG_CACHE_HOME'] = str(DATA / 'cache')
    return env


def close_log_files():
    # RotatingFileHandler would otherwise recreate a deleted log on next write.
    # Retain the console handler until the process exits.
    for log in (logger, player_log, download_log):
        for h in list(log.handlers):
            if isinstance(h, logging.FileHandler):
                log.removeHandler(h)
                h.close()


def cleanup_data(kind):
    if kind not in CLEANUP_LABELS:
        raise ValueError('Неизвестная операция очистки')
    removed, errors = [], []
    for root in (DATA, LIB):
        if root.is_symlink() or (root.exists() and not root.is_dir()):
            raise OSError(f'Очистка отменена: нестандартная папка {root}')

    def entries(root):
        try:
            return list(root.iterdir()) if root.exists() else []
        except OSError as exc:
            errors.append(f'{root}: {exc}')
            return []

    def remove(path, allow_dir=False):
        try:
            if path.is_symlink():
                # Unlink the reference, never its target.
                path.unlink()
            elif path.is_dir():
                if not allow_dir:
                    errors.append(f'Неожиданная папка: {path}')
                    return
                shutil.rmtree(path)
            else:
                path.unlink(missing_ok=True)
            removed.append(str(path))
        except OSError as exc:
            errors.append(f'{path}: {exc}')

    def is_partial(name):
        return (name.endswith(('.part', '.ytdl', '.tmp', '.temp')) or
                bool(re.search(r'\.part-Frag\d+(?:\..*)?$', name, re.I)) or
                bool(re.search(r'\.temp\.(?:mp4|mkv|webm|m4a|ts)$', name, re.I)) or
                name.startswith('.mc-'))

    with LIB_LOCK:
        if kind in ('cache', 'videos', 'reset'):
            # Include older flat .part and .ytdl files and newer staging dirs.
            for path in entries(LIB):
                name = path.name
                if name == '.minicinema-downloads':
                    remove(path, True)
                elif is_partial(name):
                    remove(path)
                elif name.endswith('.minicinema.jpg'):
                    remove(path)
                elif name.endswith('.minicinema.json'):
                    video = path.with_name(name[:-len('.minicinema.json')])
                    if kind != 'cache' or not in_library(video):
                        remove(path)
                elif kind in ('videos', 'reset') and path.suffix.lower() in VIDEO_EXTS:
                    if in_library(path):
                        remove(path)
        if kind == 'cache':
            for path in entries(DATA):
                if path.name in ('covers', 'cache', 'tmp', 'temp'):
                    remove(path, True)
                elif path.name.startswith('.mc-') or path.name.endswith('.tmp'):
                    remove(path)
        elif kind == 'history':
            for path in (HISTORY, HISTORY.with_suffix('.tmp'), resume_dir()):
                if path.exists() or path.is_symlink():
                    remove(path, path == resume_dir())
        elif kind == 'reset':
            # These are installed assets, not personal data. In particular,
            # deleting the active lock inode could allow a second instance.
            keep = {'instance.lock', 'minicinema-icon.png', 'launch-minicinema'}
            close_log_files()
            for path in entries(DATA):
                if path.name not in keep:
                    remove(path, True)
    return removed, errors


def mpv_helper():
    # Loaded for MiniCinema's player only, not installed into global mpv scripts.
    script = DATA / 'minicinema-controls.lua'
    content = """local mp = require 'mp'
local shown = false
mp.add_forced_key_binding('ESC', 'minicinema-back', function()
    mp.msg.info('MiniCinema: Esc -> quit-watch-later')
    mp.command('quit-watch-later')
end)
mp.register_event('start-file', function() shown = false end)
mp.register_event('playback-restart', function()
    if not shown then
        shown = true
        mp.osd_message('Esc — вернуться в каталог', 2.5)
    end
end)
""".encode('utf-8')
    if not script.exists() or script.read_bytes() != content:
        atomic_bytes(script, content)
    return script


def acquire_instance():
    DATA.mkdir(parents=True, exist_ok=True)
    handle = (DATA / 'instance.lock').open('a+', encoding='utf-8')
    try:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        handle.close()
        try:
            (DATA / 'activate.request').touch()
        except OSError:
            pass
        return None
    except BaseException:
        handle.close()
        raise
    try:
        handle.seek(0)
        handle.truncate()
        handle.write(str(os.getpid()) + '\n')
        handle.flush()
    except BaseException:
        handle.close()
        raise
    return handle


def icon_file():
    path = DATA / 'minicinema-icon.png'
    blob = base64.b64decode(ICON_PNG_B64)
    if not path.exists() or path.read_bytes() != blob:
        atomic_bytes(path, blob)
    return path


def desktop_directory():
    # The known antiX installation uses ~/Desktop. Honor XDG on other systems.
    exe = shutil.which('xdg-user-dir')
    if exe:
        try:
            out = subprocess.check_output([exe, 'DESKTOP'], text=True, timeout=3).strip()
            p = Path(out)
            if p.is_absolute() and p != HOME:
                return p
        except (OSError, subprocess.SubprocessError):
            pass
    return HOME / 'Desktop'


def desktop_quote(value):
    # Exec strings follow the Desktop Entry spec, not shell quoting.
    s = str(value)
    if '\n' in s or '\r' in s:
        raise ValueError('Некорректный путь ярлыка')
    s = s.replace('%', '%%')
    for char in ('\\', '"', '$', '`'):
        s = s.replace(char, '\\' + char)
    # Desktop-entry unescaping happens before Exec argument parsing.
    return '"' + s.replace('\\', '\\\\') + '"'


def launcher_script(app_path=None):
    app = Path(app_path or __file__).resolve()
    python = str(Path(sys.executable).absolute())
    return ('#!/bin/sh\n# MiniCinema launcher (managed by MiniCinema)\n'
            'cd ' + shlex.quote(str(app.parent)) + ' || exit 1\n'
            'exec ' + shlex.quote(python) + ' -u ' + shlex.quote(str(app)) + '\n').encode('utf-8')


def write_launcher(path, blob, executable=False):
    # Never overwrite a pre-existing unrelated desktop shortcut or symlink.
    if path.is_symlink():
        return False
    if path.exists() and (not path.is_file() or
            (b'managed by MiniCinema' not in path.read_bytes() and path.read_bytes() != blob)):
        return False
    atomic_bytes(path, blob)
    path.chmod(0o755 if executable else 0o644)
    return True


def install_shortcut(mode='antix', app_path=None, desktop=None):
    if mode not in ('antix', 'desktop', 'rox'):
        raise ValueError('Неизвестный тип ярлыка')
    icon = icon_file()
    desktop = (Path(desktop) if desktop is not None else
               (HOME / 'Desktop' if mode == 'antix' and (HOME / 'Desktop').is_dir() else desktop_directory()))
    desktop.mkdir(parents=True, exist_ok=True)
    script = launcher_script(app_path)
    wrapper = DATA / 'launch-minicinema'
    if not write_launcher(wrapper, script, True):
        raise OSError(f'Не перезаписан существующий файл: {wrapper}')
    menu = Path(os.environ.get('XDG_DATA_HOME') or str(HOME / '.local/share')) / 'applications' / 'io.github.Chelovedus.MiniCinema.desktop'
    entry = ('[Desktop Entry]\n# managed by MiniCinema\nType=Application\nVersion=1.0\n'
             'Name=MiniCinema\nName[ru]=Кинотеатр\nComment=Lightweight home cinema\n'
             'Comment[ru]=Семейный кинотеатр\nExec=' + desktop_quote(wrapper) + '\n'
             'Icon=' + str(icon).replace('\\', '\\\\') + '\nTerminal=false\n'
             'Categories=AudioVideo;Video;Player;\nStartupNotify=false\n').encode('utf-8')
    if not write_launcher(menu, entry):
        raise OSError(f'Не перезаписан существующий файл: {menu}')
    if mode == 'desktop':
        target = desktop / 'MiniCinema.desktop'
        created = write_launcher(target, entry, True)
    elif mode == 'rox':
        target = desktop / 'MiniCinema-ROX'
        if target.is_symlink() or (target.exists() and (not target.is_dir() or not (target / 'AppRun').is_file() or b'managed by MiniCinema' not in (target / 'AppRun').read_bytes())):
            raise OSError(f'Не перезаписана существующая папка: {target}')
        target.mkdir(exist_ok=True)
        created = write_launcher(target / 'AppRun', script, True)
        if created:
            atomic_bytes(target / '.DirIcon', icon.read_bytes())
            (target / '.DirIcon').chmod(0o644)
    else:
        target = desktop / 'Кинотеатр'
        created = write_launcher(target, script, True)
    return {'desktop': target, 'menu': menu, 'icon': icon, 'created': created, 'mode': mode}


def shortcut_summary(result):
    action = 'Ярлык создан / обновлён' if result['created'] else 'Существующий ярлык сохранён без изменений'
    text = (f"{action}: {result['desktop']}\nМеню приложений: {result['menu']}\nИконка: {result['icon']}")
    if result['mode'] == 'antix':
        text += ('\n\nВ antiX этот скрипт запускает приложение без браузера. '
                 'Чтобы получить значок в zzzFM, выбери на рабочем столе Создать → Приложение рабочего стола '
                 'и выбери MiniCinema из меню. В ROX можно назначить значок через Set Icon… или создать ROX-ярлык.')
    elif result['mode'] == 'rox':
        text += '\n\nДля ROX перетащи папку-приложение из ROX-Filer на рабочий стол (Pinboard).'
    else:
        text += '\n\nВ некоторых средах нужно разрешить запуск ярлыка через его контекстное меню.'
    return text


class App:
    def __init__(self, root):
        self.root = root
        self.events = queue.Queue()
        self.rows = []
        self.raw = list(SEEDS)
        self.history = load_history()
        migrate_resume(self.history)
        self.workers = set()
        self.cleaning = False
        self.reset_requested = False
        self.page = 1
        self.has_next = False
        self.current_query = ''
        self.view = 'search'
        self.search_token = 0
        self.image_token = 0
        self.preview_key = None
        self.photo = None
        self.play_proc = None
        self.play_item = None
        self.play_started = False
        self.last_selection = None
        self.download_proc = None
        self.download_target = None
        self.local_jobs = set()
        self.searching = False
        self.quality = tk.StringVar(value=DEFAULT_QUALITY)
        self.video_mode = tk.StringVar(value=load_video_mode())
        self.query = tk.StringVar()
        self.mode = tk.StringVar(value='Фильмы (от 60 мин)')
        self.status = tk.StringVar(value='Выбери фильм или введи название в поиск.')
        self.title = tk.StringVar(value='Выбери фильм')
        self.details = tk.StringVar(value='')
        self.root.report_callback_exception = self.callback_exception
        self.setup()
        self.quality.trace_add('write', self.quality_changed)
        self.video_mode.trace_add('write', self.video_mode_changed)
        self.render()
        logger.info('Окно готово: экран=%dx%d; качество=%sp; история=%d', root.winfo_screenwidth(), root.winfo_screenheight(), self.quality.get(), len(self.history))
        self.root.after(100, self.poll)
        self.root.after(300, self.log_layout)
        self.root.after(500, self.check_activation)

    def start_worker(self, target, args=(), name=None):
        self.workers = {t for t in self.workers if t.is_alive()}
        thread = threading.Thread(target=target, args=args, daemon=True, name=name)
        self.workers.add(thread)
        thread.start()
        return thread

    def log_layout(self):
        r = self.root
        logger.info('Компоновка: окно=%dx%d; Смотреть=%dx%d y=%d; Скачать=%dx%d; строка состояния y=%d',
                    r.winfo_width(), r.winfo_height(), self.play_btn.winfo_width(), self.play_btn.winfo_height(),
                    self.play_btn.winfo_rooty()-r.winfo_rooty(), self.dl_btn.winfo_width(), self.dl_btn.winfo_height(),
                    self.status_label.winfo_rooty()-r.winfo_rooty())

    def callback_exception(self, exc_type, exc, tb):
        logger.error('Ошибка Tk callback', exc_info=(exc_type, exc, tb))
        messagebox.showerror('MiniCinema — ошибка', f'{exc_type.__name__}: {exc}\n\nЖурнал: {APP_LOG}', parent=self.root)

    def quality_changed(self, *_):
        logger.info('Действие: качество -> %sp', self.quality.get())
        if int(self.quality.get()) > 720 and self.video_mode.get() == 'legacy':
            self.status.set('Для Full HD / 4K лучше современный видеорежим (Меню).')

    def video_mode_changed(self, *_):
        mode = self.video_mode.get()
        if mode not in VIDEO_MODES:
            return
        logger.info('Действие: видеорежим -> %s', mode)
        try:
            atomic_bytes(DATA / 'settings.json', json.dumps({'video_mode': mode}, indent=2).encode('utf-8'))
        except OSError:
            logger.exception('Не удалось сохранить видеорежим')
        self.status.set('Видеорежим изменён для следующего запуска фильма.')

    def check_activation(self):
        try:
            (DATA / 'activate.request').unlink()
        except FileNotFoundError:
            pass
        except OSError:
            logger.exception('Не удалось обработать запрос активации')
        else:
            logger.info('Повторный запуск: активирую существующее окно')
            if self.play_proc is None:
                self.root.deiconify()
                self.root.lift()
                self.root.focus_force()
        self.root.after(500, self.check_activation)

    def open_repository(self):
        logger.info('Действие: открыть GitHub %s', REPOSITORY_URL)
        # Open browser only in response to an explicit click. Never at launch.
        def worker():
            try:
                ok = webbrowser.open(REPOSITORY_URL, new=2)
                self.events.put(('repository_result', ok))
            except Exception:
                logger.exception('Не удалось открыть GitHub')
                self.events.put(('repository_result', False))
        self.start_worker(worker, name='github')

    def copy_repository(self):
        logger.info('Действие: скопировать ссылку GitHub')
        self.root.clipboard_clear()
        self.root.clipboard_append(REPOSITORY_URL)
        self.status.set('Ссылка GitHub скопирована: ' + REPOSITORY_URL)

    def create_shortcut(self, mode):
        logger.info('Действие: создать ярлык (%s)', mode)
        try:
            result = install_shortcut(mode)
        except (OSError, ValueError) as exc:
            logger.exception('Не удалось создать ярлык')
            messagebox.showerror('MiniCinema — ярлык', str(exc), parent=self.root)
            return
        messagebox.showinfo('MiniCinema — ярлык', shortcut_summary(result), parent=self.root)
        self.status.set('Ярлык: ' + str(result['desktop']))

    def request_cleanup(self, kind):
        if self.cleaning:
            return
        logger.info('Действие: %s', CLEANUP_LABELS[kind])
        if self.play_proc is not None or self.download_proc is not None:
            messagebox.showinfo('MiniCinema', 'Сначала закрой фильм и дождись завершения загрузки или нажми «Отменить загрузку». Затем повтори очистку.', parent=self.root)
            return
        if not messagebox.askyesno(CLEANUP_LABELS[kind], CLEANUP_TEXT[kind], parent=self.root, default='no'):
            logger.info('Очистка отменена: %s', kind)
            return
        if self.play_proc is not None or self.download_proc is not None:
            return
        self.cleaning = True
        self.search_token += 1
        self.image_token += 1
        self.searching = False
        # Wait for already-running preview/search jobs without blocking Tk.
        # A modal window prevents new user actions during this short drain.
        win = tk.Toplevel(self.root)
        win.title(CLEANUP_LABELS[kind])
        win.transient(self.root)
        win.resizable(False, False)
        ttk.Label(win, text='Завершение фоновых операций и очистка…', padding=16).pack()
        win.protocol('WM_DELETE_WINDOW', lambda: None)
        win.grab_set()
        def finish():
            self.workers = {t for t in self.workers if t.is_alive()}
            if self.workers:
                self.root.after(100, finish)
                return
            # Do not allow an obsolete queued preview/search result to recreate data.
            while True:
                try:
                    self.events.get_nowait()
                except queue.Empty:
                    break
            self.local_jobs.clear()
            try:
                removed, errors = cleanup_data(kind)
            except Exception as exc:
                removed, errors = [], [str(exc)]
                logger.exception('Ошибка очистки')
            win.destroy()
            self.cleaning = False
            if kind == 'reset':
                # No more disk logs or history after reset. Close instead of
                # relaunching and immediately recreating cache/history/logs.
                self.reset_requested = True
                if errors:
                    messagebox.showerror('Очистка не завершена', '\n'.join(errors[:8]), parent=self.root)
                else:
                    messagebox.showinfo('MiniCinema', 'Все личные данные удалены. При следующем запуске будут настройки по умолчанию.', parent=self.root)
                for task in self.root.tk.splitlist(self.root.tk.call('after', 'info')):
                    self.root.after_cancel(task)
                self.root.destroy()
                return
            if kind == 'history':
                self.history = load_history() if errors else []
                if self.view == 'history':
                    self.show_history()
            elif kind == 'videos':
                if self.view == 'library':
                    self.show_library()
                elif self.view == 'history':
                    self.show_history()
            elif kind == 'cache':
                self.photo = None
                self.preview.configure(image='', text='Кэш очищен')
                # Keep the current key so a pending selection notification
                # cannot immediately refill the cleared cache.
            self.set_nav()
            logger.info('Очистка %s: удалено объектов=%d; ошибок=%d', kind, len(removed), len(errors))
            for err in errors:
                logger.warning('Очистка: %s', err)
            self.status.set(f'{CLEANUP_LABELS[kind]}: удалено объектов — {len(removed)}' + (f'; ошибок — {len(errors)}' if errors else '.'))
            if errors:
                messagebox.showerror('Очистка не завершена', '\n'.join(errors[:8]), parent=self.root)
            else:
                messagebox.showinfo('MiniCinema', 'Очистка завершена.', parent=self.root)
        self.root.after(0, finish)

    def about(self):
        logger.info('Действие: о программе')
        messagebox.showinfo('О MiniCinema',
            f'MiniCinema {VERSION} — лёгкий семейный кинотеатр.\n\n'
            '480p по умолчанию; 720p HD, 1080p Full HD, 1440p QHD, 2160p 4K.\n'
            'Для старых ПК — XVideo/H.264; для современных — GPU и аппаратное декодирование.\n\n'
            'Качество зависит от источника и возможностей компьютера.\n\n'
            'Автор проекта: Chelovedus (© 2026).\n'
            'Лицензия: MIT.\n\n' + REPOSITORY_URL,
            parent=self.root)

    def show_log(self):
        logger.info('Действие: открыть журнал')
        win = tk.Toplevel(self.root)
        win.title('MiniCinema — журнал')
        win.geometry('760x420')
        frame = ttk.Frame(win, padding=6)
        frame.pack(fill='both', expand=True)
        text = tk.Text(frame, wrap='word', font=('DejaVu Sans Mono', 9))
        scroll = ttk.Scrollbar(frame, orient='vertical', command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        text.pack(side='left', fill='both', expand=True)
        def refresh():
            try:
                with APP_LOG.open(encoding='utf-8', errors='replace') as f:
                    lines = deque(f, maxlen=120)
                content = ''.join(lines)
            except OSError as exc:
                content = str(exc)
            text.configure(state='normal')
            text.delete('1.0', 'end')
            text.insert('1.0', content)
            text.see('end')
            text.configure(state='disabled')
        ttk.Button(win, text='Обновить', command=refresh).pack(pady=4)
        refresh()

    def setup(self):
        r = self.root
        r.title(f'MiniCinema {VERSION} — семейный кинотеатр')
        r.configure(bg='#15202d')
        try:
            self.app_icon = tk.PhotoImage(master=r, data=ICON_PNG_B64)
            r.iconphoto(True, self.app_icon)
        except tk.TclError:
            logger.warning('Не удалось установить значок окна', exc_info=True)
        r.geometry(f'{min(990, max(640, r.winfo_screenwidth()-24))}x{min(560, max(400, r.winfo_screenheight()-80))}+0+0')
        r.minsize(640, 400)
        # Request a normal, decorated maximized window from the window manager.
        # On X11 (antiX/IceWM, etc.) the -zoomed attribute is the Tk equivalent
        # of _NET_WM_STATE_MAXIMIZED_HORZ / _NET_WM_STATE_MAXIMIZED_VERT.
        # Keep the normal geometry above for Restore, and do not enforce
        # maximization again when the user changes the window size.
        try:
            if r.tk.call('tk', 'windowingsystem') == 'x11':
                r.attributes('-zoomed', True)
            else:
                r.state('zoomed')
            logger.info('Запуск: запрошено развёрнутое окно (с рамкой и панелью задач)')
        except tk.TclError:
            logger.warning('Менеджер окон не поддерживает разворачивание; оставляю обычное окно')
        r.protocol('WM_DELETE_WINDOW', self.close)
        style = ttk.Style(r)
        style.theme_use('clam')
        style.configure('.', background='#15202d', foreground='#e9eef5', fieldbackground='#243447', font=('DejaVu Sans', 10))
        style.configure('TButton', background='#30465b', foreground='#ffffff', padding=(8, 5), borderwidth=0)
        style.map('TButton', background=[('active', '#3e5871'), ('disabled', '#253343')], foreground=[('disabled', '#8e9cae')])
        style.configure('Primary.TButton', background='#2368ae', font=('DejaVu Sans', 11, 'bold'))
        style.map('Primary.TButton', background=[('active', '#3182d4'), ('disabled', '#253343')])
        style.configure('Treeview', background='#202d3c', fieldbackground='#202d3c', foreground='#eef2f6', rowheight=29, borderwidth=0)
        style.map('Treeview', background=[('selected', '#275a90')], foreground=[('selected', '#ffffff')])
        style.configure('Treeview.Heading', background='#30465b', foreground='#ffffff', padding=4)
        style.configure('TEntry', fieldbackground='#ffffff', foreground='#132235', insertcolor='#132235', padding=5)
        style.configure('TCombobox', background='#e6ecf4', fieldbackground='#ffffff', foreground='#132235', arrowcolor='#132235')
        style.map('TCombobox', fieldbackground=[('readonly', '#e6ecf4')], foreground=[('readonly', '#132235')], selectbackground=[('readonly', '#e6ecf4')], selectforeground=[('readonly', '#132235')])
        rootframe = ttk.Frame(r, padding=8)
        rootframe.pack(fill='both', expand=True)
        # Keep navigation and controls at fixed rows; only the catalogue shrinks.
        rootframe.columnconfigure(0, weight=1)
        rootframe.rowconfigure(4, weight=1, minsize=0)
        top = ttk.Frame(rootframe)
        top.grid(row=0, column=0, sticky='ew')
        ttk.Label(top, text='MiniCinema', font=('DejaVu Sans', 17, 'bold')).pack(side='left')
        self.quality_box = ttk.Combobox(top, textvariable=self.quality, values=QUALITIES, width=5, state='readonly')
        self.quality_box.pack(side='right')
        menu_btn = ttk.Menubutton(top, text='Меню')
        menu = tk.Menu(menu_btn, tearoff=False)
        modes = tk.Menu(menu, tearoff=False)
        modes.add_radiobutton(label='Старый ПК — XVideo / H.264', variable=self.video_mode, value='legacy')
        modes.add_radiobutton(label='Современный ПК — GPU / авто', variable=self.video_mode, value='modern')
        menu.add_cascade(label='Видеорежим', menu=modes)
        shortcuts = tk.Menu(menu, tearoff=False)
        shortcuts.add_command(label='antiX (исполняемый скрипт)', command=lambda: self.create_shortcut('antix'))
        shortcuts.add_command(label='Обычный Linux (.desktop)', command=lambda: self.create_shortcut('desktop'))
        shortcuts.add_command(label='ROX (ярлык со значком)', command=lambda: self.create_shortcut('rox'))
        menu.add_cascade(label='Создать ярлык', menu=shortcuts)
        menu.add_separator()
        for kind, label in CLEANUP_LABELS.items():
            menu.add_command(label=label, command=lambda k=kind: self.request_cleanup(k))
        menu.add_separator()
        menu.add_command(label='Открыть GitHub', command=self.open_repository)
        menu.add_command(label='Скопировать ссылку GitHub', command=self.copy_repository)
        menu.add_command(label='О программе', command=self.about)
        menu_btn.configure(menu=menu)
        menu_btn.pack(side='left', padx=(8, 2))
        self.project_menu = menu
        self.shortcut_menu = shortcuts
        ttk.Button(top, text='GitHub', width=0, command=self.open_repository).pack(side='left', padx=(2, 0))
        ttk.Label(top, text='Качество (p):').pack(side='right', padx=8)
        nav = ttk.Frame(rootframe)
        nav.grid(row=1, column=0, sticky='ew', pady=(4, 3))
        ttk.Button(nav, text='Главная', width=0, command=self.home).pack(side='left', padx=(0, 4))
        ttk.Button(nav, text='История', width=0, command=self.show_history).pack(side='left', padx=4)
        ttk.Button(nav, text='Мои фильмы', width=0, command=self.show_library).pack(side='left', padx=4)
        ttk.Button(nav, text='Открыть файл…', width=0, command=self.open_file).pack(side='right')
        ttk.Button(nav, text='Журнал', width=0, command=self.show_log).pack(side='right', padx=4)
        bar = ttk.Frame(rootframe)
        bar.grid(row=2, column=0, sticky='ew', pady=3)
        self.entry = ttk.Entry(bar, textvariable=self.query, font=('DejaVu Sans', 13))
        self.entry.pack(side='left', fill='x', expand=True, padx=(0, 6))
        self.entry.bind('<Return>', lambda e: self.start_search())
        self.search_btn = ttk.Button(bar, text='Найти', style='Primary.TButton', command=self.start_search)
        self.search_btn.pack(side='right')
        filters = ttk.Frame(rootframe)
        filters.grid(row=3, column=0, sticky='ew', pady=(2, 4))
        modebox = ttk.Combobox(filters, textvariable=self.mode, values=('Фильмы (от 60 мин)', 'Видео (от 15 мин)', 'Все видео'), width=21, state='readonly')
        modebox.pack(side='left')
        modebox.bind('<<ComboboxSelected>>', lambda e: self.refilter())
        self.next_btn = ttk.Button(filters, text='Далее ›', width=0, command=lambda: self.start_search(self.page+1))
        self.next_btn.pack(side='right')
        self.prev_btn = ttk.Button(filters, text='‹ Назад', width=0, command=lambda: self.start_search(self.page-1))
        self.prev_btn.pack(side='right', padx=4)
        body = ttk.Frame(rootframe)
        body.grid(row=4, column=0, sticky='nsew')
        body.columnconfigure(0, weight=1, minsize=0)
        body.columnconfigure(1, weight=0, minsize=264)
        body.rowconfigure(0, weight=1, minsize=0)
        listframe = ttk.Frame(body)
        listframe.grid(row=0, column=0, sticky='nsew')
        self.tree = ttk.Treeview(listframe, columns=('title', 'quality', 'duration'), show='headings', displaycolumns=('title', 'duration'), selectmode='browse', height=4)
        self.tree.heading('title', text='Название / канал')
        self.tree.heading('duration', text='Время')
        self.tree.heading('quality', text='Качество')
        self.tree.column('quality', width=88, minwidth=74, stretch=False, anchor='center')
        self.tree.column('title', width=250, minwidth=100, stretch=True)
        self.tree.column('duration', width=74, minwidth=62, stretch=False, anchor='center')
        scroll = ttk.Scrollbar(listframe, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        self.tree.pack(side='left', fill='both', expand=True)
        self.tree.bind('<<TreeviewSelect>>', self.select)
        self.tree.bind('<Double-1>', lambda e: self.play_selected() if self.tree.identify_row(e.y) else None)
        self.tree.bind('<Return>', lambda e: self.play_selected())
        self.tree.bind('<Delete>', lambda e: self.delete_selected())
        detail = ttk.Frame(body, padding=(8, 0, 0, 0))
        detail.grid(row=0, column=1, sticky='nsew')
        detail.columnconfigure(0, weight=1)
        detail.rowconfigure(1, weight=1, minsize=0)

        # Preview and scrollable details never determine the window height.
        previewframe = tk.Frame(detail, bg='#243447', width=256, height=120, bd=0)
        previewframe.grid(row=0, column=0, sticky='ew', pady=(0, 4))
        previewframe.pack_propagate(False)
        self.preview = ttk.Label(previewframe, text='MINICINEMA', anchor='center', background='#243447', foreground='#96adc3')
        self.preview.pack(fill='both', expand=True)
        descframe = ttk.Frame(detail)
        descframe.grid(row=1, column=0, sticky='nsew')
        descframe.columnconfigure(0, weight=1)
        descframe.rowconfigure(0, weight=1)
        self.detail_text = tk.Text(descframe, width=1, height=2, wrap='word', padx=5, pady=4,
                                   bg='#15202d', fg='#bdcbdc', font=('DejaVu Sans', 10),
                                   bd=0, highlightthickness=0, cursor='arrow', takefocus=False)
        self.detail_text.tag_configure('title', font=('DejaVu Sans', 11, 'bold'), foreground='#eef2f6', spacing3=6)
        self.detail_text.tag_configure('info', spacing1=1)
        detail_scroll = ttk.Scrollbar(descframe, orient='vertical', command=self.detail_text.yview)
        self.detail_text.configure(yscrollcommand=detail_scroll.set, state='disabled')
        self.detail_text.grid(row=0, column=0, sticky='nsew')
        detail_scroll.grid(row=0, column=1, sticky='ns')

        # The actions are outside the resizable list/details area, always visible.
        actions = ttk.Frame(rootframe)
        actions.grid(row=5, column=0, sticky='ew', pady=(5, 0))
        actions.columnconfigure((0, 1, 2), weight=1, uniform='actions')
        self.play_btn = ttk.Button(actions, text='▶  Смотреть', style='Primary.TButton', command=self.play_selected)
        self.play_btn.grid(row=0, column=0, sticky='ew', padx=(0, 3))
        self.dl_btn = ttk.Button(actions, text='↓  Скачать', command=self.download_selected)
        self.dl_btn.grid(row=0, column=1, sticky='ew', padx=3)
        self.delete_btn = ttk.Button(actions, text='Удалить с диска', command=self.delete_selected)
        self.delete_btn.grid(row=0, column=1, sticky='ew', padx=3)
        self.delete_btn.grid_remove()
        self.cancel_btn = ttk.Button(actions, text='Отменить загрузку', command=self.cancel_download, state='disabled')
        self.cancel_btn.grid(row=0, column=2, sticky='ew', padx=(3, 0))
        self.status_label = tk.Label(rootframe, textvariable=self.status, bg='#15202d', fg='#c3d1df',
                                     font=('DejaVu Sans', 9), anchor='w', justify='left',
                                     width=1, height=2, bd=0, padx=1, pady=0, wraplength=600)
        self.status_label.grid(row=6, column=0, sticky='ew', pady=(3, 0))
        rootframe.bind('<Configure>', lambda e: self.status_label.configure(wraplength=max(200, e.width - 20)))
        self.entry.focus_set()

    def update_details(self):
        self.detail_text.configure(state='normal')
        self.detail_text.delete('1.0', 'end')
        self.detail_text.insert('end', self.title.get() + '\n', 'title')
        self.detail_text.insert('end', self.details.get(), 'info')
        self.detail_text.configure(state='disabled')
        self.detail_text.yview_moveto(0)

    def set_nav(self):
        self.search_btn.configure(state='disabled' if self.searching else 'normal')
        self.prev_btn.configure(state='normal' if self.view == 'search' and not self.searching and self.current_query and self.page > 1 else 'disabled')
        self.next_btn.configure(state='normal' if self.view == 'search' and not self.searching and self.current_query and self.has_next else 'disabled')

    def home(self):
        logger.info('Действие: Главная')
        self.search_token += 1
        self.searching = False
        self.view = 'search'
        self.query.set('')
        self.current_query = ''
        self.page = 1
        self.has_next = False
        self.raw = list(SEEDS)
        self.render()
        self.status.set('Выбери фильм или введи название в поиск.')

    def start_search(self, page=1):
        if self.cleaning:
            return
        query = self.query.get().strip()
        logger.info('Действие: поиск %r, страница=%d', query, page)
        if not query:
            self.home()
            return
        if query != self.current_query:
            page = 1
        self.search_token += 1
        token = self.search_token
        self.view = 'search'
        self.searching = True
        self.status.set(f'Ищу «{query}»…')
        self.set_nav()
        def worker():
            try:
                items, more = search(query, page)
                self.events.put(('search', token, query, page, items, more, None))
            except Exception as exc:
                logger.exception('Ошибка поиска %r, страница=%d', query, page)
                self.events.put(('search', token, query, page, [], False, str(exc)))
        self.start_worker(worker, name='search')

    def refilter(self):
        logger.info('Действие: фильтры — %s', self.mode.get())
        if self.view == 'search' and not self.searching:
            self.render()

    def render(self):
        items = filtered(self.raw, self.mode.get()) if self.view == 'search' else self.raw
        self.rows = items
        logger.debug('Каталог: раздел=%s, отображается=%d/%d, страница=%d', self.view, len(items), len(self.raw), self.page)
        self.tree.configure(displaycolumns=('title', 'quality', 'duration') if self.view in ('library', 'history') else ('title', 'duration'))
        self.tree.delete(*self.tree.get_children())
        for i, v in enumerate(items):
            self.tree.insert('', 'end', iid=str(i), values=self.row_values(v))
        if items:
            self.tree.selection_set('0')
            self.tree.focus('0')
        self.select()
        self.set_nav()
        if self.view == 'search' and self.current_query:
            self.status.set(f'Страница {self.page} · Найдено после фильтра: {len(items)} из {len(self.raw)}.' + (' Попробуй «Все видео» или другие страницы.' if not items else ''))

    def row_values(self, v):
        title = v['title']
        if not v.get('local'):
            title += '  ·  ' + v.get('author', '')
        return (title, quality_label(v) if v.get('local') else '—', duration_text(v.get('duration', 0)))

    def chosen(self):
        selected = self.tree.selection()
        return self.rows[int(selected[0])] if selected and int(selected[0]) < len(self.rows) else None

    def select(self, event=None):
        if self.cleaning:
            return
        v = self.chosen()
        current = (self.view, v.get('id')) if v else (self.view, None)
        if current != self.last_selection:
            logger.info('Выбор в каталоге: %s', describe_item(v))
            self.last_selection = current
        thumbnail = str(v.get('thumbnail') or '') if v else ''
        key = (v.get('id'), '' if v.get('local') else thumbnail) if v else None
        preview_changed = key != self.preview_key
        if preview_changed:
            self.preview_key = key
            self.image_token += 1
            self.photo = None
            self.preview.configure(image='', text='MINICINEMA')
        token = self.image_token
        self.play_btn.configure(state='normal' if v and self.play_proc is None and (not v.get('local') or Path(v['url']).is_file()) else 'disabled')
        self.dl_btn.configure(state='normal' if v and not v.get('local') and self.download_proc is None else 'disabled')
        if self.view == 'library':
            self.dl_btn.grid_remove()
            self.delete_btn.grid()
            self.delete_btn.configure(state='normal' if v and v.get('local') and self.play_proc is None and self.download_proc is None else 'disabled')
        else:
            self.delete_btn.grid_remove()
            self.dl_btn.grid()
        if not v:
            self.title.set('Ничего не выбрано')
            self.details.set('')
            self.update_details()
            return
        self.title.set(v['title'][:200])
        info = v.get('author', '')
        if v.get('local'):
            if not Path(v['url']).is_file():
                info += '\nФайл удалён с диска'
            if v.get('source_author'):
                info += '\n' + v['source_author']
            if v.get('quality'):
                info += f"\nПри скачивании: до {v['quality']}p"
            if v.get('width') and v.get('height'):
                info += f"\nФайл: {v['width']}×{v['height']}" + (f" · {v['codec']}" if v.get('codec') else '')
            if v.get('size'):
                info += '\nРазмер: ' + size_label(v['size'])
        if v.get('duration'):
            info += '\nДлительность: ' + duration_text(v['duration'])
        self.details.set(info)
        self.update_details()
        if not preview_changed:
            return
        if v.get('local'):
            if Path(v['url']).is_file():
                self.load_local_preview(v)
            return
        if Image is None:
            return
        self.preview.configure(text='Загрузка превью…')
        def worker():
            img = None
            try:
                img = remote_preview(v)
            except Exception as exc:
                logger.warning('Ошибка загрузки превью id=%s: %s', v['id'], exc)
            self.events.put(('image', token, img))
        self.start_worker(worker, name='remote-preview')

    def load_local_preview(self, v):
        path = v['url']
        if path in self.local_jobs:
            return
        self.local_jobs.add(path)
        def worker():
            try:
                item, img = enrich_local(v)
            except Exception:
                logger.exception('Ошибка чтения локального файла %s', path)
                item, img = local_item(Path(path)), None
            self.events.put(('local_ready', path, item, img))
        self.start_worker(worker, name='local-preview')

    def switch_view(self, name, items):
        self.search_token += 1
        self.searching = False
        self.view = name
        self.raw = items
        self.render()

    def show_library(self):
        logger.info('Действие: Мои фильмы')
        paths = sorted((p for p in LIB.iterdir() if in_library(p)), key=lambda p: p.name.casefold())
        self.switch_view('library', [local_item(p) for p in paths])
        self.status.set(f'Мои фильмы: {len(paths)} · Качество файла указано в списке. Удаление — кнопкой внизу.')

    def show_history(self):
        logger.info('Действие: История')
        self.switch_view('history', [local_item(Path(v['url'])) if v.get('local') and Path(v['url']).is_file() else v for v in self.history])
        self.status.set('История просмотров. Esc в плеере — выход с сохранением позиции.')

    def remember(self, v):
        self.history = [v] + [x for x in self.history if x.get('id') != v.get('id')]
        self.history = self.history[:50]
        self.save_history()

    def save_history(self):
        try:
            temp = HISTORY.with_suffix('.tmp')
            temp.write_text(json.dumps(self.history, ensure_ascii=False, indent=2), encoding='utf-8')
            temp.replace(HISTORY)
            logger.info('История сохранена: %d записей', len(self.history))
        except OSError:
            logger.exception('Ошибка записи истории')

    def delete_selected(self):
        v = self.chosen()
        if self.view != 'library' or not v or not v.get('local') or self.play_proc or self.download_proc:
            return
        path = Path(v['url'])
        logger.info('Действие: Удалить с диска; %s', describe_item(v))
        if not in_library(path):
            messagebox.showerror('MiniCinema', 'Можно удалить только файл из папки «Мои фильмы».', parent=self.root)
            return
        if not messagebox.askyesno('Удалить фильм?', f"Удалить с диска только выбранный файл?\n\n{v['title']}\n{quality_label(v)} · {size_label(v.get('size', 0))}\n\nДругие версии фильма останутся.", parent=self.root, default='no'):
            logger.info('Удаление отменено: %s', path)
            return
        try:
            with LIB_LOCK:
                if not in_library(path):
                    raise OSError('Файл уже отсутствует или не принадлежит фильмотеке')
                path.unlink()
                for extra in (metadata_path(path), local_cover_path(path)):
                    try:
                        extra.unlink(missing_ok=True)
                    except OSError:
                        logger.exception('Не удалось удалить служебный файл %s', extra)
        except OSError as exc:
            logger.exception('Не удалось удалить %s', path)
            messagebox.showerror('MiniCinema', f'Не удалось удалить файл:\n{exc}', parent=self.root)
            return
        # Deleting a video is not the same as deleting its viewing history.
        self.show_library()
        self.status.set('Файл удалён: ' + v['title'])
        logger.info('Удалён файл: %s', path)

    def open_file(self):
        logger.info('Действие: Открыть файл')
        path = filedialog.askopenfilename(title='Открыть фильм', initialdir=str(LIB))
        if path:
            logger.info('Файл выбран: %s', path)
            self.play(local_item(Path(path)))
        else:
            logger.info('Выбор файла отменён')

    def play_selected(self):
        v = self.chosen()
        logger.info('Действие: Смотреть; %s', describe_item(v))
        if v:
            self.play(v)

    def play(self, v):
        if self.cleaning or self.play_proc is not None:
            logger.warning('Запуск отклонён: уже идёт воспроизведение')
            return
        exe = shutil.which('mpv')
        if not exe:
            logger.error('MPV не найден')
            messagebox.showerror('MiniCinema', 'MPV не найден.')
            return
        if v.get('local') and not Path(v['url']).is_file():
            logger.error('Локальный файл не найден: %s', v['url'])
            messagebox.showerror('MiniCinema', 'Файл не найден на диске.')
            return
        quality = self.quality.get()
        cmd = [exe, *video_output_args(self.video_mode.get()), '--fs', '--osc=yes', '--save-position-on-quit=yes', f'--watch-later-dir={resume_dir()}', '--ignore-path-in-watch-later-config=no', '--msg-color=no', f'--term-playing-msg={PLAY_MARKER}', f'--script={mpv_helper()}', '--title=MiniCinema — Esc: в каталог']
        script_opts = ['osc-windowcontrols=yes', 'osc-windowcontrols_alignment=right']
        if not v.get('local'):
            downloader = ytdlp()
            if not downloader:
                logger.error('yt-dlp не найден')
                messagebox.showerror('MiniCinema', 'yt-dlp не найден. Нужен ~/.local/bin/yt-dlp-cinema.')
                return
            script_opts.append(f'ytdl_hook-ytdl_path={downloader}')
            cmd += [f'--ytdl-format={format_rule(quality, self.video_mode.get())}']
        cmd += ['--script-opts=' + ','.join(script_opts), '--', v['url']]
        player_log.info('========== НОВЫЙ ЗАПУСК | качество=%s | %s ==========', ('локальный файл, ' + quality_label(v)) if v.get('local') else ('до ' + quality + 'p'), describe_item(v))
        player_log.info('Команда: %s', shlex.join(cmd))
        try:
            proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', bufsize=1, env=child_environment())
        except OSError as exc:
            logger.exception('Не удалось создать процесс MPV')
            messagebox.showerror('MiniCinema', str(exc))
            return
        self.play_proc = proc
        self.play_item = v
        self.play_started = False
        player_log.info('MPV запущен: PID=%d; DISPLAY=%r', proc.pid, os.environ.get('DISPLAY'))
        self.status.set('Открываю: ' + v['title'] + '…')
        self.select()
        # Keep the catalogue visible while MPV resolves the stream. Its own
        # fullscreen window covers the catalogue when actual playback begins.
        self.start_worker(child_output, (proc, player_log, self.events, 'play'), 'mpv-output')

    def download_selected(self):
        v = self.chosen()
        logger.info('Действие: Скачать; %s', describe_item(v))
        if self.cleaning or not v or v.get('local') or self.download_proc is not None:
            logger.warning('Загрузка отклонена: нет удалённого видео или уже идёт загрузка')
            return
        exe = ytdlp()
        if not exe:
            logger.error('yt-dlp не найден')
            messagebox.showerror('MiniCinema', 'yt-dlp не найден.')
            return
        # Each requested quality gets its own file. Capture the selection now,
        # so later changes in the dropdown cannot change the download identity.
        quality = self.quality.get()
        stem = download_stem(v, quality)
        existing = existing_variant(v, quality)
        if existing:
            self.status.set(f'Версия до {quality}p уже есть в «Мои фильмы».')
            logger.info('Повторная загрузка пропущена: %s', existing)
            return
        dest = str(LIB / (stem + '.%(ext)s'))
        cmd = [exe, '--no-playlist', '--no-overwrites', '--newline', '--progress', '--retries', '2', '--fragment-retries', '2', '-f', format_rule(quality, self.video_mode.get())]
        if self.video_mode.get() == 'modern':
            # Separate video/audio formats must not appear in the family library
            # until yt-dlp has finished merging and moving the final file.
            staging = LIB / '.minicinema-downloads'
            staging.mkdir(exist_ok=True)
            cmd += ['--paths', 'home:' + str(LIB), '--paths', 'temp:' + str(staging),
                    '--merge-output-format', 'mkv', '-o', stem + '.%(ext)s']
        else:
            cmd += ['-o', dest]
        cmd += ['--', v['url']]
        download_log.info('========== НОВАЯ ЗАГРУЗКА | качество=до %sp | %s ==========', quality, describe_item(v))
        download_log.info('Команда: %s', shlex.join(cmd))
        try:
            proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', bufsize=1, env=child_environment())
        except OSError as exc:
            logger.exception('Не удалось запустить загрузку')
            messagebox.showerror('MiniCinema', str(exc))
            return
        self.download_proc = proc
        self.download_target = (dict(v), quality, stem)
        self.cancel_btn.configure(state='normal')
        self.select()
        self.status.set(f'Загрузка до {quality}p: ' + v['title'])
        download_log.info('Загрузка запущена: PID=%d', proc.pid)
        self.start_worker(child_output, (proc, download_log, self.events, 'download'), 'download-output')

    def cancel_download(self):
        logger.info('Действие: Отменить загрузку')
        if self.download_proc and self.download_proc.poll() is None:
            self.download_proc.terminate()
            self.status.set('Останавливаю загрузку…')

    def poll(self):
        if self.cleaning:
            self.root.after(150, self.poll)
            return
        while True:
            try:
                e = self.events.get_nowait()
            except queue.Empty:
                break
            if e[0] == 'repository_result':
                self.status.set('Открываю GitHub…' if e[1] else 'Не удалось открыть браузер. Скопируй ссылку через меню.')
            elif e[0] == 'search':
                _, token, query, page, items, more, err = e
                if token != self.search_token:
                    logger.debug('Устаревший результат поиска отброшен: token=%s', token)
                    continue
                self.searching = False
                if err:
                    self.set_nav()
                    self.status.set('Ошибка поиска: ' + err[:150])
                    continue
                self.raw, self.current_query, self.page, self.has_next = items, query, page, more
                self.render()
            elif e[0] == 'image' and e[1] == self.image_token:
                if e[2] is None:
                    self.preview.configure(image='', text='Превью недоступно')
                    self.preview_key = None  # Retry when the user reselects the film.
                else:
                    try:
                        self.photo = ImageTk.PhotoImage(e[2])
                        self.preview.configure(image=self.photo, text='')
                    except Exception:
                        self.preview.configure(image='', text='Превью недоступно')
                        self.preview_key = None
                        logger.exception('Ошибка отображения превью')
            elif e[0] == 'local_ready':
                _, path, item, img = e
                self.local_jobs.discard(path)
                if not Path(path).is_file():
                    continue
                for i, old in enumerate(self.rows):
                    if old.get('local') and old.get('url') == path:
                        old.update(item)
                        self.tree.item(str(i), values=self.row_values(old))
                v = self.chosen()
                if v and v.get('local') and v.get('url') == path:
                    self.select()
                    if img is not None:
                        try:
                            self.photo = ImageTk.PhotoImage(img)
                            self.preview.configure(image=self.photo, text='')
                        except Exception:
                            logger.exception('Не удалось отобразить локальную обложку')
            elif e[0] == 'progress' and e[1] is self.download_proc:
                self.status.set(e[2])
            elif e[0] == 'download_done' and e[1] is self.download_proc:
                _, proc, code, _, lines = e
                target = self.download_target
                self.download_proc = None
                self.download_target = None
                self.cancel_btn.configure(state='disabled')
                saved = None
                if code == 0 and target:
                    v, quality, stem = target
                    matches = [p for p in LIB.iterdir() if in_library(p) and p.stem == stem and p.stat().st_size > 0]
                    if len(matches) == 1:
                        saved = matches[0]
                        try:
                            save_local_meta(saved, {'title': v['title'], 'source_author': v.get('author', ''),
                                'remote_id': v['id'], 'thumbnail': v.get('thumbnail', ''), 'quality': quality,
                                'duration': v.get('duration', 0), 'source_url': v['url']})
                        except OSError:
                            logger.exception('Не удалось сохранить метаданные: %s', saved)
                        self.load_local_preview(local_item(saved))
                        logger.info('Готова локальная версия до %sp: %s', quality, saved)
                    else:
                        logger.error('Не найден единственный готовый файл: %s; файлов=%d', stem, len(matches))
                if self.view == 'library':
                    self.show_library()
                else:
                    self.select()
                if saved is not None:
                    self.status.set('Загрузка завершена. Открой «Мои фильмы».')
                elif code == 0:
                    self.status.set('Загрузка завершилась, но файл не найден. См. журнал.')
                else:
                    self.status.set(f'Загрузка остановлена или не удалась ({code}). Журнал: {DOWNLOAD_LOG}')
            elif e[0] == 'play_started' and e[1] is self.play_proc:
                if not self.play_started:
                    self.play_started = True
                    logger.info('Воспроизведение началось: %s', self.play_item['title'])
                    self.remember(self.play_item)
                    self.status.set('Воспроизведение: ' + self.play_item['title'] + ' · Esc — в каталог')
            elif e[0] == 'play_done' and e[1] is self.play_proc:
                _, proc, code, started, lines = e
                title = self.play_item['title']
                self.play_proc = None
                self.play_item = None
                self.play_started = False
                self.root.lift()
                self.select()
                if code == 0:
                    self.status.set('Фильм закрыт.' if started else 'MPV завершился, воспроизведение не началось.')
                    logger.info('Возврат в каталог: %s; воспроизведение началось=%s', title, started)
                else:
                    reason = playback_error(lines, code)
                    self.status.set(reason)
                    logger.error('Воспроизведение не удалось: %s; %s', title, reason)
                    # Display an actionable reason, not just a disappearing window.
                    messagebox.showerror('MiniCinema — ошибка воспроизведения', f'{title}\n\n{reason}\n\nКод выхода: {code}\nЖурнал: {LOG}', parent=self.root)
        self.root.after(150, self.poll)

    def close(self):
        if self.cleaning:
            return
        logger.info('Действие: закрыть MiniCinema')
        if self.download_proc and self.download_proc.poll() is None:
            allowed = messagebox.askyesno('MiniCinema', 'Идёт загрузка. Остановить её и выйти?')
            logger.info('Диалог закрытия с загрузкой: %s', allowed)
            if not allowed:
                return
            self.cancel_download()
        if self.play_proc and self.play_proc.poll() is None:
            allowed = messagebox.askyesno('MiniCinema', 'Идёт воспроизведение. Закрыть кинотеатр и плеер?')
            logger.info('Диалог закрытия с MPV: %s', allowed)
            if not allowed:
                return
            try:
                self.play_proc.terminate()
                logger.info('MPV: отправлен SIGTERM PID=%s', self.play_proc.pid)
            except OSError:
                logger.exception('Не удалось остановить MPV')
        self.root.destroy()


def main(argv=None):
    parser = argparse.ArgumentParser(description='MiniCinema — семейный кинотеатр', epilog=REPOSITORY_URL)
    parser.add_argument('--version', action='version', version='MiniCinema ' + VERSION)
    parser.add_argument('--install-shortcut', nargs='?', const='antix', choices=('antix', 'desktop', 'rox'),
                        help='создать ярлык и иконку без запуска GUI (по умолчанию antiX)')
    args = parser.parse_args(argv)
    if args.install_shortcut:
        try:
            print(shortcut_summary(install_shortcut(args.install_shortcut)))
        except (OSError, ValueError) as exc:
            print(f'MiniCinema: {exc}', file=sys.stderr)
            return 1
        return 0
    DATA.mkdir(parents=True, exist_ok=True)
    instance = acquire_instance()
    if instance is None:
        print('MiniCinema уже запущен. Открываю существующее окно.', file=sys.stderr)
        return 0
    root = None
    app = None
    try:
        LIB.mkdir(parents=True, exist_ok=True)
        COVERS.mkdir(parents=True, exist_ok=True)
        setup_logging()
        def thread_error(args):
            logger.error('Необработанная ошибка потока %s', args.thread.name if args.thread else '?', exc_info=(args.exc_type, args.exc_value, args.exc_traceback))
        threading.excepthook = thread_error
        root = tk.Tk()
        app = App(root)
        root.mainloop()
    except KeyboardInterrupt:
        logger.info('Прервано с клавиатуры')
    except Exception:
        logger.exception('Критическая ошибка MiniCinema')
        raise
    finally:
        # A second instance must not start while the first still owns its children.
        if app is not None:
            for proc in (app.play_proc, app.download_proc):
                if proc is not None and proc.poll() is None:
                    try:
                        proc.terminate()
                        proc.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()
                    except OSError:
                        logger.exception('Не удалось остановить дочерний процесс')
        if root is not None:
            try:
                root.destroy()
            except tk.TclError:
                pass
        if app is not None and app.reset_requested:
            close_log_files()
            instance.seek(0)
            instance.truncate()
            instance.flush()
        else:
            logger.info('========== MiniCinema завершён ==========')
        instance.close()  # Keep the file; never unlink a live advisory lock.
    return 0


if __name__ == '__main__':
    sys.exit(main())
