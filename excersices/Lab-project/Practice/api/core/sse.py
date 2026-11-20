import json
from typing import Any

def sse(event: dict[str, Any])->str:
    return f"data: {json.dumps(event,ensure_ascii=False)} \n\n"