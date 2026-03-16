
import openai
import os

workflow = {
    "name": "first workflow",
    "description": "",
    "nodes": [
        {
            "id": "e55a49aa-ab53-42d7-9508-6741bd68be89",
            "type": "prompt",
            "prompt": "answer this:{input}",
            "model": "gpt-3.5-turbo",
            "temperature": 0.7,
            "max_tokens": 1000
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


if __name__ == "__main__":
    input_text = input("Enter input: ")
    node_outputs = predict({"input": input_text})
    for i, out in enumerate(node_outputs):
        print(f"\nNode {i+1}:")
        print(f"Prompt: {out['prompt']}")
        print(f"Output:\n{out['output']}\n")
