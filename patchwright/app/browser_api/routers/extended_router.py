"""
Extended browser actions router module
Handles scroll, cookies, dialog, frame, tab management, and network endpoints
"""
from fastapi import APIRouter
from browser_api.actions.scroll import ScrollActions
from browser_api.actions.cookies import CookieStorageActions
from browser_api.actions.dialog import DialogActions
from browser_api.actions.frame import FrameActions
from browser_api.actions.tab_management import TabManagementActions
from browser_api.actions.network import NetworkActions
from browser_api.models.action_models import (
    ScrollAction,
    ScrollToTextAction,
    NoParamsAction,
    SetCookieAction,
    SwitchToFrameAction,
    SwitchTabAction,
    OpenTabAction,
    CloseTabAction,
    SetNetworkConditionsAction,
)

def create_extended_router(browser_automation) -> APIRouter:
    """Create extended router for additional browser operations"""
    router = APIRouter(prefix="/automation", tags=["browser_controls"])

    # ===== SCROLL ACTIONS =====
    @router.post("/scroll_down")
    async def scroll_down(action: ScrollAction):
        return await ScrollActions.scroll_down(browser_automation, action)

    @router.post("/scroll_up") 
    async def scroll_up(action: ScrollAction):
        return await ScrollActions.scroll_up(browser_automation, action)

    @router.post("/scroll_to_text")
    async def scroll_to_text(action: ScrollToTextAction):
        return await ScrollActions.scroll_to_text(browser_automation, action)

    @router.post("/scroll_to_top")
    async def scroll_to_top(action: NoParamsAction):
        return await ScrollActions.scroll_to_top(browser_automation, action)

    @router.post("/scroll_to_bottom")
    async def scroll_to_bottom(action: NoParamsAction):
        return await ScrollActions.scroll_to_bottom(browser_automation, action)

    # ===== COOKIE & STORAGE ACTIONS =====
    @router.post("/get_cookies")
    async def get_cookies(action: NoParamsAction):
        return await CookieStorageActions.get_cookies(browser_automation, action)

    @router.post("/set_cookie")
    async def set_cookie(action: SetCookieAction):
        return await CookieStorageActions.set_cookie(browser_automation, action)

    @router.post("/clear_cookies")
    async def clear_cookies(action: NoParamsAction):
        return await CookieStorageActions.clear_cookies(browser_automation, action)

    @router.post("/clear_local_storage")
    async def clear_local_storage(action: NoParamsAction):
        return await CookieStorageActions.clear_local_storage(browser_automation, action)

    # ===== DIALOG ACTIONS =====
    @router.post("/accept_dialog")
    async def accept_dialog(action: NoParamsAction):
        return await DialogActions.accept_dialog(browser_automation, action)

    @router.post("/dismiss_dialog")
    async def dismiss_dialog(action: NoParamsAction):
        return await DialogActions.dismiss_dialog(browser_automation, action)

    # ===== FRAME ACTIONS =====
    @router.post("/switch_to_frame")
    async def switch_to_frame(action: SwitchToFrameAction):
        return await FrameActions.switch_to_frame(browser_automation, action)

    @router.post("/switch_to_main_frame")
    async def switch_to_main_frame(action: NoParamsAction):
        return await FrameActions.switch_to_main_frame(browser_automation, action)

    # ===== TAB MANAGEMENT ACTIONS =====
    @router.post("/switch_tab")
    async def switch_tab(action: SwitchTabAction):
        return await TabManagementActions.switch_tab(browser_automation, action)

    @router.post("/open_tab")
    async def open_tab(action: OpenTabAction):
        return await TabManagementActions.open_tab(browser_automation, action)

    @router.post("/close_tab")
    async def close_tab(action: CloseTabAction):
        return await TabManagementActions.close_tab(browser_automation, action)

    # ===== NETWORK ACTIONS =====
    @router.post("/set_network_conditions")
    async def set_network_conditions(action: SetNetworkConditionsAction):
        return await NetworkActions.set_network_conditions(browser_automation, action)

    return router
