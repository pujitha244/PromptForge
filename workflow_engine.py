
from typing import Dict, List, Optional, Union
import logging
import uuid
from database import DatabaseManager, Workflow
from openai_manager import OpenAIManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WorkflowEngine:
    def __init__(self, db_manager: DatabaseManager, openai_manager: OpenAIManager):
        try:
            self.db_manager = db_manager
            self.openai_manager = openai_manager
            logger.info("WorkflowEngine initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize WorkflowEngine: {e}")
            raise

    @property
    def workflows(self) -> Dict[str, Dict]:
        """Get all workflows from the database"""
        try:
            workflows_list = self.db_manager.get_all_workflows()
            return {w.id: {'name': w.name, 'description': w.description, 'nodes': w.nodes} 
                    for w in workflows_list}
        except Exception as e:
            logger.error(f"Error retrieving workflows: {e}")
            return {}

    def validate_node(self, node: Dict) -> bool:
        """Validate a workflow node's structure and content"""
        required_fields = ['id', 'prompt']
        for field in required_fields:
            if field not in node:
                logger.error(f"Missing required field: {field}")
                return False

        # Validate optional fields if present
        if 'model' in node and not isinstance(node['model'], str):
            logger.error("Model must be a string")
            return False
        if 'temperature' in node:
            try:
                temp = float(node['temperature'])
                if temp < 0 or temp > 2:
                    logger.error("Temperature must be between 0 and 2")
                    return False
            except ValueError:
                logger.error("Temperature must be a number")
                return False
        if 'max_tokens' in node:
            try:
                tokens = int(node['max_tokens'])
                if tokens < 1:
                    logger.error("max_tokens must be positive")
                    return False
            except ValueError:
                logger.error("max_tokens must be an integer")
                return False

        return True

    def create_workflow(self, name: str, description: str, nodes: List[Dict]) -> Optional[Workflow]:
        """Create a new workflow with validation"""
        try:
            # Validate input parameters
            if not name or not isinstance(name, str):
                raise ValueError("Name must be a non-empty string")
            if not isinstance(description, str):
                raise ValueError("Description must be a string")
            if not isinstance(nodes, list):
                raise ValueError("Nodes must be a list")

            # Validate each node if nodes list is not empty
            if nodes:
                for node in nodes:
                    if not self.validate_node(node):
                        raise ValueError(f"Invalid node configuration: {node}")

            workflow = self.db_manager.create_workflow(name, description, nodes)
            logger.info(f"Successfully created workflow: {name}")
            return workflow

        except ValueError as e:
            logger.error(f"Validation error in create_workflow: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error in create_workflow: {e}")
            raise

    def update_workflow(self, workflow_id: str, name: str = None, 
                       description: str = None, nodes: List[Dict] = None) -> Optional[Workflow]:
        """Update an existing workflow with validation"""
        try:
            # Validate workflow existence
            existing_workflow = self.db_manager.get_workflow(workflow_id)
            if not existing_workflow:
                raise ValueError(f"Workflow not found: {workflow_id}")

            # Validate update parameters
            if name is not None and not isinstance(name, str):
                raise ValueError("Name must be a string")
            if description is not None and not isinstance(description, str):
                raise ValueError("Description must be a string")
            if nodes is not None:
                if not isinstance(nodes, list):
                    raise ValueError("Nodes must be a list")
                for node in nodes:
                    if not self.validate_node(node):
                        raise ValueError(f"Invalid node configuration: {node}")

            workflow = self.db_manager.update_workflow(
                workflow_id, name, description, nodes)
            logger.info(f"Successfully updated workflow: {workflow_id}")
            return workflow

        except ValueError as e:
            logger.error(f"Validation error in update_workflow: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error in update_workflow: {e}")
            raise

    def delete_workflow(self, workflow_id: str) -> bool:
        """Delete a workflow"""
        try:
            # Validate workflow existence
            if not self.db_manager.get_workflow(workflow_id):
                raise ValueError(f"Workflow not found: {workflow_id}")

            success = self.db_manager.delete_workflow(workflow_id)
            if success:
                logger.info(f"Successfully deleted workflow: {workflow_id}")
            return success

        except ValueError as e:
            logger.error(f"Validation error in delete_workflow: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error in delete_workflow: {e}")
            raise

    def add_node(self, workflow_id: str, node_type: str, prompt: str, model: str, 
                 temperature: float = 0.7, max_tokens: int = 1000) -> str:
        """Add a new node to an existing workflow"""
        try:
            # Validate input parameters
            if not workflow_id or not isinstance(workflow_id, str):
                raise ValueError("workflow_id must be a non-empty string")
            if not prompt or not isinstance(prompt, str):
                raise ValueError("prompt must be a non-empty string")
            if not model or not isinstance(model, str):
                raise ValueError("model must be a non-empty string")
            if not isinstance(temperature, (int, float)):
                raise ValueError("temperature must be a number")
            if not isinstance(max_tokens, int):
                raise ValueError("max_tokens must be an integer")

            # Get workflow from database
            workflow = self.db_manager.get_workflow(workflow_id)
            if not workflow:
                raise ValueError(f"Workflow not found: {workflow_id}")

            # Create new node
            node_id = str(uuid.uuid4())
            new_node = {
                'id': node_id,
                'type': node_type,
                'prompt': prompt,
                'model': model,
                'temperature': temperature,
                'max_tokens': max_tokens
            }

            # Add node to workflow
            current_nodes = workflow.nodes.copy() if workflow.nodes else []
            current_nodes.append(new_node)

            # Update workflow with new node
            self.db_manager.update_workflow(workflow_id, nodes=current_nodes)
            logger.info(f"Successfully added node to workflow: {workflow_id}")
            return node_id

        except ValueError as e:
            logger.error(f"Validation error in add_node: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error in add_node: {e}")
            raise

    def execute_workflow(self, workflow_id: str, input_data: str) -> Dict:
        """Execute a workflow with input validation and error handling"""
        try:
            # Validate input parameters
            if not workflow_id or not isinstance(workflow_id, str):
                raise ValueError("workflow_id must be a non-empty string")
            if not input_data or not isinstance(input_data, str):
                raise ValueError("input_data must be a non-empty string")

            # Get workflow from database
            workflow = self.db_manager.get_workflow(workflow_id)
            if not workflow:
                raise ValueError(f"Workflow not found: {workflow_id}")

            # Execute workflow
            results = self.openai_manager.execute_workflow(workflow.nodes, input_data)
            
            # Update workflow execution history or metrics if needed
            # self.db_manager.update_workflow_metrics(workflow_id, results)
            
            logger.info(f"Successfully executed workflow: {workflow_id}")
            return results

        except ValueError as e:
            logger.error(f"Validation error in execute_workflow: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error in execute_workflow: {e}")
            raise

    def delete_node(self, workflow_id: str, node_id: str) -> bool:
        """Delete a node from workflow"""
        try:
            # Validate input parameters
            if not workflow_id or not isinstance(workflow_id, str):
                raise ValueError("workflow_id must be a non-empty string")
            if not node_id or not isinstance(node_id, str):
                raise ValueError("node_id must be a non-empty string")

            # Get workflow from database
            workflow = self.db_manager.get_workflow(workflow_id)
            if not workflow:
                raise ValueError(f"Workflow not found: {workflow_id}")

            # Remove node
            new_nodes = [n for n in workflow.nodes if n['id'] != node_id]
            if len(new_nodes) == len(workflow.nodes):
                raise ValueError(f"Node not found: {node_id}")

            # Update workflow
            self.db_manager.update_workflow(workflow_id, nodes=new_nodes)
            logger.info(f"Successfully deleted node {node_id} from workflow {workflow_id}")
            return True

        except ValueError as e:
            logger.error(f"Validation error in delete_node: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error in delete_node: {e}")
            raise

    def update_node(self, workflow_id: str, node_id: str, updates: dict) -> bool:
        """Update a node in workflow"""
        try:
            # Validate input parameters
            if not workflow_id or not isinstance(workflow_id, str):
                raise ValueError("workflow_id must be a non-empty string")
            if not node_id or not isinstance(node_id, str):
                raise ValueError("node_id must be a non-empty string")
            if not updates or not isinstance(updates, dict):
                raise ValueError("updates must be a non-empty dictionary")

            # Get workflow from database
            workflow = self.db_manager.get_workflow(workflow_id)
            if not workflow:
                raise ValueError(f"Workflow not found: {workflow_id}")

            # Find and update node
            updated = False
            new_nodes = []
            for node in workflow.nodes:
                if node['id'] == node_id:
                    # Validate updates don't break node structure
                    if 'prompt' in updates and not isinstance(updates['prompt'], str):
                        raise ValueError("Prompt must be a string")
                    if 'model' in updates and not isinstance(updates['model'], str):
                        raise ValueError("Model must be a string")
                    
                    new_node = {**node, **updates}
                    if not self.validate_node(new_node):
                        raise ValueError("Updated node configuration is invalid")
                    new_nodes.append(new_node)
                    updated = True
                else:
                    new_nodes.append(node)

            if not updated:
                raise ValueError(f"Node not found: {node_id}")

            # Update workflow
            self.db_manager.update_workflow(workflow_id, nodes=new_nodes)
            logger.info(f"Successfully updated node {node_id} in workflow {workflow_id}")
            return True

        except ValueError as e:
            logger.error(f"Validation error in update_node: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error in update_node: {e}")
            raise
