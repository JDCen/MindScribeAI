import asyncio
import os
from dotenv import load_dotenv
from openai import AsyncAzureOpenAI

load_dotenv()

async def main():
    client = AsyncAzureOpenAI(
        azure_endpoint=os.environ["AZURE_AI_FOUNDRY_ENDPOINT"].split("/openai")[0],
        api_key=os.environ["AZURE_AI_FOUNDRY_KEY"],
        api_version=os.environ.get("AZURE_AI_FOUNDRY_API_VERSION", "2024-10-21"),
    )
    r = await client.chat.completions.create(
        model=os.environ["AZURE_AI_FOUNDRY_EXPERT_MODEL"],
        messages=[{"role": "user", "content": "Responde solo: OK"}],
        max_completion_tokens=50,
    )
    print(r.choices[0].message.content)

asyncio.run(main())