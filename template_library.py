
import os
import json
from typing import Dict, Optional
from database import DatabaseManager, Template

class PromptTemplateLibrary:
    def __init__(self, templates_dir: str = "templates"):
        self.templates_dir = templates_dir
        self.db_manager = DatabaseManager()
        self._ensure_templates_dir()
        self._load_default_templates()
    
    def _ensure_templates_dir(self):
        """Ensure templates directory exists"""
        if not os.path.exists(self.templates_dir):
            os.makedirs(self.templates_dir)
    
    def _load_default_templates(self):
        """Load default templates from files and store in database"""
        if not os.path.exists(self.templates_dir):
            return
        
        for filename in os.listdir(self.templates_dir):
            if filename.endswith('.json'):
                file_path = os.path.join(self.templates_dir, filename)
                try:
                    with open(file_path, 'r') as f:
                        template_data = json.load(f)
                        # Process templates array if it exists
                        if 'templates' in template_data and isinstance(template_data['templates'], list):
                            for template in template_data['templates']:
                                template_id = template.get('id')
                                if template_id:
                                    existing_template = self.db_manager.get_template(template_id)
                                    template_content = {
                                        'id': template_id,
                                        'name': template.get('name', ''),
                                        'category': template.get('category', 'Custom'),
                                        'prompt': template.get('prompt', ''),
                                        'description': template.get('description', '')
                                    }
                                    if existing_template:
                                        # Update existing template
                                        try:
                                            self.db_manager.update_template(
                                                template_id=template_id,
                                                name=template.get('name', ''),
                                                description=template.get('description', ''),
                                                content=template_content
                                            )
                                        except Exception as inner_e:
                                            print(f"Error updating template {template_id}: {inner_e}")
                                    else:
                                        # Create new template
                                        try:
                                            self.db_manager.create_template(
                                                name=template.get('name', ''),
                                                description=template.get('description', ''),
                                                content=template_content
                                            )
                                        except Exception as inner_e:
                                            print(f"Error creating template {template_id}: {inner_e}")
                        # Handle single template format for backward compatibility
                        elif 'id' in template_data:
                            template_id = template_data.get('id')
                            if template_id:
                                existing_template = self.db_manager.get_template(template_id)
                                if existing_template:
                                    try:
                                        self.db_manager.update_template(
                                            template_id=template_id,
                                            name=template_data.get('name', ''),
                                            description=template_data.get('description', ''),
                                            content=template_data
                                        )
                                    except Exception as inner_e:
                                        print(f"Error updating template {template_id}: {inner_e}")
                                else:
                                    try:
                                        self.db_manager.create_template(
                                            name=template_data.get('name', ''),
                                            description=template_data.get('description', ''),
                                            content=template_data
                                        )
                                    except Exception as inner_e:
                                        print(f"Error creating template {template_id}: {inner_e}")
                except Exception as e:
                    print(f"Error loading template {filename}: {e}")
    
    def get_all_templates(self) -> Dict:
        """Get all templates from database"""
        templates = {}
        for template in self.db_manager.get_all_templates():
            # Convert SQLAlchemy object to dictionary
            template_dict = {
                'id': template.id,
                'name': template.name,
                'description': template.description,
                'content': template.content,
                'category': template.content.get('category', 'Custom'),
                'prompt': template.content.get('prompt', '')
            }
            templates[template.id] = template_dict
        return templates
    
    def get_template(self, template_id: str) -> Optional[Dict]:
        """Get a specific template from database"""
        template = self.db_manager.get_template(template_id)
        if template:
            # Convert SQLAlchemy object to dictionary
            return {
                'id': template.id,
                'name': template.name,
                'description': template.description,
                'content': template.content,
                'category': template.content.get('category', 'Custom'),
                'prompt': template.content.get('prompt', '')
            }
        return None
    
    def add_custom_template(self, template_id: str, template_data: Dict) -> bool:
        """Add a custom template to database"""
        template_content = {
            'id': template_id,
            'name': template_data.get('name', ''),
            'category': template_data.get('category', 'Custom'),
            'prompt': template_data.get('prompt', ''),
            'description': template_data.get('description', '')
        }
        
        try:
            print(f"Attempting to create template: {template_content}")  # Debug log
            result = self.db_manager.create_template(
                name=template_content.get('name', ''),
                description=template_content.get('description', ''),
                content=template_content
            )
            print(f"Template creation result: {result}")  # Debug log
            if result is None:
                print("Template creation returned None")  # Debug log
            return result is not None
        except Exception as e:
            print(f"Error creating template {template_id}: {str(e)}")  # More detailed error
            return False
    
    def update_template(self, template_id: str, name: str, description: str, content: Dict) -> bool:
        """Update an existing template in database"""
        # Ensure content has the correct ID
        if 'id' not in content:
            content['id'] = template_id
        
        try:
            result = self.db_manager.update_template(
                template_id=template_id,
                name=name,
                description=description,
                content=content
            )
            return result is not None
        except Exception as e:
            print(f"Error updating template {template_id}: {e}")
            return False
    
    def delete_template(self, template_id: str) -> bool:
        """Delete a template from database"""
        return self.db_manager.delete_template(template_id)
