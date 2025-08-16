"""
State Management Router - API endpoints for browser state management
"""
from typing import Dict, Any, Optional
from fastapi import APIRouter, Body
from pydantic import BaseModel, Field

from browser_api.core.browser_automation import BrowserAutomation
from browser_api.actions.state_actions import StateActions
from browser_api.models.result_models import BrowserActionResult

# Pydantic models
class SessionStartAction(BaseModel):
    session_id: Optional[str] = Field(None, description="Optional session ID")

class WorkflowDataAction(BaseModel):
    key: str = Field(..., description="Data key")
    value: Any = Field(..., description="Data value")

class WorkflowDataGetAction(BaseModel):
    key: str = Field(..., description="Data key to retrieve")
    default: Any = Field(None, description="Default value if key not found")

class StateStabilityAction(BaseModel):
    timeout: int = Field(default=10, description="Timeout in seconds")

class CheckpointAction(BaseModel):
    name: str = Field(..., description="Checkpoint name")
    description: Optional[str] = Field(None, description="Checkpoint description")

class RestoreCheckpointAction(BaseModel):
    checkpoint_id: str = Field(..., description="Checkpoint ID to restore")

# Router
router = APIRouter(prefix="/state", tags=["state_management"])

@router.post("/session/start", summary="Start State Tracking Session")
async def start_session(action: SessionStartAction = Body(...)):
    """Start a new state tracking session"""
    try:
        browser_automation = BrowserAutomation()
        state_actions = StateActions(browser_automation)
        
        from browser_api.actions.state_actions import SessionStartRequest
        request = SessionStartRequest(session_id=action.session_id)
        return await state_actions.start_tracking_session(request)
        
    except Exception as e:
        return BrowserActionResult(
            success=False,
            message="Failed to start session",
            error=str(e)
        )

@router.post("/workflow/set-data", summary="Set Workflow Data")
async def set_workflow_data(action: WorkflowDataAction = Body(...)):
    """Set workflow data for current session"""
    try:
        browser_automation = BrowserAutomation()
        state_actions = StateActions(browser_automation)
        
        from browser_api.actions.state_actions import WorkflowDataRequest
        request = WorkflowDataRequest(key=action.key, value=action.value)
        return await state_actions.set_workflow_data(request)
        
    except Exception as e:
        return BrowserActionResult(
            success=False,
            message="Failed to set workflow data",
            error=str(e)
        )

@router.post("/workflow/get-data", summary="Get Workflow Data")
async def get_workflow_data(action: WorkflowDataGetAction = Body(...)):
    """Get workflow data from current session"""
    try:
        browser_automation = BrowserAutomation()
        state_actions = StateActions(browser_automation)
        
        from browser_api.actions.state_actions import WorkflowDataGetRequest
        request = WorkflowDataGetRequest(key=action.key, default=action.default)
        return await state_actions.get_workflow_data(request)
        
    except Exception as e:
        return BrowserActionResult(
            success=False,
            message="Failed to get workflow data",
            error=str(e)
        )

@router.post("/stability/wait", summary="Wait for Page Stability")
async def wait_for_stability(action: StateStabilityAction = Body(...)):
    """Wait for page to become stable"""
    try:
        browser_automation = BrowserAutomation()
        state_actions = StateActions(browser_automation)
        
        from browser_api.actions.state_actions import StateStabilityRequest
        request = StateStabilityRequest(timeout=action.timeout)
        return await state_actions.wait_for_page_stability(request)
        
    except Exception as e:
        return BrowserActionResult(
            success=False,
            message="Failed to wait for stability",
            error=str(e)
        )

@router.post("/checkpoint/create", summary="Create State Checkpoint")
async def create_checkpoint(action: CheckpointAction = Body(...)):
    """Create a state checkpoint"""
    try:
        browser_automation = BrowserAutomation()
        
        # Get state manager from browser automation
        if hasattr(browser_automation, 'state_manager'):
            state_manager = browser_automation.state_manager
        else:
            from browser_api.core.state_manager import BrowserStateManager
            state_manager = BrowserStateManager(browser_automation)
            browser_automation.state_manager = state_manager
        
        checkpoint_id = await state_manager.create_checkpoint(
            name=action.name,
            description=action.description
        )
        
        return BrowserActionResult(
            success=True,
            message=f"Checkpoint '{action.name}' created successfully",
            content={"checkpoint_id": checkpoint_id}
        )
        
    except Exception as e:
        return BrowserActionResult(
            success=False,
            message="Failed to create checkpoint",
            error=str(e)
        )

@router.post("/checkpoint/restore", summary="Restore State Checkpoint")
async def restore_checkpoint(action: RestoreCheckpointAction = Body(...)):
    """Restore from a state checkpoint"""
    try:
        browser_automation = BrowserAutomation()
        
        # Get state manager from browser automation
        if hasattr(browser_automation, 'state_manager'):
            state_manager = browser_automation.state_manager
        else:
            from browser_api.core.state_manager import BrowserStateManager
            state_manager = BrowserStateManager(browser_automation)
            browser_automation.state_manager = state_manager
        
        await state_manager.restore_from_checkpoint(action.checkpoint_id)
        
        return BrowserActionResult(
            success=True,
            message=f"Successfully restored from checkpoint {action.checkpoint_id}"
        )
        
    except Exception as e:
        return BrowserActionResult(
            success=False,
            message="Failed to restore checkpoint",
            error=str(e)
        )

@router.get("/checkpoints", summary="List All Checkpoints")
async def list_checkpoints():
    """List all available checkpoints"""
    try:
        browser_automation = BrowserAutomation()
        
        # Get state manager from browser automation
        if hasattr(browser_automation, 'state_manager'):
            state_manager = browser_automation.state_manager
        else:
            from browser_api.core.state_manager import BrowserStateManager
            state_manager = BrowserStateManager(browser_automation)
            browser_automation.state_manager = state_manager
        
        checkpoints = await state_manager.list_checkpoints()
        
        return BrowserActionResult(
            success=True,
            message=f"Found {len(checkpoints)} checkpoints",
            content={"checkpoints": checkpoints}
        )
        
    except Exception as e:
        return BrowserActionResult(
            success=False,
            message="Failed to list checkpoints",
            error=str(e)
        )
