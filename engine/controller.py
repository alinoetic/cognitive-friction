# engine/controller.py

import asyncio
from pathlib import Path
from engine.utils import save_json
from engine.gpt import call_gpt
import json

async def run_full_process(premise, process_instruction, agents, max_iter, run_id, master_seed, verbose):
    history = []
    current = premise
    prev_critiques = None

    for iteration in range(max_iter):
        if verbose:
            print(f"\n=== [RUN: {run_id}] Iteration {iteration+1}/{max_iter} ===", flush=True)
        critiques = {}
        # CRITIQUE PHASE
        for agent in agents:
            if verbose:
                print(f"\n[Agent: {agent['name']}] | Phase: CRITIQUE", flush=True)
            user_prompt = (
                f"You are {agent['name']}.\n"
                f"{agent['system']}\n"
                f"Business proposal: {current}\nProcess: {process_instruction}\n"
                f"{'Prev critiques: ' + str(prev_critiques) if prev_critiques else ''}\n"
                "CRITIQUE PHASE: Give all risks (unusual edge cases too). "
                "Output strict JSON: {'critiques':[...]}."
            )
            out = await call_gpt(agent['system'], user_prompt, expect_json=True)
            critiques[agent['name']] = out.get("critiques", [])
            if verbose:
                preview = out.get('critiques', out)
                printable_preview = str(preview)[:180] + ('...' if len(str(preview)) > 180 else '')
                print(f"Output: {printable_preview}", flush=True)
        crossfires = {}
        for agent in agents:
            if verbose:
                print(f"\n[Agent: {agent['name']}] | Phase: CROSSFIRE", flush=True)
            peer_critiques = {k:v for k,v in critiques.items() if k != agent["name"]}
            user_prompt = (
                f"You are {agent['name']}. {agent['system']}\n"
                f"Peer critiques: {peer_critiques}\n"
                f"Your critique: {critiques[agent['name']]}\n"
                "CROSSFIRE PHASE: For each peer, rebut or expand. Output as plaintext."
            )
            crossfire = await call_gpt(agent["system"], user_prompt)
            crossfires[agent['name']] = crossfire
            if verbose:
                printable_preview = crossfire[:180] + ('...' if len(crossfire) > 180 else '')
                print(f"Output: {printable_preview}", flush=True)
        # SYNTHESIS
        if verbose:
            print("\n[SYNTHESIS PHASE]", flush=True)
        user_prompt = (
            "SYNTHESIS PHASE: Based on all critiques and crossfire, output as JSON: "
            "{'refined_idea': ..., 'addressed_risks': [...], 'open_risks': [...], 'progress': ...}."
        )
        synthesis = await call_gpt(
            "Synthesis expert",
            user_prompt + f"\nCritiques: {critiques}\nCrossfires: {crossfires}\n",
            expect_json=True,
        )
        if verbose:
            print(f"Refined Idea: {synthesis.get('refined_idea','')[:120]}", flush=True)
        # HISTORY
        history.append({
            "iteration": iteration+1,
            "critiques": critiques,
            "crossfire": crossfires,
            "synthesis": synthesis,
        })
        current = synthesis.get('refined_idea', current)
        prev_critiques = critiques
    outdir = Path("logs") / run_id
    outdir.mkdir(parents=True, exist_ok=True)
    save_json(outdir/"summary.json", {
        "initial": premise,
        "process_instruction": process_instruction,
        "history": history,
        "final": current,
    })
    if verbose:
        print(f"\nRun {run_id} COMPLETE. Final idea: {current[:180]}", flush=True)
    return history
