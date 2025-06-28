# engine/utils.py

import json
import os
import hashlib
import yaml

def save_json(path, data):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def write_json_human(path, data):
    with open(path, "w",encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def file_hash(path):
    with open(path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()

def agent_seed(master_seed, agent_id):
    combo = f"{master_seed}:{agent_id}".encode("utf-8")
    return int(hashlib.md5(combo).hexdigest()[:8], 16)

def load_yaml(path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)
