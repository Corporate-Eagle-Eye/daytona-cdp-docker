"""
Workflow Actions - API endpoints for sophisticated workflow automation
"""
from typing import Dict, List, Optional, Any
from fastapi import APIRouter, Body
from pydantic import BaseModel, Field

from browser_api.core.browser_automation import BrowserAutomation
from browser_api.core.workflow_engine import WorkflowEngine, WorkflowStep, WorkflowStepType
from browser_api.models.result_models import BrowserActionResult

# Pydantic models for API
class WorkflowStepModel(BaseModel):
    id: str
    type: str = Field(..., description="Step type (navigate, click, type, wait, condition, etc.)")
    name: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    conditions: List[Dict[str, Any]] = Field(default_factory=list)
    retry_count: int = Field(default=3)
    timeout: int = Field(default=30)

class CreateWorkflowAction(BaseModel):
    name: str = Field(..., description="Workflow name")
    description: Optional[str] = Field(None, description="Workflow description")
    steps: List[WorkflowStepModel] = Field(..., description="Workflow steps")
    global_timeout: int = Field(default=300, description="Global timeout in seconds")
    error_handling: str = Field(default="stop", description="Error handling strategy")

class ExecuteWorkflowAction(BaseModel):
    workflow_id: str = Field(..., description="Workflow ID to execute")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Runtime parameters")

class WorkflowStatusAction(BaseModel):
    workflow_id: Optional[str] = Field(None, description="Workflow ID to check")

class SmartWorkflowAction(BaseModel):
    goal: str = Field(..., description="High-level goal description")
    context: Dict[str, Any] = Field(default_factory=dict, description="Additional context")
    max_steps: int = Field(default=20, description="Maximum steps to generate")

# Router for workflow endpoints
router = APIRouter(prefix="/automation/workflow", tags=["workflow"])

@router.post("/create", summary="Create Workflow")
async def create_workflow(action: CreateWorkflowAction = Body(...)):
    """Create a new workflow definition"""
    try:
        browser_automation = BrowserAutomation()
        workflow_engine = WorkflowEngine(browser_automation)
        
        # Convert Pydantic models to workflow steps
        steps = []
        for step_model in action.steps:
            step = WorkflowStep(
                id=step_model.id,
                type=WorkflowStepType(step_model.type),
                name=step_model.name,
                parameters=step_model.parameters,
                conditions=step_model.conditions,
                retry_count=step_model.retry_count,
                timeout=step_model.timeout
            )
            steps.append(step)
        
        workflow_id = await workflow_engine.create_workflow(
            name=action.name,
            description=action.description,
            steps=steps,
            global_timeout=action.global_timeout,
            error_handling=action.error_handling
        )
        
        return BrowserActionResult(
            success=True,
            message=f"Workflow '{action.name}' created successfully",
            content={"workflow_id": workflow_id}
        )
        
    except Exception as e:
        return BrowserActionResult(
            success=False,
            message="Failed to create workflow",
            error=str(e)
        )

@router.post("/execute", summary="Execute Workflow")
async def execute_workflow(action: ExecuteWorkflowAction = Body(...)):
    """Execute a defined workflow"""
    try:
        browser_automation = BrowserAutomation()
        workflow_engine = WorkflowEngine(browser_automation)
        
        result = await workflow_engine.execute_workflow(
            workflow_id=action.workflow_id,
            parameters=action.parameters
        )
        
        return result
        
    except Exception as e:
        return BrowserActionResult(
            success=False,
            message="Failed to execute workflow",
            error=str(e)
        )

@router.post("/status", summary="Get Workflow Status")
async def get_workflow_status(action: WorkflowStatusAction = Body(...)):
    """Get status of a workflow execution"""
    try:
        browser_automation = BrowserAutomation()
        workflow_engine = WorkflowEngine(browser_automation)
        
        if action.workflow_id:
            status = await workflow_engine.get_workflow_status(action.workflow_id)
        else:
            status = await workflow_engine.list_workflows()
        
        return BrowserActionResult(
            success=True,
            message="Workflow status retrieved",
            content=status
        )
        
    except Exception as e:
        return BrowserActionResult(
            success=False,
            message="Failed to get workflow status",
            error=str(e)
        )

@router.post("/smart-generate", summary="AI-Generated Workflow")
async def generate_smart_workflow(action: SmartWorkflowAction = Body(...)):
    """Generate a workflow using AI based on high-level goals"""
    try:
        browser_automation = BrowserAutomation()
        workflow_engine = WorkflowEngine(browser_automation)
        
        workflow = await workflow_engine.generate_smart_workflow(
            goal=action.goal,
            context=action.context,
            max_steps=action.max_steps
        )
        
        return BrowserActionResult(
            success=True,
            message="Smart workflow generated successfully",
            content=workflow
        )
        
    except Exception as e:
        return BrowserActionResult(
            success=False,
            message="Failed to generate smart workflow",
            error=str(e)
        )

@router.post("/pause", summary="Pause Workflow")
async def pause_workflow(action: WorkflowStatusAction = Body(...)):
    """Pause a running workflow"""
    try:
        browser_automation = BrowserAutomation()
        workflow_engine = WorkflowEngine(browser_automation)
        
        await workflow_engine.pause_workflow(action.workflow_id)
        
        return BrowserActionResult(
            success=True,
            message="Workflow paused successfully",
            content={"workflow_id": action.workflow_id}
        )
        
    except Exception as e:
        return BrowserActionResult(
            success=False,
            message="Failed to pause workflow",
            error=str(e)
        )

@router.post("/resume", summary="Resume Workflow")
async def resume_workflow(action: WorkflowStatusAction = Body(...)):
    """Resume a paused workflow"""
    try:
        browser_automation = BrowserAutomation()
        workflow_engine = WorkflowEngine(browser_automation)
        
        await workflow_engine.resume_workflow(action.workflow_id)
        
        return BrowserActionResult(
            success=True,
            message="Workflow resumed successfully",
            content={"workflow_id": action.workflow_id}
        )
        
    except Exception as e:
        return BrowserActionResult(
            success=False,
            message="Failed to resume workflow",
            error=str(e)
        )

@router.post("/cancel", summary="Cancel Workflow")
async def cancel_workflow(action: WorkflowStatusAction = Body(...)):
    """Cancel a running workflow"""
    try:
        browser_automation = BrowserAutomation()
        workflow_engine = WorkflowEngine(browser_automation)
        
        await workflow_engine.cancel_workflow(action.workflow_id)
        
        return BrowserActionResult(
            success=True,
            message="Workflow cancelled successfully",
            content={"workflow_id": action.workflow_id}
        )
        
    except Exception as e:
        return BrowserActionResult(
            success=False,
            message="Failed to cancel workflow",
            error=str(e)
        )

@router.get("/templates", summary="Get Workflow Templates")
async def get_workflow_templates():
    """Get predefined workflow templates"""
    try:
        browser_automation = BrowserAutomation()
        workflow_engine = WorkflowEngine(browser_automation)
        
        templates = await workflow_engine.get_workflow_templates()
        
        return BrowserActionResult(
            success=True,
            message="Workflow templates retrieved",
            content=templates
        )
        
    except Exception as e:
        return BrowserActionResult(
            success=False,
            message="Failed to get workflow templates",
            error=str(e)
        )
