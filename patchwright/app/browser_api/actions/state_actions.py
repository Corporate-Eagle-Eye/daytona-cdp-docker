"""
State Management Actions for Browser Automation
Optional advanced feature for tracking page states and workflows.
"""
from typing import Dict, Any, Optional
from fastapi import APIRouter
from pydantic import BaseModel

from browser_api.core.browser_automation import BrowserAutomation
from browser_api.models.result_models import BrowserActionResult


class SessionStartRequest(BaseModel):
    session_id: Optional[str] = None


class WorkflowDataRequest(BaseModel):
    key: str
    value: Any


class WorkflowDataGetRequest(BaseModel):
    key: str
    default: Any = None


class StateStabilityRequest(BaseModel):
    timeout: int = 10


class StateActions:
    """State management actions for advanced browser automation"""
    
    def __init__(self, browser_automation: BrowserAutomation):
        self.browser = browser_automation
        self.logger = browser_automation.logger
    
    async def start_tracking_session(self, request: SessionStartRequest) -> BrowserActionResult:
        """Start a new state tracking session"""
        try:
            session_id = self.browser.start_session(request.session_id)
            
            return BrowserActionResult(
                success=True,
                message=f"Session started: {session_id}",
                content={"session_id": session_id}
            )
            
        except Exception as e:
            self.logger.error(f"Error starting session: {e}")
            return BrowserActionResult(
                success=False,
                message=f"Failed to start session: {str(e)}",
                error=str(e)
            )
    
    async def capture_page_state(self, interaction_type: str = None) -> BrowserActionResult:
        """Capture current page state"""
        try:
            state = await self.browser.capture_current_state(interaction_type)
            
            if state:
                return BrowserActionResult(
                    success=True,
                    message="Page state captured successfully",
                    content={
                        "url": state.url,
                        "title": state.title,
                        "page_type": state.page_type.value,
                        "elements_count": state.dom_elements_count,
                        "timestamp": state.timestamp.isoformat(),
                        "interactions": state.interactions_performed,
                        "metadata": state.metadata
                    }
                )
            else:
                return BrowserActionResult(
                    success=False,
                    message="State management not available or no active page"
                )
                
        except Exception as e:
            self.logger.error(f"Error capturing page state: {e}")
            return BrowserActionResult(
                success=False,
                message=f"Failed to capture page state: {str(e)}",
                error=str(e)
            )
    
    async def wait_for_stable_state(self, request: StateStabilityRequest) -> BrowserActionResult:
        """Wait for page to reach stable state"""
        try:
            is_stable = await self.browser.wait_for_stable_page(request.timeout)
            
            return BrowserActionResult(
                success=is_stable,
                message="Page is stable" if is_stable else f"Page not stable after {request.timeout}s",
                content={"is_stable": is_stable, "timeout": request.timeout}
            )
            
        except Exception as e:
            self.logger.error(f"Error waiting for stable state: {e}")
            return BrowserActionResult(
                success=False,
                message=f"Error waiting for stable state: {str(e)}",
                error=str(e)
            )
    
    async def detect_page_changes(self) -> BrowserActionResult:
        """Detect changes in current page since last capture"""
        try:
            changes = await self.browser.detect_page_changes()
            
            return BrowserActionResult(
                success=True,
                message="Page changes detected" if changes.get("changed") else "No changes detected",
                content=changes
            )
            
        except Exception as e:
            self.logger.error(f"Error detecting page changes: {e}")
            return BrowserActionResult(
                success=False,
                message=f"Error detecting changes: {str(e)}",
                error=str(e)
            )
    
    async def store_workflow_data(self, request: WorkflowDataRequest) -> BrowserActionResult:
        """Store data for cross-page workflows"""
        try:
            self.browser.store_workflow_data(request.key, request.value)
            
            return BrowserActionResult(
                success=True,
                message=f"Workflow data stored: {request.key}",
                content={"key": request.key, "stored": True}
            )
            
        except Exception as e:
            self.logger.error(f"Error storing workflow data: {e}")
            return BrowserActionResult(
                success=False,
                message=f"Failed to store workflow data: {str(e)}",
                error=str(e)
            )
    
    async def get_workflow_data(self, request: WorkflowDataGetRequest) -> BrowserActionResult:
        """Retrieve workflow data"""
        try:
            value = self.browser.get_workflow_data(request.key, request.default)
            
            return BrowserActionResult(
                success=True,
                message=f"Workflow data retrieved: {request.key}",
                content={"key": request.key, "value": value}
            )
            
        except Exception as e:
            self.logger.error(f"Error retrieving workflow data: {e}")
            return BrowserActionResult(
                success=False,
                message=f"Failed to retrieve workflow data: {str(e)}",
                error=str(e)
            )
    
    async def get_session_summary(self, session_id: str = None) -> BrowserActionResult:
        """Get comprehensive session summary"""
        try:
            summary = self.browser.get_session_summary(session_id)
            
            return BrowserActionResult(
                success=True,
                message="Session summary generated",
                content=summary
            )
            
        except Exception as e:
            self.logger.error(f"Error getting session summary: {e}")
            return BrowserActionResult(
                success=False,
                message=f"Failed to get session summary: {str(e)}",
                error=str(e)
            )
    
    async def export_session_data(self, session_id: str = None) -> BrowserActionResult:
        """Export complete session data as JSON"""
        try:
            export_data = self.browser.export_session_data(session_id)
            
            return BrowserActionResult(
                success=True,
                message="Session data exported",
                content={"export_data": export_data}
            )
            
        except Exception as e:
            self.logger.error(f"Error exporting session data: {e}")
            return BrowserActionResult(
                success=False,
                message=f"Failed to export session data: {str(e)}",
                error=str(e)
            )
