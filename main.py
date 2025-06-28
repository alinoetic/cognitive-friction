# main.py -- board-based agent panel + meta-agent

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

    run_id = f"run_01_{file_hash(args.board)[:6]}"
    if verbose:
        print("Building agent panel...", flush=True)
    agents, proposals, panel_log = await get_panel(
        board_members, premise, process_instruction, board_temp, agent_cap, board_threshold,
        verbose=verbose,
        master_seed=seed
    )
    if verbose:
        print("[Panel chosen]:")
        for a in agents:
            print(f" - {a['name']} — {a['system'][:90]}...")
        print("Proceeding to critique/debate process.", flush=True)
    await run_full_process(
        premise, process_instruction, agents, meta_agent,
        max_iter, run_id, seed, verbose,
        panel_log=panel_log,
    )
    if verbose:
        print(f"Finished run ({run_id})", flush=True)

if __name__ == "__main__":
    asyncio.run(main())
