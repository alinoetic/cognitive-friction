# main.py -- rough prototype, single-agent critique loop

import asyncio
from engine.gpt import call_gpt
from engine.utils import load_yaml

config = load_yaml("run_config.yaml")
premise = config["premise"]
process_instruction = config["process_instruction"]
max_iter = config.get("max_iter", 3)

SYSTEM = (
    "You are a rigorous adversarial critic. "
    "Identify all risks, edge cases, and failure modes for the following business idea. "
    "Be thorough and specific."
)

async def main():
    current = premise
    for i in range(max_iter):
        print(f"\n=== Iteration {i+1}/{max_iter} ===")
        user_prompt = (
            f"Business proposal: {current}\n"
            f"Process: {process_instruction}\n"
            "Give all risks and critiques."
        )
        result = await call_gpt(SYSTEM, user_prompt)
        print(result)
        current = result

if __name__ == "__main__":
    asyncio.run(main())
