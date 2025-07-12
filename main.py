# main.py -- board-based agent panel + archetypes

import argparse
import asyncio
import os
from pathlib import Path
from engine.agent_manager import load_board_config, get_panel
from engine.controller import run_full_process, load_meta_agent
from engine.utils import load_yaml, file_hash

def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=str, default="run_config.yaml", help="YAML config file")
    parser.add_argument("--max-iter", type=int, default=None)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--verbose", action="store_true", default=False)
    parser.add_argument("--meta-agent", type=str, default="meta_agent.yaml")
    parser.add_argument("--board", type=str, default="agents_board.yaml")
    parser.add_argument("--agent-cap", type=int, default=6)
    parser.add_argument("--board-threshold", type=int, default=2)
    parser.add_argument("--user-agents", type=str, default=None, help="YAML file of initial user agent/archetypes")
    parser.add_argument("--required-archetypes", type=str, default="archetypes.yaml", help="YAML file with required archetypes")
    return parser.parse_args()

async def main():
    args = parse_args()
    config_file = args.config
    if not os.path.isfile(config_file):
        print(f"ERROR: Config file '{config_file}' not found.")
        exit(1)
    config_data = load_yaml(config_file)

    premise = config_data.get("premise")
    process_instruction = config_data.get("process_instruction")
    if not premise or not process_instruction:
        print("ERROR: premise and process_instruction required in config.")
        exit(1)

    max_iter = args.max_iter or config_data.get("max_iter", 5)
    seed = args.seed or config_data.get("seed", 42)
    verbose = args.verbose or config_data.get("verbose", False)
    agent_cap = args.agent_cap
    board_threshold = args.board_threshold
    board_temp = 0.7

    meta_agent = load_meta_agent(args.meta_agent)
    board_members = load_board_config(args.board)

    # Load user agents and required archetypes
    user_agents = []
    if args.user_agents:
        if not os.path.isfile(args.user_agents):
            print(f"ERROR: User agent file '{args.user_agents}' not found.")
            exit(1)
        loaded = load_yaml(args.user_agents)
        if "agents" in loaded:
            user_agents = loaded["agents"]
        else:
            print(f"ERROR: Missing 'agents' key in '{args.user_agents}'")
            exit(1)
    required_archetypes_path = args.required_archetypes
    if not os.path.isfile(required_archetypes_path):
        print(f"ERROR: Archetypes file '{required_archetypes_path}' not found.")
        exit(1)
    req_arch_loaded = load_yaml(required_archetypes_path)
    if "required_archetypes" not in req_arch_loaded:
        print(f"ERROR: Missing 'required_archetypes' in '{required_archetypes_path}'")
        exit(1)
    required_archetypes = req_arch_loaded["required_archetypes"]

    run_id = f"run_01_{file_hash(args.board)[:6]}"
    if verbose:
        print("Building agent panel...", flush=True)
    agents, proposals, panel_log = await get_panel(
        board_members, premise, process_instruction, board_temp, agent_cap, board_threshold,
        user_agents=user_agents,
        required_archetypes=required_archetypes,
        verbose=verbose,
        master_seed=seed
    )
    if verbose:
        print("[Panel chosen]:")
        for a in agents:
            print(f" - {a['name']} (archetype={a.get('archetype')}) — {a['system'][:90]}...")
        print("Proceeding to critique/debate process.", flush=True)
    await run_full_process(
        premise, process_instruction, agents, meta_agent,
        max_iter, run_id, seed, verbose,
        panel_log=panel_log,
        required_archetypes=required_archetypes,
    )
    if verbose:
        print(f"Finished run ({run_id})", flush=True)

if __name__ == "__main__":
    asyncio.run(main())
