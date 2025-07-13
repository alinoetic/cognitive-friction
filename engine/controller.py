# engine/controller.py

import asyncio
from pathlib import Path
from engine.utils import atomic_write_json
from engine.gpt_api import call_gpt
from engine.utils import agent_seed
import yaml
import json

def load_meta_agent(config_path="meta_agent.yaml"):
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)["meta_agent"]

async def run_full_process(
    premise, process_instruction, agents, meta_agent, max_iter, run_id, master_seed, verbose,
    panel_log=None, required_archetypes=None
):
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
            agent_specific_seed = agent_seed(master_seed, agent['name'])
            out = await call_gpt(agent['system'], user_prompt, seed=agent_specific_seed, expect_json=True)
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
            crossfire_seed = agent_seed(master_seed, f"{agent['name']}_crossfire")
            crossfire = await call_gpt(agent["system"], user_prompt, seed=crossfire_seed)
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
        synthesis_seed = agent_seed(master_seed, f"{agent['name']}_synthesis")
        synthesis = await call_gpt(
            "Synthesis expert",
            user_prompt + f"\nCritiques: {critiques}\nCrossfires: {crossfires}\n",
            expect_json=True,
            seed=synthesis_seed,
        )
        if verbose:
            print(f"Refined Idea: {synthesis.get('refined_idea','')[:120]}", flush=True)
        # META-AGENT
        if verbose:
            print("[META-AGENT PHASE]", flush=True)
        meta_user_prompt = (
            "Meta-decision: Based on all critiques and progress so far:\n"
            "- Are new objections emerging?\n"
            "- Is the panel converging or spinning?\n"
            "Output strict JSON: {'halt': true/false, 'rationale': '...'}"
        )
        meta_decision = await call_gpt(
            meta_agent['system'],
            meta_user_prompt + f"\nCritiques: {critiques}\n",
            expect_json=True,
            seed=master_seed+3,
        )
        if verbose:
            print(f"META-AGENT DECISION: {'HALT' if meta_decision.get('halt') else 'CONTINUE'}; RATIONALE: {meta_decision.get('rationale','NO RATIONALE')}", flush=True)
        # HISTORY
        history.append({
            "iteration": iteration+1,
            "critiques": critiques,
            "crossfire": crossfires,
            "synthesis": synthesis,
            "meta_decision": meta_decision,
        })
        current = synthesis.get('refined_idea', current)
        prev_critiques = critiques
        if meta_decision.get('halt'):
            if verbose:
                print(f"\n[Exhaustion detected at iteration {iteration+1}], process halts.", flush=True)
            break
    outdir = Path("logs") / run_id
    outdir.mkdir(parents=True, exist_ok=True)
    atomic_write_json(outdir/"summary.json", {
        "initial": premise,
        "process_instruction": process_instruction,
        "panel_log": panel_log,
        "history": history,
        "final": current,
    })
    if verbose:
        print(f"\nRun {run_id} COMPLETE. Final idea: {current[:180]}", flush=True)
    return history
