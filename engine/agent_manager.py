# engine/agent_manager.py

import yaml
from engine.gpt import call_gpt
from engine.utils import agent_seed

def load_board_config(path="agents_board.yaml"):
    with open(path, "r") as f:
        return yaml.safe_load(f)["board_members"]

def _deduplicate_agents(agent_list):
    seen = set()
    out = []
    for agent in agent_list:
        k = (agent["name"].lower(), agent.get("archetype", "").lower())
        if k not in seen:
            out.append(agent)
            seen.add(k)
    return out

async def get_panel(board_members, premise, process_instruction, temperature, max_agents, threshold=2,
                    verbose=False, master_seed=None):
    proposals = []
    initial_agents = []
    for bm in board_members:
        agents = await propose_agents(
            bm, premise, process_instruction, temperature, max_agents, seed=master_seed
        )
        valid_agents = []
        for a in agents:
            if "name" in a and "system" in a:
                valid_agents.append(a)
            else:
                if verbose:
                    print(f"Malformed agent from {bm['name']}: ", a)
        if agents:
            proposals.append({"board_member": bm["name"], "agents": valid_agents})
            initial_agents.extend(valid_agents)
    combined_agents = _deduplicate_agents(initial_agents)
    all_candidates = {}
    for prop in proposals:
        for agent in prop["agents"]:
            k = agent["name"].strip().lower()
            if k not in all_candidates:
                all_candidates[k] = {"agent": agent, "proposed_by": [prop["board_member"]]}
            else:
                all_candidates[k]["proposed_by"].append(prop["board_member"])
    selected = [v["agent"] for v in all_candidates.values() if len(v["proposed_by"]) >= threshold]
    combined = _deduplicate_agents(selected + combined_agents)
    panel_log = {
        "board_proposals": proposals,
        "final_panel": combined,
    }
    if len(combined) > max_agents:
        combined = combined[:max_agents]
        if verbose: print(f"Panel truncated to max_agents={max_agents}")
    if verbose:
        print("\nFinal agent panel:")
        for agent in combined:
            print(f"- {agent['name']}")
    return combined, proposals, panel_log

async def propose_agents(board_member, premise, process_instruction, temperature, max_agents, seed=None):
    user_prompt = f"""
    BUSINESS IDEA: {premise}
    PROCESS INSTRUCTION: {process_instruction}
    As {board_member['name']}, propose up to {max_agents} agents for critiquing this idea—
    each with a name, system prompt (one paragraph), and rationale (one line).
    For each agent: object with keys: 'name', 'system', 'rationale'
    Output your answer STRICTLY as a JSON list under the key "panel_agents".
    """
    system_prompt = board_member["system"]
    proposal_seed = agent_seed(seed, board_member["name"]) if seed is not None else None
    result = await call_gpt(system_prompt, user_prompt, temperature=temperature, expect_json=True, seed=proposal_seed)
    return result.get("panel_agents", [])
