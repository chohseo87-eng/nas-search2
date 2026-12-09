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
