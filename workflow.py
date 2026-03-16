from fastapi import FastAPI
from pydantic import BaseModel
import uvicorn
import openai
import os

workflow = {
  "name": "new workflow",
  "description": "",
  "nodes": [
    {
      "id": "b0075c53-9e8d-40ca-9e60-2e1a1f78d14f",
      "type": "prompt",
      "model": "gpt-3.5-turbo",
      "prompt": "answer this {input}",
      "max_tokens": 1000,
      "temperature": 0.7
    },
    {
      "id": "5ac25516-f47a-4994-b8e6-a46ddf9f33de",
      "type": "prompt",
      "model": "gpt-3.5-turbo",
      "prompt": "write email about this {input}",
      "max_tokens": 1000,
      "temperature": 0.7
    },
    {
      "id": "d7afcebc-fd71-43b9-99f1-7bd537ae9c1d",
      "type": "prompt",
      "model": "gpt-3.5-turbo",
      "prompt": "modify this text into a polite way{input}",
      "max_tokens": 1000,
      "temperature": 0.7
    },
    {
      "id": "bad79fca-9616-4040-b8dc-4c8e58f7750d",
      "type": "prompt",
      "model": "gpt-3.5-turbo",
      "prompt": "summarise this text {input}",
      "max_tokens": 1000,
      "temperature": 0.7
    },
    {
      "id": "664ae0bb-a1a8-4bd0-926f-17036e03e3a4",
      "type": "prompt",
      "model": "gpt-3.5-turbo",
      "prompt": "Summarize the following text while preserving key points:\n\n{input}",
      "max_tokens": 1000,
      "temperature": 0.7
    },
    {
      "id": "48ef6f86-a178-42d6-8400-bab131829e8a",
      "type": "prompt",
      "model": "gpt-3.5-turbo",
      "prompt": "Summarize the following text while preserving key points:\n\n{input}",
      "max_tokens": 1000,
      "temperature": 0.7
    }
  ]
}

def predict(x):
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        raise RuntimeError("Set the OPENAI_API_KEY environment variable to run this script.")
    client = openai.OpenAI(api_key=api_key)
    value = x['input'] if isinstance(x, dict) and 'input' in x else x
    outputs = []
    for node in workflow['nodes']:
        if node['type'] == "prompt":
            prompt_string = node['prompt'].format(input=value)
            chat_response = client.chat.completions.create(
                model=node['model'],
                messages=[{"role": "user", "content": prompt_string}],
                max_tokens=node['max_tokens'],
                temperature=node['temperature']
            )
            value = chat_response.choices[0].message.content.strip()
            outputs.append({
                "node_id": node['id'],
                "prompt": node['prompt'],
                "output": value
            })
    return outputs

class InputSchema(BaseModel):
    data: dict

app = FastAPI()
@app.post("/predict")
async def predict_endpoint(payload: InputSchema):
    return {"prediction": predict(payload.data)}

if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000)
