from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import openai
from typing import Dict, List
import uvicorn
from config import Config
from template_library import PromptTemplateLibrary
from database import DatabaseManager

app = FastAPI(title="PromptForge Deployment API", version="1.0.0")

# Pydantic models defined at the top, before usage in routes
class WorkflowExecutionRequest(BaseModel):
    workflow_id: str
    input_data: str
    api_key: str

class WorkflowExecutionResponse(BaseModel):
    workflow_id: str
    results: Dict
    final_output: str
    execution_time: float

class WorkflowDeployment(BaseModel):
    workflow_id: str
    name: str
    description: str
    nodes: List[Dict]
    status: str = "active"

class InvitationCreate(BaseModel):
    team_id: str
    email: str
    role: str

class InvitationAccept(BaseModel):
    token: str
    user_id: str

class TemplateBase(BaseModel):
    name: str
    description: str
    content: Dict

class TemplateCreate(TemplateBase):
    id: str

class TemplateResponse(TemplateBase):
    id: str

# In-memory storage for deployed workflows
deployed_workflows: Dict[str, WorkflowDeployment] = {}

# Initialize database and template library
db_manager = DatabaseManager()
db_manager.init_db()
template_library = PromptTemplateLibrary(templates_dir=Config.TEMPLATES_DIR)

@app.post("/deploy", response_model=Dict[str, str])
async def deploy_workflow(workflow: WorkflowDeployment):
    """Deploy a workflow for execution"""
    deployed_workflows[workflow.workflow_id] = workflow
    return {
        "message": f"Workflow '{workflow.name}' deployed successfully",
        "workflow_id": workflow.workflow_id,
        "endpoint": f"/execute/{workflow.workflow_id}"
    }

@app.post("/execute/{workflow_id}", response_model=WorkflowExecutionResponse)
async def execute_deployed_workflow(workflow_id: str, request: WorkflowExecutionRequest):
    """Execute a deployed workflow"""
    if workflow_id not in deployed_workflows:
        raise HTTPException(status_code=404, detail="Workflow not found")

    workflow = deployed_workflows[workflow_id]
    client = openai.OpenAI(api_key=request.api_key)

    import time
    start_time = time.time()

    current_input = request.input_data
    results = {}

    try:
        for node in workflow.nodes:
            prompt = node['prompt'].replace('{input}', current_input)
            response = client.chat.completions.create(
                model=node['model'],
                messages=[{"role": "user", "content": prompt}],
                temperature=node['temperature'],
                max_tokens=node['max_tokens']
            )

            result = response.choices[0].message.content
            results[node['id']] = result
            current_input = result

        execution_time = time.time() - start_time

        return WorkflowExecutionResponse(
            workflow_id=workflow_id,
            results=results,
            final_output=current_input,
            execution_time=execution_time
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/workflows", response_model=List[WorkflowDeployment])
async def list_deployed_workflows():
    """List all deployed workflows"""
    return list(deployed_workflows.values())

@app.delete("/workflows/{workflow_id}")
async def undeploy_workflow(workflow_id: str):
    """Remove a deployed workflow"""
    if workflow_id not in deployed_workflows:
        raise HTTPException(status_code=404, detail="Workflow not found")

    workflow_name = deployed_workflows[workflow_id].name
    del deployed_workflows[workflow_id]

    return {"message": f"Workflow '{workflow_name}' undeployed successfully"}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "deployed_workflows": len(deployed_workflows)}

# Invitation API endpoints
@app.post("/invitations", response_model=Dict[str, str])
async def create_invitation(invitation: InvitationCreate):
    """Create a new team invitation"""
    try:
        token = db_manager.create_invitation(
            invitation.team_id,
            invitation.email,
            invitation.role
        )
        if not token:
            raise HTTPException(status_code=400, detail="Failed to create invitation")
        return {
            "message": "Invitation created successfully",
            "token": token,
            "accept_url": f"http://{Config.API_HOST}:{Config.API_PORT}/accept-invite?token={token}"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/accept-invite", response_model=Dict[str, str])
async def accept_invitation(request: InvitationAccept):
    """Accept a team invitation"""
    try:
        if db_manager.accept_invitation(request.token, request.user_id):
            return {"message": "Successfully joined the team"}
        raise HTTPException(status_code=400, detail="Invalid or expired invitation")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/invitations/{token}", response_model=Dict[str, str])
async def get_invitation(token: str):
    """Get invitation details"""
    try:
        invitation = db_manager.get_invitation(token)
        if not invitation:
            raise HTTPException(status_code=404, detail="Invitation not found")
        return invitation
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Template API endpoints
@app.get("/templates", response_model=Dict[str, TemplateResponse])
async def get_all_templates():
    """Get all templates"""
    try:
        templates = template_library.get_all_templates()
        return templates
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/templates/{template_id}", response_model=TemplateResponse)
async def get_template(template_id: str):
    """Get a specific template"""
    try:
        template = template_library.get_template(template_id)
        if not template:
            raise HTTPException(status_code=404, detail="Template not found")
        return template
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/templates", response_model=Dict[str, str])
async def create_template(template: TemplateCreate):
    """Create a new template"""
    try:
        template_data = {
            "id": template.id,
            "name": template.name,
            "description": template.description,
            "content": template.content
        }
        success = template_library.add_custom_template(template.id, template_data)
        if not success:
            raise HTTPException(status_code=400, detail="Failed to create template")
        return {"message": f"Template '{template.name}' created successfully", "id": template.id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/templates/{template_id}", response_model=Dict[str, str])
async def update_template(template_id: str, template: TemplateBase):
    """Update an existing template"""
    try:
        existing_template = template_library.get_template(template_id)
        if not existing_template:
            raise HTTPException(status_code=404, detail="Template not found")

        success = template_library.update_template(template_id, template.name, template.description, template.content)
        if not success:
            raise HTTPException(status_code=400, detail="Failed to update template")

        return {"message": f"Template '{template.name}' updated successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/templates/{template_id}", response_model=Dict[str, str])
async def delete_template(template_id: str):
    """Delete a template"""
    try:
        existing_template = template_library.get_template(template_id)
        if not existing_template:
            raise HTTPException(status_code=404, detail="Template not found")

        success = template_library.delete_template(template_id)
        if not success:
            raise HTTPException(status_code=400, detail="Failed to delete template")

        return {"message": f"Template deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def start_server():
    """Start the FastAPI server programmatically"""
    try:
        Config.initialize()
        uvicorn.run(app, host=Config.API_HOST, port=Config.API_PORT)
    except Exception as e:
        raise RuntimeError(f"Failed to start server: {e}")

if __name__ == "__main__":
    start_server()
