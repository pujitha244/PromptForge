from database import DatabaseManager
import json

def update_templates():
    db = DatabaseManager()
    
    # Template IDs from workflow_templates.json
    template_ids = [
        "summarization",
        "tone_professional", 
        "rewriting",
        "translation",
        "simplify_english"
    ]
    
    for template_id in template_ids:
        template = db.get_template(template_id)
        if template:
            content = template.content
            if 'prompt' in content:
                # Ensure prompt uses {input} instead of {text}
                content['prompt'] = content['prompt'].replace('{text}', '{input}')
                
                # Update the template
                db.update_template(
                    template_id=template_id,
                    name=template.name,
                    description=template.description,
                    content=content
                )
                print(f"Updated template: {template_id}")
            else:
                print(f"No prompt found in template: {template_id}")
        else:
            print(f"Template not found: {template_id}")

if __name__ == "__main__":
    update_templates()