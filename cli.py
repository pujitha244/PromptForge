
import click
import json
import os
from pathlib import Path
from openai_manager import OpenAIManager
from api_client import PromptForgeAPIClient
from config import Config

# Initialize Config
Config.initialize()

@click.group()
def cli():
    """PromptForge CLI - Manage workflows from command line"""
    pass

@cli.command()
@click.option('--name', required=True, help='Workflow name')
@click.option('--description', help='Workflow description')
@click.option('--file', help='JSON file with workflow definition')
def create(name, description, file):
    """Create a new workflow"""
    if file:
        with open(file, 'r') as f:
            workflow_data = json.load(f)
    else:
        workflow_data = {
            'name': name,
            'description': description or '',
            'nodes': []
        }
    
    # Save to local file
    workflow_file = f"{name.lower().replace(' ', '_')}.json"
    with open(workflow_file, 'w') as f:
        json.dump(workflow_data, f, indent=2)
    
    click.echo(f"Workflow '{name}' created in {workflow_file}")

@cli.command()
@click.argument('workflow_file')
@click.option('--input-data', required=True, help='Input data for workflow')
@click.option('--api-key', help='OpenAI API key')
def execute(workflow_file, input_data, api_key):
    """Execute a workflow locally"""
    if not api_key:
        api_key = Config.OPENAI_API_KEY
    
    if not api_key:
        click.echo("Error: OpenAI API key required")
        return
    
    # Load workflow
    with open(workflow_file, 'r') as f:
        workflow_data = json.load(f)
    
    # Execute workflow (simplified)
    openai_manager = OpenAIManager(api_key)
    results = openai_manager.execute_workflow(workflow_data['nodes'], input_data)
    
    click.echo("Execution Results:")
    for node_id, result in results.items():
        click.echo(f"\nNode {node_id}:")
        click.echo(f"Output: {result['output']}")

@cli.command()
@click.argument('workflow_file')
@click.option('--server-url', help='PromptForge server URL')
def deploy(workflow_file, server_url):
    """Deploy workflow to PromptForge server"""
    # Use provided server URL or fall back to Config
    server_url = server_url or f"http://{Config.API_HOST}:{Config.API_PORT}"
    with open(workflow_file, 'r') as f:
        workflow_data = json.load(f)
    
    client = PromptForgeAPIClient(server_url)
    result = client.deploy_workflow(workflow_data)
    
    click.echo(f"Deployment result: {result}")

@cli.command()
@click.option('--server-url', help='PromptForge server URL')
def list_deployed(server_url):
    """List deployed workflows"""
    # Use provided server URL or fall back to Config
    server_url = server_url or f"http://{Config.API_HOST}:{Config.API_PORT}"
    client = PromptForgeAPIClient(server_url)
    workflows = client.list_workflows()
    
    click.echo("Deployed Workflows:")
    for workflow in workflows:
        click.echo(f"- {workflow['name']} (ID: {workflow['workflow_id']})")

@cli.command()
@click.argument('template_id')
def delete_template(template_id):
    """Delete a template by ID from both database and template files"""
    import os
    import sys
    import json
    from pathlib import Path
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from template_library import PromptTemplateLibrary
    from config import Config
    
    Config.initialize()
    lib = PromptTemplateLibrary()
    
    # Delete from database
    db_success = lib.delete_template(template_id)
    
    # Delete from template files
    file_success = False
    templates_dir = Path("templates")
    for template_file in templates_dir.glob("*.json"):
        try:
            with open(template_file, 'r') as f:
                data = json.load(f)
            
            if 'templates' in data:
                # Remove template from array if found
                new_templates = [
                    t for t in data['templates']
                    if t.get('id') != template_id
                ]
                
                if len(new_templates) != len(data['templates']):
                    data['templates'] = new_templates
                    with open(template_file, 'w') as f:
                        json.dump(data, f, indent=2)
                    file_success = True
                    
        except Exception as e:
            click.echo(f"Error processing {template_file}: {e}")
    
    if db_success or file_success:
        click.echo(f"Template {template_id} deleted successfully")
    else:
        click.echo(f"Template {template_id} not found")

@cli.command()
@click.argument('template_id')
@click.option('--name', help='New template name')
@click.option('--description', help='New description')
@click.option('--prompt', help='New prompt content')
@click.option('--category', help='New category')
def edit_template(template_id, name, description, prompt, category):
    """Edit an existing template"""
    from template_library import PromptTemplateLibrary
    lib = PromptTemplateLibrary()
    
    # Get current template
    template = lib.get_template(template_id)
    if not template:
        click.echo(f"Template {template_id} not found")
        return
    
    # Update fields if provided
    content = template['content']
    if name:
        content['name'] = name
    if description:
        content['description'] = description
    if prompt:
        content['prompt'] = prompt
    if category:
        content['category'] = category
    
    # Save changes
    if lib.update_template(
        template_id=template_id,
        name=content.get('name', ''),
        description=content.get('description', ''),
        content=content
    ):
        click.echo(f"Template {template_id} updated successfully")
    else:
        click.echo(f"Failed to update template {template_id}")

@cli.command()
@click.argument('workflow_id')
@click.argument('node_id')
@click.option('--prompt', help='New prompt content')
@click.option('--model', help='New model')
@click.option('--temperature', type=float, help='New temperature (0-2)')
@click.option('--max_tokens', type=int, help='New max tokens')
def edit_node(workflow_id, node_id, prompt, model, temperature, max_tokens):
    """Edit a node in a workflow"""
    from workflow_engine import WorkflowEngine
    from database import DatabaseManager
    from openai_manager import OpenAIManager
    
    engine = WorkflowEngine(DatabaseManager(), OpenAIManager(Config.OPENAI_API_KEY))
    
    # Get current workflow
    workflow = engine.db_manager.get_workflow(workflow_id)
    if not workflow:
        click.echo(f"Workflow {workflow_id} not found")
        return
    
    # Find and update node
    updated = False
    nodes = []
    for node in workflow.nodes or []:
        if node.get('id') == node_id:
            if prompt:
                node['prompt'] = prompt
            if model:
                node['model'] = model
            if temperature is not None:
                node['temperature'] = temperature
            if max_tokens is not None:
                node['max_tokens'] = max_tokens
            updated = True
        nodes.append(node)
    
    if not updated:
        click.echo(f"Node {node_id} not found in workflow {workflow_id}")
        return
    
    # Save changes
    if engine.db_manager.update_workflow(workflow_id, nodes=nodes):
        click.echo(f"Node {node_id} updated successfully")
    else:
        click.echo(f"Failed to update node {node_id}")

@cli.command()
@click.argument('name')
@click.option('--description', help='Template description')
@click.option('--prompt', required=True, help='Template prompt content')
@click.option('--category', default='Custom', help='Template category')
def add_template(name, description, prompt, category):
    """Add a custom template"""
    from template_library import PromptTemplateLibrary
    import uuid
    
    lib = PromptTemplateLibrary()
    template_id = str(uuid.uuid4())
    
    template_data = {
        'name': name,
        'description': description or '',
        'prompt': prompt,
        'category': category
    }
    
    if lib.add_custom_template(template_id, template_data):
        click.echo(f"Template {template_id} added successfully")
    else:
        click.echo("Failed to add template")

if __name__ == '__main__':
    cli()