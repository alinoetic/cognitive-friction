# engine/gpt_api.py
# openai async calls

import os
import json
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()
client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini") # update as needed

def force_json_instruction(prompt) -> str:
    # force json output
    return (
        prompt.strip() + "\n\n"
        "OUTPUT INSTRUCTIONS: Output ONLY a valid JSON object. "
        "Do NOT include markdown/codefences, preamble, or explanation. "
        "If you do not output valid JSON, your work will be discarded. "
        "This instruction is mandatory."
    )

async def call_gpt(
    system_prompt,
    user_prompt,
    temperature=0.7,
    seed=None,
    max_tokens=1024,
    expect_json=False
):
    user_message = user_prompt
    use_response_format = {}
    if expect_json:
        user_message = force_json_instruction(user_prompt)
        use_response_format = {"type": "json_object"}
    response = await client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ],
        temperature=temperature,
        max_tokens=max_tokens,
        seed=seed,
        **({"response_format": use_response_format} if expect_json else {})
    )
    resp = response.choices[0].message.content.strip()
    if expect_json:
        return json.loads(resp)
    return resp
