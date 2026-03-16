import requests
import json
import sys

# Base URL for the API
BASE_URL = "http://localhost:8000"

def test_get_all_templates():
    """Test getting all templates"""
    print("\nTesting GET /templates")
    response = requests.get(f"{BASE_URL}/templates")
    if response.status_code == 200:
        templates = response.json()
        print(f"Success! Found {len(templates)} templates")
        # Print template categories
        categories = {}
        for template_id, template in templates.items():
            category = template['content'].get('category', 'Uncategorized')
            if category not in categories:
                categories[category] = 0
            categories[category] += 1
        
        print("\nTemplate categories:")
        for category, count in categories.items():
            print(f"  - {category}: {count} templates")
    else:
        print(f"Error: {response.status_code} - {response.text}")

def test_get_template(template_id):
    """Test getting a specific template"""
    print(f"\nTesting GET /templates/{template_id}")
    response = requests.get(f"{BASE_URL}/templates/{template_id}")
    if response.status_code == 200:
        template = response.json()
        print(f"Success! Found template: {template['name']}")
        print(f"Description: {template['description']}")
        print(f"Content: {json.dumps(template['content'], indent=2)}")
    else:
        print(f"Error: {response.status_code} - {response.text}")

def test_create_template():
    """Test creating a new template"""
    print("\nTesting POST /templates")
    new_template = {
        "id": "test_template",
        "name": "Test Template",
        "description": "A test template created via API",
        "content": {
            "id": "test_template",
            "name": "Test Template",
            "category": "Test",
            "description": "A test template created via API",
            "prompt": "This is a test prompt with {parameter} as a parameter."
        }
    }
    
    response = requests.post(f"{BASE_URL}/templates", json=new_template)
    if response.status_code == 200:
        result = response.json()
        print(f"Success! {result['message']}")
        return new_template["id"]
    else:
        print(f"Error: {response.status_code} - {response.text}")
        return None

def test_update_template(template_id):
    """Test updating a template"""
    print(f"\nTesting PUT /templates/{template_id}")
    updated_template = {
        "name": "Updated Test Template",
        "description": "An updated test template",
        "content": {
            "id": template_id,
            "name": "Updated Test Template",
            "category": "Test",
            "description": "An updated test template",
            "prompt": "This is an updated test prompt with {parameter} as a parameter."
        }
    }
    
    response = requests.put(f"{BASE_URL}/templates/{template_id}", json=updated_template)
    if response.status_code == 200:
        result = response.json()
        print(f"Success! {result['message']}")
    else:
        print(f"Error: {response.status_code} - {response.text}")

def test_delete_template(template_id):
    """Test deleting a template"""
    print(f"\nTesting DELETE /templates/{template_id}")
    response = requests.delete(f"{BASE_URL}/templates/{template_id}")
    if response.status_code == 200:
        result = response.json()
        print(f"Success! {result['message']}")
    else:
        print(f"Error: {response.status_code} - {response.text}")

def main():
    print("===== Template API Test =====\n")
    
    # Test getting all templates
    test_get_all_templates()
    
    # Test getting a specific template (using a known template ID)
    test_get_template("code_review")
    
    # Test creating a new template
    created_template_id = test_create_template()
    
    if created_template_id:
        # Test getting the newly created template
        test_get_template(created_template_id)
        
        # Test updating the template
        test_update_template(created_template_id)
        
        # Test getting the updated template
        test_get_template(created_template_id)
        
        # Test deleting the template
        test_delete_template(created_template_id)
    
    print("\n===== Test Complete =====")

if __name__ == "__main__":
    main()