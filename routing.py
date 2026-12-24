"""Free-only cloud review with an optional local fallback."""
import asyncio
import re
from aiohttp import ClientError, ClientTimeout

DEFAULTS = 'qwen/qwen3-coder:free,nvidia/nemotron-3-ultra-550b-a55b:free'
POOL = 'openrouter/free'
CLOUD = 'https://openrouter.ai/api/v1/chat/completions'
LOCAL = 'http://127.0.0.1:11434/api/chat'
SECRET = re.compile(r'(?i)(?:sk-|nvapi-|gsk_|gh[pousr]_|github_pat_|AIza)[\w-]{15,}|'
                    r'-----BEGIN [\w ]*PRIVATE KEY|(?:api[_-]?key|token|password|secret)\s*[:=]\s*\S+')


def order(config=DEFAULTS):
    models = []
    for item in config.split(','):
        item = item.strip()
        if not item or item == POOL:
            continue
        if not re.fullmatch(r'[\w.-]+/[\w.-]+:free', item, re.ASCII):
            raise ValueError('Use only provider/model:free slugs.')
        if item not in models:
            models.append(item)
    return models + [POOL]


def cloud_payload(model, messages):
    if model not in order(model):
        raise ValueError('Unsupported model')
    return dict(model=model, messages=messages, max_tokens=1024, stream=False,
                provider={'max_price': {'prompt': 0, 'completion': 0, 'request': 0}})


async def generate(client, messages, key='', local='', models=None):
    for name in (models or order()) if key else []:
        payload = cloud_payload(name, messages)
        try:
            async with client.post(CLOUD, json=payload, allow_redirects=False,
                                   headers={'Authorization': 'Bearer '+key},
                                   timeout=ClientTimeout(total=30)) as res:
                if res.status in (401, 402, 403, 429):
                    break
                if res.status != 200:
                    continue
                data = await res.json()
                text = data['choices'][0]['message']['content']
                if isinstance(text, str) and text.strip():
                    used = str(data.get('model') or name)
                    return (used+'\n'+text).replace(key, '[redacted]')[:6200]
        except (ClientError, asyncio.TimeoutError, ValueError, IndexError, KeyError, TypeError):
            continue
    if local and not re.search(r'cloud|https?://', local, re.I):
        try:
            async with client.post(LOCAL, json=dict(model=local, messages=messages,
                                   stream=False, options={'num_predict': 512}),
                                   allow_redirects=False) as res:
                if res.status == 200:
                    text = (await res.json())['message']['content']
                    if isinstance(text, str) and text.strip():
                        return 'Ollama · '+local+'\n'+text[:6000]
        except (ClientError, asyncio.TimeoutError, ValueError, KeyError, TypeError):
            pass
    return None
