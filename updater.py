import io
import os
import shutil
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile

# Укажите ваш логин на GitHub и название репозитория после публикации:
GITHUB_USER = "mentalnyy"
GITHUB_REPO = "winchess"
GITHUB_BRANCH = "main"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VERSION_FILE = os.path.join(BASE_DIR, "version.txt")

# Файлы личного прогресса и настроек пользователя, которые НИКОГДА не перезаписываются при обновлении
PROTECTED_FILES = {
    "save.json",
    "progress.json",
    "user_data.json",
    "settings.json",
    "temp_script.py",
}


def get_local_version():
    if os.path.exists(VERSION_FILE):
        with open(VERSION_FILE, "r", encoding="utf-8") as f:
            return f.read().strip()
    return "1.0.0"


def parse_version(ver_str):
    parts = []
    for chunk in ver_str.lstrip("vV").split("."):
        digits = "".join(ch for ch in chunk if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])


def fetch_remote_version():
    url = f"https://githubusercontent.com{GITHUB_USER}/{GITHUB_REPO}/{GITHUB_BRANCH}/version.txt"
    req = urllib.request.Request(url, headers={"User-Agent": "WinChess-Updater"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.read().decode("utf-8").strip()


def download_and_apply_update():
    zip_url = f"https://github.com{GITHUB_USER}/{GITHUB_REPO}/archive/refs/heads/{GITHUB_BRANCH}.zip"
    req = urllib.request.Request(zip_url, headers={"User-Agent": "WinChess-Updater"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        archive_bytes = resp.read()

    with tempfile.TemporaryDirectory() as tmp_dir:
        with zipfile.ZipFile(io.BytesIO(archive_bytes)) as zf:
            zf.extractall(tmp_dir)

        entries = [os.path.join(tmp_dir, name) for name in os.listdir(tmp_dir)]
        folders = [p for p in entries if os.path.isdir(p)]
        if not folders:
            raise RuntimeError("Архив обновления пуст.")
        src_root = folders[0]

        for root, dirs, files in os.walk(src_root):
            rel_dir = os.path.relpath(root, src_root)
            target_dir = BASE_DIR if rel_dir == "." else os.path.join(BASE_DIR, rel_dir)
            os.makedirs(target_dir, exist_ok=True)

            for fname in files:
                if fname in PROTECTED_FILES:
                    continue
                src_file = os.path.join(root, fname)
                dst_file = os.path.join(target_dir, fname)
                shutil.copy2(src_file, dst_file)


def run_updater(interactive=True):
    local_ver = get_local_version()
    try:
        remote_ver = fetch_remote_version()
    except urllib.error.HTTPError as e:
        msg = f"Не удалось проверить обновления (код ответа: {e.code}).\nПроверьте, что репозиторий опубликован на GitHub."
        return False, msg
    except Exception as e:
        msg = f"Нет связи с сервером обновлений.\nПроверьте подключение к интернету.\n({e})"
        return False, msg

    if parse_version(remote_ver) <= parse_version(local_ver):
        return True, f"У вас уже установлена самая свежая версия ({local_ver})!"

    try:
        download_and_apply_update()
        return True, f"Обновление с версии {local_ver} до {remote_ver} успешно установлено!\nПерезапустите программу, чтобы изменения вступили в силу."
    except Exception as e:
        return False, f"Ошибка при установке обновления: {e}"


if __name__ == "__main__":
    ok, message = run_updater(interactive=True)
    print(message)
    try:
        from PyQt6.QtWidgets import QApplication, QMessageBox
        app = QApplication.instance() or QApplication(sys.argv)
        box = QMessageBox()
        box.setWindowTitle("Обновление WinChess")
        box.setIcon(QMessageBox.Icon.Information if ok else QMessageBox.Icon.Warning)
        box.setText(message)
        box.exec()
    except Exception:
        pass
