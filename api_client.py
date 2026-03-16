
import requests
import json
from typing import Dict, Optional, List
from config import Config

class PromptForgeAPIClient:
    def __init__(self, base_url: str = None, api_key: str = None):
        # Use provided base_url or construct from Config
        self.base_url = base_url.rstrip('/') if base_url else f"http://{Config.API_HOST}:{Config.API_PORT}"
        # Use provided api_key or get from Config
        self.api_key = api_key or Config.OPENAI_API_KEY
        self.session = requests.Session()
        
        if self.api_key:
            self.session.headers.update({'Authorization': f'Bearer {self.api_key}'})
    
    def deploy_workflow(self, workflow_data: Dict) -> Dict:
        """Deploy a workflow to the API server"""
        response = self.session.post(
            f"{self.base_url}/deploy",
            json=workflow_data
        )
        return response.json()
    
    def execute_workflow(self, workflow_id: str, input_data: str, 
                        openai_api_key: str = None) -> Dict:
        """Execute a deployed workflow"""
        # Use provided API key or get from Config
        api_key_to_use = openai_api_key or Config.OPENAI_API_KEY
        
        payload = {
            "workflow_id": workflow_id,
            "input_data": input_data,
            "api_key": api_key_to_use
        }
        
        response = self.session.post(
            f"{self.base_url}/execute/{workflow_id}",
            json=payload
        )
        return response.json()
    
    def list_workflows(self) -> List[Dict]:
        """List all deployed workflows"""
        response = self.session.get(f"{self.base_url}/workflows")
        return response.json()
    
    def undeploy_workflow(self, workflow_id: str) -> Dict:
        """Undeploy a workflow"""
        response = self.session.delete(f"{self.base_url}/workflows/{workflow_id}")
        return response.json()
    
    def health_check(self) -> Dict:
        """Check API health"""
        response = self.session.get(f"{self.base_url}/health")
        return response.json()
