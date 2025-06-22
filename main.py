# main.py -- multi-agent debate

import asyncio
import sys
from engine.controller import run_full_process
from engine.utils import load_yaml

async def main():
    if len(sys.argv) < 2:
        print("Usage: python main.py <agents.yaml>")
        exit(1)
    agents_path = sys.argv[1]
    agents_data = load_yaml(agents_path)
    agents = agents_data["agents"]

    config = load_yaml("run_config.yaml")
    premise = config["premise"]
    process_instruction = config["process_instruction"]
    max_iter = config.get("max_iter", 3)
    seed = config.get("seed", 42)
    verbose = config.get("verbose", False)

    run_id = "run_01"
    await run_full_process(premise, process_instruction, agents, max_iter, run_id, seed, verbose)

if __name__ == "__main__":
    asyncio.run(main())
