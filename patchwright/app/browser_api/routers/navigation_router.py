"""
Navigation routes module
Handles all browser navigation endpoints
"""
from fastapi import APIRouter
from browser_api.actions.navigation import NavigationActions
from browser_api.models.action_models import (
    GoToUrlAction, SearchGoogleAction, NoParamsAction, WaitAction
)

def create_navigation_router(browser_automation) -> APIRouter:
    """Create navigation router with lazy initialization"""
    router = APIRouter(prefix="/automation", tags=["navigation"])
    
    @router.post("/navigate_to")
    async def navigate_to(action: GoToUrlAction):
        return await NavigationActions.navigate_to(browser_automation, action)

    @router.post("/search_google")
    async def search_google(action: SearchGoogleAction):
        return await NavigationActions.search_google(browser_automation, action)

    @router.post("/go_back")
    async def go_back(action: NoParamsAction):
        return await NavigationActions.go_back(browser_automation, action)

    @router.post("/go_forward")
    async def go_forward(action: NoParamsAction):
        return await NavigationActions.go_forward(browser_automation, action)

    @router.post("/refresh")
    async def refresh(action: NoParamsAction):
        return await NavigationActions.refresh(browser_automation, action)

    @router.post("/wait")
    async def wait_action(action: WaitAction):
        return await NavigationActions.wait(browser_automation, action)
    
    return router
