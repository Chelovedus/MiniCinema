# Contributions / Участие в проекте

Проверки на старых нетбуках особенно ценны. Прежде чем менять ОС или сетевые службы, сохраните рабочую конфигурацию. Для тестов используйте локальные или свободно доступные тестовые видео.

## Отчёт о совместимости / Compatibility report

```text
Device model / SKU:
CPU:
RAM:
OS / architecture:
Kernel:
GPU / Mesa / OpenGL:
Screen resolution:
Python / MPV / yt-dlp versions:
MiniCinema version:
360p / 480p / 720p result:
Local or online playback:
Notes (dropped frames, cache, controls):
```

Не публикуйте серийный номер, UUID, IP/MAC-адрес, имя пользователя, ключи, cookies, реальные приватные ссылки и личную историю просмотра. Минимального обезличенного журнала достаточно. Please redact device serial numbers, addresses, usernames, credentials and personal viewing history.

## Code changes

- Keep the UI light and usable at 1024×600; preserve the normal MPV seek controls.
- Do not add bundled media, service credentials or access-control circumvention.
- Test changes offline when possible; separate confirmed results from hypotheses.
- Run `python3 -m unittest discover -s tests -v`; for the GUI test use Xvfb as described in README.
- Submit only material you have the right to share. Code and scripts are contributed under [MIT](LICENSE); original documentation and project media under [CC BY 4.0](docs/LICENSE-CC-BY-4.0.md). Preserve existing copyright and attribution notices and add your own where appropriate. Third-party material must be identified and its license respected.
