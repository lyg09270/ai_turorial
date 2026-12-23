import json
import os
from urllib.request import Request, urlopen

API_KEY = os.environ["DEEPSEEK_API_KEY"]

body = {
    "model": "deepseek-flash",
    "messages": [
        {"role": "system", "content": "请用一句中文回答。信息不足时请明确说明。"},
        {"role": "user", "content": "我的电脑上有哪些文件？"},
    ],
    "thinking": {"type": "disabled"},
}

request = Request(
    "https://api.deepseek.com/chat/completions",
    headers={
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    },
    data=json.dumps(body).encode("utf-8"),
)

with urlopen(request, timeout=60) as response:
    result = json.load(response)

print(result["choices"][0]["message"]["content"])
