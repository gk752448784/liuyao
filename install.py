#!/usr/bin/python3
"""Install the application and Cinnamon Other-menu entry for the current user."""
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile


def write(path, content, mode=0o644):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            stream.write(content)
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def install():
    source = Path(__file__).resolve().parent
    data = Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local/share')
    if not data.is_absolute():
        raise ValueError('XDG_DATA_HOME 必须为绝对路径')
    destination = data / 'liuyao/app'
    for name in ('lunar.py', 'chenggu.py', 'daliuren.py', 'core.py', 'liuyao.py'):
        write(destination / name, (source / name).read_text(encoding='utf-8'))
    script = destination / 'liuyao.py'
    launcher = Path.home() / '.local/bin/liuyao'
    write(launcher, '#!/bin/sh\nexec /usr/bin/python3 ' + shlex.quote(str(script)) + ' "$@"\n', 0o755)
    quoted = str(script).replace('\\', '\\\\').replace('"', '\\"').replace('`', '\\`').replace('$', '\\$').replace('%', '%%')
    desktop = data / 'applications/liuyao.desktop'
    write(desktop, '[Desktop Entry]\nType=Application\nName=指间 · 推步记\n'
          'Comment=六爻、小六壬与称骨离线排盘记录，一键复制给 AI\n'
          f'Exec=/usr/bin/python3 "{quoted}"\nIcon=accessories-text-editor\n'
          'Terminal=false\nStartupNotify=true\nStartupWMClass=local.tools.liuyao\n')
    if shutil.which('update-desktop-database'):
        subprocess.run(['update-desktop-database', str(desktop.parent)], check=False)
    print(f'已安装：{launcher}\n菜单：其他 → 指间 · 推步记\n记录：{data / "liuyao/records.sqlite3"}')


if __name__ == '__main__':
    install()
