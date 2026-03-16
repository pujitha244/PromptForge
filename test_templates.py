import os
import json
from template_library import PromptTemplateLibrary

def print_template_categories():
    """Print all template categories and count templates in each category"""
    template_library = PromptTemplateLibrary()
    templates = template_library.get_all_templates()
    
    # Group templates by category
    categories = {}
    for template_id, template in templates.items():
        category = template.get('content', {}).get('category', 'Unknown')
        if category not in categories:
            categories[category] = []
        categories[category].append(template)
    
    # Print categories and counts
    print(f"\nFound {len(templates)} templates across {len(categories)} categories:\n")
    for category, templates_list in sorted(categories.items()):
        print(f"{category}: {len(templates_list)} templates")
        for template in templates_list:
            print(f"  - {template.get('content', {}).get('name', 'Unnamed')}")
        print()

def list_template_files():
    """List all template files in the templates directory"""
    templates_dir = "templates"
    if not os.path.exists(templates_dir):
        print(f"Templates directory '{templates_dir}' does not exist.")
        return
    
    print(f"\nTemplate files in '{templates_dir}':\n")
    for filename in sorted(os.listdir(templates_dir)):
        if filename.endswith('.json'):
            file_path = os.path.join(templates_dir, filename)
            try:
                with open(file_path, 'r') as f:
                    data = json.load(f)
                    template_count = len(data.get('templates', [])) if 'templates' in data else 1
                    print(f"{filename}: {template_count} templates")
            except Exception as e:
                print(f"{filename}: Error - {e}")

def main():
    print("\n===== Template Library Test =====\n")
    list_template_files()
    print_template_categories()
    print("\n===== Test Complete =====\n")

if __name__ == "__main__":
    main()