
import os
import subprocess
import base64
import openai
def Judge_Agent(prompt: str) -> str:
    '''
    使用Agent对回答内容进行判断。

    params:
    answer: the answer to be judged
    prompt: the prompt passed to the LLM.
    '''
    from config import BASE_URL, OPENAI_API_KEY, VISION_MODEL_NAME
        
    vision_client = openai.OpenAI(
            base_url=BASE_URL, 
            api_key=OPENAI_API_KEY,
        )

    resp = vision_client.chat.completions.create(
        model=VISION_MODEL_NAME, 
        messages=[{'role': "system", 
                   "content": [
                       {"type": "text", "text": prompt}
                   ]}],
        max_tokens=16384
    )
    return resp.choices[0].message.content

if __name__ == "__main__":
    test = Judge_Agent("你好")
    print(test)