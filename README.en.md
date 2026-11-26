<p align="center"><img src="assets/banner-en.svg" alt="MiniCinema — give your old netbook a second life" width="100%"></p>

<p align="center">Created by <a href="https://github.com/Chelovedus"><b>Chelovedus</b></a> · © 2026 · <a href="LICENSE">MIT</a> · <a href="docs/LICENSE-CC-BY-4.0.md">CC BY 4.0</a> (docs)</p>

<p align="center"><a href="README.md">Русский</a> · <a href="#quick-start">Install</a> · <a href="#tested-hardware">Tested hardware</a></p>

**MiniCinema v0.6.3** is a **super lightweight** Linux home-cinema application built with Python/Tkinter, MPV and yt-dlp. It was developed and tested on an old HP Mini 110-3700 with an Intel Atom N455 and 2 GB of RAM. No browser, Electron, account, or API key is required. Search RUTUBE, choose a video, play or download authorized material, organize your local library and resume playback.

## Quick start

For Linux with Python 3.11+ and a graphical session. Internet access and permission to install system packages are required. The same installer detects APT (DEB: antiX/Debian/Ubuntu/Mint), DNF/DNF5 (RPM: regular Fedora), or Zypper (RPM: regular openSUSE). The app was tested on antiX; RPM installation is experimental. Open a terminal, paste this entire command, then press Enter:

```bash
curl -fL https://raw.githubusercontent.com/Chelovedus/MiniCinema/main/install.sh -o "$HOME/minicinema-install.sh" && bash "$HOME/minicinema-install.sh"
```

If curl is missing, use `sudo apt install curl`, `sudo dnf install curl`, or `sudo zypper install curl` as appropriate, or download the ZIP in your browser. Enter your password if requested for system packages; typed characters are not displayed. The installer installs missing dependencies, obtains the platform-independent yt-dlp executable, installs MiniCinema, creates a launcher and opens the application. Review [install.sh](install.sh) before running it if you wish. Do not run the whole installer as root.

Next time, open **MiniCinema / Кинотеатр** from the desktop or application menu. antiX gets a shell launcher; its icon depends on the desktop manager. Use **Menu (Меню) → Создать ярлык** for standard Linux or ROX icon launchers.

Alternatively, download the repository ZIP, extract it, open a terminal in the extracted directory and run `bash install.sh`. To update, close the application and run the installer again. `--update-ytdlp` also updates the downloader, `--no-launch` skips GUI startup, and `--shortcut=rox` creates a ROX AppDir. Other Linux distributions: install Python 3.11+, Tkinter, Pillow/ImageTk, MPV, FFmpeg/ffprobe, curl and CA certificates (xdg-user-dirs and DejaVu Sans recommended), then use `--skip-deps`. RHEL derivatives need the required packages in enabled repositories and an appropriate system Python; ALT Linux/APT-RPM, Arch, and immutable/transactional systems are not covered by automatic installation. Windows/macOS are not supported currently.

### RPM and codecs

Fedora uses `python3-tkinter`, `python3-pillow-tk`, `mpv` and `ffmpeg-free` (retaining an existing full `ffmpeg`). openSUSE selects version-specific Tk and Pillow packages, e.g. `python313-tk` and `python313-Pillow-tk`, with `mpv` and `ffmpeg`. Some codec builds lack H.264/HEVC support or have limitations. See [RPM Fusion multimedia guidance](https://rpmfusion.org/Howto/Multimedia) and [openSUSE codecs](https://doc.opensuse.org/documentation/tumbleweed/codecs/). The installer never adds third-party repositories, switches library vendors, or performs a system upgrade.

## Interface

<p align="center"><img src="assets/demo/01-home.gif" width="92%" alt="MiniCinema home screen"></p>
<p align="center"><sub>Actual interface with synthetic test data; Russian UI.</sub></p>

<table><tr><td width="50%"><b>Search</b><br><img src="assets/demo/02-search.gif" width="100%" alt="Search results"></td><td width="50%"><b>Playback controls</b><br><img src="assets/demo/03-playback.gif" width="100%" alt="Playback control guide"></td></tr><tr><td><b>Local library</b><br><img src="assets/demo/04-library.gif" width="100%" alt="Local video versions"></td><td><b>Maintenance menu</b><br><img src="assets/demo/05-menu.gif" width="100%" alt="Settings and cleanup"></td></tr></table>

- Search, duration filters, previews, local file playback, history and resume.
- Default quality: 480p. Select 360, 720, 1080, 1440 or 2160 (4K) when available. Quality is a cap; existing files are not transcoded.
- MPV retains its standard mouse controls. Escape returns to the catalogue and saves the playback position.
- Downloaded quality variants are separate files. The library supports offline covers, individual file removal and cleanup of incomplete downloads.
- Choose XVideo/H.264 for legacy hardware or GPU/auto-safe hardware decoding on modern hardware. A second launch activates the existing window.
- Separate cache, download, history and full-reset actions, with confirmations. The app and installed launchers are preserved by reset.

## Tested hardware

<img src="assets/hardware-en.svg" width="100%" alt="HP Mini 110-3700, Atom N455, 2 GB RAM, 1024 by 600 screen, antiX i686">

| Component | Physical test device |
| --- | --- |
| Model | HP Mini 110-3700 (QC072EA#ACB) |
| CPU / RAM | Intel Atom N455, 1.66 GHz, 1 core / 2 threads; 2 GB RAM |
| Graphics | Intel GMA 3150 (Pineview), i915, Mesa 25.0.7, OpenGL 2.1 |
| Screen | 1024×600 |
| OS | antiX 26.1 i386 Full, Stephen Kapos |
| Kernel / architecture | 5.10.256-antix.1-486-smp / i686 |
| Software | Python 3.13.5, MPV 0.40.0, yt-dlp 2026.11.23 |
| Original OS | Windows 7 Starter |

Full-length H.264 movies were played online at 480p and 720p. 480p was generally smooth; demanding 720p scenes and the on-screen controls sometimes caused dropped frames. Higher qualities are selectable for capable modern PCs but 4K has not been physically verified. Results are practical observations rather than a standardized benchmark. See the [hardware report (Russian)](docs/hp-mini-110-3700.md).

## Architecture

```mermaid
flowchart TD
    GUI["Tkinter UI"] --> API["RUTUBE search"]
    API --> GUI
    GUI --> DLP["yt-dlp"]
    DLP --> MPV["MPV"]
    DLP --> Library["Local files / covers"]
    Library --> MPV
    MPV --> X11["Legacy: XVideo / H.264"]
    MPV --> GPU["Modern: GPU / auto-safe"]
```

The installer supports APT/DEB, DNF/DNF5/RPM and Zypper/RPM and uses the architecture-independent Python yt-dlp release. It does not alter networking, GPU drivers, or global MPV configuration. See [troubleshooting (Russian)](docs/troubleshooting.md) and [optional Atom MPV profile](examples/mpv.conf).

Runtime data is stored under `~/.local/share/minicinema/`; downloaded files live in `~/Videos/MiniCinema/`. The app uses its own MPV resume directory. Logs may contain local paths and viewing history, so redact before sharing. A fresh installation places the app in `~/.local/share/minicinema-app/`, separate from resettable data; existing recognized `~/minicinema.py` installations keep their path.

## Limitations and contributing

RUTUBE search results do not guarantee a playable stream. Source availability and quality depend on the provider; use only media you are authorized to access or save. There is no DRM bypass or bundled video library. The GUI is Russian at present. Support beyond the tested Linux device is experimental; reports from other hardware are welcome. A single download is supported at a time.

Run offline checks with `python3 -m unittest discover -s tests -v` (use `xvfb-run -a -s '-screen 0 1024x600x24'` before Python for GUI checks). See [contribution guidelines](CONTRIBUTING.md), [changelog](CHANGELOG.md), [test report (Russian)](docs/testing.md), and [issues](https://github.com/Chelovedus/MiniCinema/issues).

## License

**Project creator and initiator: [Chelovedus](https://github.com/Chelovedus). © 2026 Chelovedus.**

- Software, installer, tests and code examples: [MIT License](LICENSE). Preserve the copyright notice and the full MIT permission notice when distributing copies or substantial portions of the software.
- Original documentation, diagrams, artwork and original demonstrations: [CC BY 4.0](docs/LICENSE-CC-BY-4.0.md), to the extent that the project rights holder controls the relevant rights. Give appropriate credit, link to the source and license, and indicate changes when sharing. The original project icon is also available under MIT as part of the software.

Suggested credit: **MiniCinema by Chelovedus · https://github.com/Chelovedus/MiniCinema** (for documentation and artwork, add CC BY 4.0 and indicate any modifications).

Real hardware testing was performed by Chelovedus. Third-party software, films, thumbnails and other third-party content retain their own licenses and rights. Provided without warranty.
