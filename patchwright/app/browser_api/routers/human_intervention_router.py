"""
Human intervention routes module
Handles all human intervention workflow endpoints
"""
from fastapi import APIRouter
from browser_api.actions.human_intervention import HumanInterventionActions
from browser_api.models.intervention_models import (
    InterventionRequestAction,
    InterventionCompleteAction,
    InterventionCancelAction,
    InterventionStatusAction,
    AutoDetectAction,
)

def create_human_intervention_router(browser_automation) -> APIRouter:
    """Create human intervention router for workflow management"""
    router = APIRouter(prefix="/automation", tags=["human_intervention"])

    @router.post("/request_intervention")
    async def request_intervention(action: InterventionRequestAction):
        """Request human intervention for complex tasks"""
        return await HumanInterventionActions.request_intervention(
            browser_automation, action
        )

    @router.post("/complete_intervention")
    async def complete_intervention(action: InterventionCompleteAction):
        """Mark human intervention as completed"""
        return await HumanInterventionActions.complete_intervention(
            browser_automation, action
        )

    @router.post("/cancel_intervention")
    async def cancel_intervention(action: InterventionCancelAction):
        """Cancel an active human intervention"""
        return await HumanInterventionActions.cancel_intervention(
            browser_automation, action
        )

    @router.post("/intervention_status")
    async def intervention_status(action: InterventionStatusAction):
        """Get the status of a human intervention"""
        return await HumanInterventionActions.get_intervention_status(
            browser_automation, action
        )

    @router.post("/auto_detect_intervention")
    async def auto_detect_intervention(action: AutoDetectAction):
        """Automatically detect if human intervention is needed"""
        return await HumanInterventionActions.auto_detect_intervention_needed(
            browser_automation, action
        )

    return router
