#!/usr/bin/env bash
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

# MiniCinema installer for Linux: APT/DEB, DNF/RPM and Zypper/RPM.
# Only the package manager runs as root; application and shortcuts belong to the user.
set -Eeuo pipefail

repo='https://raw.githubusercontent.com/Chelovedus/MiniCinema/main'
mode=auto
launch=yes
skip_deps=no
update_ytdlp=no
say() { printf '\n==> %s\n' "$*"; }
die() { printf '\nMiniCinema: %s\n' "$*" >&2; exit 1; }
usage() {
    cat <<'EOF'
MiniCinema — установка / обновление
  bash install.sh                       установить и запустить
  bash install.sh --no-launch           установить без запуска окна
  bash install.sh --shortcut=rox        создать ROX AppDir со значком
  bash install.sh --shortcut=desktop    обычный .desktop-ярлык
  bash install.sh --shortcut=antix      исполняемый ярлык (antiX)
  bash install.sh --update-ytdlp        обновить также yt-dlp
  bash install.sh --skip-deps           не запускать менеджер пакетов (зависимости уже есть)
EOF
}
for arg in "$@"; do
    case "$arg" in
        --no-launch) launch=no ;;
        --skip-deps) skip_deps=yes ;;
        --update-ytdlp) update_ytdlp=yes ;;
        --shortcut=antix|--shortcut=desktop|--shortcut=rox) mode=${arg#*=} ;;
        -h|--help) usage; exit 0 ;;
        *) die "Неизвестный параметр: $arg (см. --help)" ;;
    esac
done
[ "$(id -u)" -ne 0 ] || die 'Запустите установщик обычным пользователем, без sudo. Пароль будет запрошен только для системных пакетов.'
[ "$(uname -s)" = Linux ] || die 'Приложение рассчитано на Linux.'
[ -n "${HOME:-}" ] && [ -d "$HOME" ] || die 'Не найдена домашняя папка.'
if [ "$mode" = auto ]; then
    if [ -f /etc/antix-version ]; then mode=antix; else mode=desktop; fi
fi

# No system upgrades, no changes to drivers, network or existing MPV settings.
say '1/5. Проверка системных зависимостей'
# Detect the native package manager, not simply the existence of apt-get
# (APT-RPM is not Debian APT). No repositories or codec vendors are changed.
install_missing() {
    local pkg
    local -a missing=()
    for pkg in "$@"; do
        if [ "$manager" = apt ]; then
            if [ "$(dpkg-query -W -f='${Status}' "$pkg" 2>/dev/null || true)" != 'install ok installed' ]; then
                missing+=("$pkg")
            fi
        elif ! rpm -q --whatprovides "$pkg" >/dev/null 2>&1; then
            missing+=("$pkg")
        fi
    done
    if [ "${#missing[@]}" -eq 0 ]; then
        echo 'Все проверенные системные пакеты уже установлены.'
        return 0
    fi
    command -v sudo >/dev/null || die 'Для установки пакетов нужен sudo или помощь администратора.'
    printf 'Будут установлены: %s\n' "${missing[*]}"
    printf '%s\n' 'Если потребуется пароль, вводите его как обычно: символы в терминале не отображаются.'
    case "$manager" in
        apt)
            sudo apt-get update
            sudo apt-get install -y "${missing[@]}" ;;
        dnf|dnf5)
            sudo "$manager" install -y "${missing[@]}" ;;
        zypper)
            sudo zypper --non-interactive install "${missing[@]}" ;;
    esac
}
if [ "$skip_deps" = no ]; then
    if command -v rpm >/dev/null && command -v zypper >/dev/null; then
        manager=zypper
    elif command -v rpm >/dev/null && command -v dnf >/dev/null; then
        manager=dnf
    elif command -v rpm >/dev/null && command -v dnf5 >/dev/null; then
        manager=dnf5
    elif command -v apt-get >/dev/null && command -v dpkg-query >/dev/null; then
        manager=apt
    else
        die 'Менеджер пакетов не поддерживается автоматически. Установите зависимости из README и используйте --skip-deps.'
    fi
    echo "Менеджер пакетов: $manager"
    case "$manager" in
        apt)
            install_missing python3 python3-tk python3-pil.imagetk mpv ffmpeg curl ca-certificates xdg-user-dirs fonts-dejavu-core ;;
        dnf|dnf5)
            # Do not replace a user's existing full FFmpeg from RPM Fusion.
            ffmpeg_pkg=ffmpeg-free
            if rpm -q ffmpeg >/dev/null 2>&1; then ffmpeg_pkg=ffmpeg; fi
            install_missing python3 python3-tkinter python3-pillow-tk mpv "$ffmpeg_pkg" curl ca-certificates xdg-user-dirs dejavu-sans-fonts ;;
        zypper)
            # SUSE packages are tied to the actual Python minor version.
            install_missing python3
            command -v python3 >/dev/null || die 'Не найден python3 после установки.'
            py_suffix=$(python3 -c 'import sys; print(f"{sys.version_info.major}{sys.version_info.minor}")')
            python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' || die 'Нужен Python 3.11+. Обновите ОС или установите подходящие зависимости вручную.'
            install_missing "python${py_suffix}-tk" "python${py_suffix}-Pillow-tk" mpv ffmpeg curl ca-certificates xdg-user-dirs dejavu-fonts ;;
    esac
fi
for exe in python3 mpv ffmpeg ffprobe curl sha256sum; do
    command -v "$exe" >/dev/null || die "Не найден $exe. Установите зависимости из README."
done
python3 -c 'import sys; assert sys.version_info >= (3, 11), "Нужен Python 3.11+"; import tkinter; from PIL import Image, ImageTk' || die 'Нужен Python 3.11+, Tkinter и Pillow/ImageTk. На старой системе потребуется обновить ОС или зависимости.'

# Codec availability differs by distro. This is a diagnostic only: do not
# silently enable third-party repositories or replace multimedia libraries.
if [ "${manager:-}" = dnf ] || [ "${manager:-}" = dnf5 ] || [ "${manager:-}" = zypper ]; then
    if ! ffmpeg -hide_banner -decoders 2>/dev/null | awk '$2 == "h264" { found=1 } END { exit !found }'; then
        printf '%s\n' 'Внимание: нативный декодер H.264 не обнаружен в FFmpeg. Некоторые видео могут не работать.' \
            'См. раздел RPM и кодеки в README; репозитории и кодеки автоматически не меняются.' >&2
    fi
fi

# On upgrade, don't replace a currently running version.
data="$HOME/.local/share/minicinema"
if [ -f "$data/instance.lock" ] && command -v flock >/dev/null; then
    flock -n "$data/instance.lock" true || die 'Сначала закройте MiniCinema, затем повторите установку.'
fi
work=$(mktemp -d "${TMPDIR:-/tmp}/minicinema-install.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
get() { curl --fail --location --silent --show-error --retry 2 --connect-timeout 15 --max-time 180 --proto '=https' --proto-redir '=https' "$1" -o "$2"; }

say '2/5. Загрузчик видео yt-dlp'
mkdir -p "$HOME/.local/bin"
ytdlp="$HOME/.local/bin/yt-dlp-cinema"
if [ "$update_ytdlp" = no ] && [ -x "$ytdlp" ] && "$ytdlp" --version; then
    echo 'Рабочий yt-dlp уже установлен. Для обновления используйте --update-ytdlp.'
else
    release='https://github.com/yt-dlp/yt-dlp/releases/latest/download'
    get "$release/yt-dlp" "$work/yt-dlp"
    get "$release/SHA2-256SUMS" "$work/SHA2-256SUMS"
    # Verify the platform-independent Python release, not an x86_64 ELF binary.
    awk '$2 == "yt-dlp" || $2 == "*yt-dlp" {print $1 "  yt-dlp"}' "$work/SHA2-256SUMS" > "$work/checksum"
    [ -s "$work/checksum" ] || die 'В релизе yt-dlp не найдена контрольная сумма.'
    (cd "$work" && sha256sum -c checksum)
    chmod 755 "$work/yt-dlp"
    "$work/yt-dlp" --version || die 'Эта версия yt-dlp не запускается на вашей системе.'
    install -m 755 "$work/yt-dlp" "$ytdlp"
fi

say '3/5. Установка MiniCinema'
# Keep the program outside its resettable data directory. Preserve the historic
# ~/minicinema.py path on existing installations so their launcher still works.
appdir="$HOME/.local/share/minicinema-app"
mkdir -p "$appdir"
app="$appdir/minicinema.py"
legacy="$HOME/minicinema.py"
if [ -f "$legacy" ] && [ ! -L "$legacy" ] && grep -qF 'https://github.com/Chelovedus/MiniCinema' "$legacy"; then
    app="$legacy"
fi
scriptdir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
if [ "$(basename -- "${BASH_SOURCE[0]}")" = install.sh ] && [ -f "$scriptdir/README.md" ] && [ -f "$scriptdir/LICENSE" ] && [ -f "$scriptdir/minicinema.py" ] && grep -qF 'https://github.com/Chelovedus/MiniCinema' "$scriptdir/minicinema.py"; then
    cp -- "$scriptdir/minicinema.py" "$work/minicinema.py"
else
    get "$repo/minicinema.py" "$work/minicinema.py"
fi
# Validate before replacing any installed version. No Python code runs as root.
python3 -m py_compile "$work/minicinema.py"
python3 "$work/minicinema.py" --version
[ ! -L "$app" ] || die "Путь приложения является символической ссылкой: $app"
if [ -e "$app" ]; then
    [ -f "$app" ] && grep -qF 'https://github.com/Chelovedus/MiniCinema' "$app" || die "Не перезаписываю посторонний файл: $app"
    cp -p -- "$app" "$appdir/previous.py"
fi
install -m 644 "$work/minicinema.py" "$app"

say '4/5. Ярлык и иконка'
python3 "$app" --install-shortcut "$mode"

say '5/5. Готово!'
printf 'Приложение: %s\n' "$app"
printf '%s\n' 'Для следующего запуска откройте «Кинотеатр» или MiniCinema в меню приложений.'
if [ "$launch" = yes ] && [ -n "${DISPLAY:-}" ]; then
    mkdir -p "$data"
    nohup python3 -u "$app" </dev/null >> "$data/launch.log" 2>&1 &
    echo 'Открываю MiniCinema…'
else
    printf 'Запуск вручную: python3 -u %q\n' "$app"
    echo 'Если установка выполнена через SSH, запустите ярлык на рабочем столе нетбука.'
fi
