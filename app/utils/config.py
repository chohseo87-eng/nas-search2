import json
import os

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'config.json')

DEFAULT_CONFIG = {
    "nas_list": [],
    "search": {
        "top_k": 20,
        "keyword_weight": 0.5
    }
}


def load_config() -> dict:
    """config.json을 읽어 반환. 없으면 기본값 반환."""
    path = os.path.normpath(CONFIG_PATH)
    if not os.path.exists(path):
        return DEFAULT_CONFIG.copy()
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return DEFAULT_CONFIG.copy()


def save_config(config: dict):
    """config.json에 저장."""
    path = os.path.normpath(CONFIG_PATH)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


def add_nas(name: str, path: str, username: str = '', password: str = ''):
    config = load_config()
    config.setdefault('nas_list', []).append({
        'name': name,
        'path': path,
        'username': username,
        'password': password
    })
    save_config(config)


def remove_nas(index: int):
    config = load_config()
    nas_list = config.get('nas_list', [])
    if 0 <= index < len(nas_list):
        nas_list.pop(index)
    save_config(config)


def update_nas(index: int, name: str, path: str, username: str = '', password: str = ''):
    config = load_config()
    nas_list = config.get('nas_list', [])
    if 0 <= index < len(nas_list):
        nas_list[index] = {
            'name': name,
            'path': path,
            'username': username,
            'password': password
        }
    save_config(config)


class ConfigManager:
    """main_window.py 등에서 사용하는 config 래퍼 클래스."""

    def __init__(self):
        self._config = load_config()

    def get_nas_list(self) -> list:
        return self._config.get('nas_list', [])

    def get_search_config(self) -> dict:
        return self._config.get('search', {
            'top_k': 20,
            'keyword_weight': 0.5
        })

    def add_nas(self, nas_entry: dict):
        """dict 형태로 NAS 항목을 추가한다."""
        self._config.setdefault('nas_list', []).append(nas_entry)
        save_config(self._config)
        self._config = load_config()

    def remove_nas(self, name_or_index):
        """이름(str) 또는 인덱스(int)로 NAS 항목을 삭제한다."""
        nas_list = self._config.get('nas_list', [])
        if isinstance(name_or_index, int):
            if 0 <= name_or_index < len(nas_list):
                nas_list.pop(name_or_index)
        else:
            self._config['nas_list'] = [
                n for n in nas_list if n.get('name') != name_or_index
            ]
        save_config(self._config)
        self._config = load_config()

    def update_nas(self, index: int, nas_entry: dict):
        """인덱스 위치의 NAS 항목을 교체한다."""
        nas_list = self._config.get('nas_list', [])
        if 0 <= index < len(nas_list):
            nas_list[index] = nas_entry
        save_config(self._config)
        self._config = load_config()

    def reload(self):
        self._config = load_config()
