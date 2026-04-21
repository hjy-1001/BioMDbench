import os
import subprocess
import base64
import openai
from config import BASE_URL, OPENAI_API_KEY, VISION_MODEL_NAME, requesty_api, requesty_base_url, Judge_model
        
vision_client = openai.OpenAI(
        base_url=requesty_base_url, 
        api_key=requesty_api,
    )

resp = vision_client.chat.completions.create(
    model=Judge_model, 
    messages=[{'role': "system", 
                "content": [
                    {"type": "text", "text": "你好"}
                ]}],
    max_tokens=16384
)

print(resp)