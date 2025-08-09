# engine/utils.py

import json
import tempfile
import os
import hashlib
import logging
import yaml, re

def atomic_write_json(path, data):
    # switched to atomic writes after corrupted json on a crash
    tmp = tempfile.NamedTemporaryFile('w', delete=False, dir=os.path.dirname(path), encoding="utf-8")
    try:
        json.dump(data, tmp, indent=2, ensure_ascii=False)
        tmp.flush()
        os.fsync(tmp.fileno())
        tmp.close()
        os.replace(tmp.name, path)
    finally:
        if os.path.exists(tmp.name): os.remove(tmp.name)

def write_json_human(path, data):
    with open(path, "w",encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def file_hash(path):
    with open(path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()

def agent_seed(master_seed, agent_id):
    combo = f"{master_seed}:{agent_id}".encode("utf-8")
    return int(hashlib.md5(combo).hexdigest()[:8], 16)

def log_exception(logfile, e):
    import traceback
    with open(logfile, "a", encoding="utf-8") as f:
        f.write(traceback.format_exc())

def validate_agents_config(config_path="agents.yaml"):
    REQUIRED_AGENT_FIELDS = {"name", "system"}
    with open(config_path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    for agent in data.get("agents", []):
        missing = REQUIRED_AGENT_FIELDS - set(agent)
        if missing:
            raise ValueError(f"Agent missing fields: {missing}")

def load_yaml(path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def prompt_user_for_answers(pending_questions, verbose=True):
    print("\n=== AGENTS REQUEST INFORMATION FROM THE USER ===")
    answers = {}
    for i, q in enumerate(pending_questions, 1):
        print(f"[{i}] {q['question']} (from {q['agent']})")
        answer = input("> Your answer (leave blank for 'Unknown'): ").strip()
        answers[q['id']] = answer if answer else "Unknown"
    print("[End of user Q&A. Questions and answers logged.]\n")
    return answers
