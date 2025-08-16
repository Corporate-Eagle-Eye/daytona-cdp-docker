"""
Interaction routes module
Handles element interaction and drag & drop operations
"""
from fastapi import APIRouter
from browser_api.actions.interaction import InteractionActions
from browser_api.actions.drag_drop import DragDropActions
from browser_api.models.action_models import (
    ClickElementAction,
    ClickCoordinatesAction,
    InputTextAction,
    SendKeysAction,
    GetDropdownOptionsAction,
    SelectDropdownOptionAction,
    DragDropAction,
)

def create_interaction_router(browser_automation) -> APIRouter:
    """Create interaction router with lazy initialization"""
    router = APIRouter(prefix="/automation", tags=["interaction"])
    
    @router.post("/click_element")
    async def click_element(action: ClickElementAction):
        return await InteractionActions.click_element(browser_automation, action)

    @router.post("/click_coordinates")
    async def click_coordinates(action: ClickCoordinatesAction):
        return await InteractionActions.click_coordinates(browser_automation, action)

    @router.post("/input_text")
    async def input_text(action: InputTextAction):
        return await InteractionActions.input_text(browser_automation, action)

    @router.post("/send_keys")
    async def send_keys(action: SendKeysAction):
        return await InteractionActions.send_keys(browser_automation, action)

    @router.post("/drag_drop")
    async def drag_drop(action: DragDropAction):
        return await DragDropActions.drag_drop(browser_automation, action)

    @router.post("/get_dropdown_options")
    async def get_dropdown_options(action: GetDropdownOptionsAction):
        """Get all options from a dropdown element"""
        try:
            page = await browser_automation.get_current_page()
            from browser_api.core.dom_handler import DOMHandler

            dom_state, _, _, _ = await DOMHandler.get_updated_browser_state(
                page, "get_dropdown_options"
            )

            if action.index not in dom_state.selector_map:
                return {
                    "success": False,
                    "error": f"Element with index {action.index} not found",
                }

            element = dom_state.selector_map[action.index]

            if element.tag_name != "select":
                return {
                    "success": False,
                    "error": f"Element at index {action.index} is not a dropdown (select element)",
                }

            options = await page.evaluate(
                f"""
                () => {{
                    const element = document.querySelector('select:nth-of-type({action.index + 1})');
                    if (!element) return [];
                    
                    return Array.from(element.options).map(option => ({{
                        text: option.text,
                        value: option.value,
                        selected: option.selected
                    }}));
                }}
            """
            )

            return {
                "success": True,
                "message": f"Retrieved {len(options)} options from dropdown",
                "options": options,
            }

        except Exception as e:
            browser_automation.logger.error(f"Get dropdown options error: {e}")
            return {"success": False, "error": str(e)}

    @router.post("/select_dropdown_option")
    async def select_dropdown_option(action: SelectDropdownOptionAction):
        """Select an option from dropdown by text"""
        try:
            page = await browser_automation.get_current_page()
            from browser_api.core.dom_handler import DOMHandler

            dom_state, _, _, _ = await DOMHandler.get_updated_browser_state(
                page, "select_dropdown_option"
            )

            if action.index not in dom_state.selector_map:
                return {
                    "success": False,
                    "error": f"Element with index {action.index} not found",
                }

            element = dom_state.selector_map[action.index]

            if element.tag_name != "select":
                return {
                    "success": False,
                    "error": f"Element at index {action.index} is not a dropdown (select element)",
                }

            await page.select_option(
                f"select:nth-of-type({action.index + 1})", label=action.option_text
            )

            return {
                "success": True,
                "message": f"Selected option '{action.option_text}' from dropdown",
            }

        except Exception as e:
            browser_automation.logger.error(f"Select dropdown option error: {e}")
            return {"success": False, "error": str(e)}
    
    return router
