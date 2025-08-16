"""
Content routes module
Handles all content extraction, PDF generation, and screenshot endpoints
"""
from fastapi import APIRouter
from browser_api.actions.content import ContentActions
from browser_api.models.action_models import (
    ExtractContentAction, PDFOptionsAction, NoParamsAction
)

def create_content_router(browser_automation) -> APIRouter:
    """Create content router with lazy initialization"""
    router = APIRouter(prefix="/automation", tags=["content"])
    
    @router.post("/extract_content")
    async def extract_content(action: ExtractContentAction):
        return await ContentActions.extract_content(browser_automation, action)

    @router.post("/get_page_content")
    async def get_page_content(action: NoParamsAction):
        """Get comprehensive page content in multiple formats"""
        return await ContentActions.get_page_content(browser_automation, action)

    @router.post("/get_page_html")
    async def get_page_html(action: NoParamsAction):
        """Get raw HTML content of the current page"""
        return await ContentActions.get_page_html(browser_automation, action)

    @router.post("/extract_structured_data")
    async def extract_structured_data(action: NoParamsAction):
        """Extract structured data from the current page"""
        return await ContentActions.extract_structured_data(browser_automation, action)

    @router.post("/save_pdf")
    async def save_pdf(action: PDFOptionsAction):
        return await ContentActions.save_pdf(browser_automation, action)

    @router.post("/generate_pdf")
    async def generate_pdf(action: PDFOptionsAction):
        return await ContentActions.generate_pdf(browser_automation, action)

    @router.post("/take_screenshot")
    async def take_screenshot(action: NoParamsAction):
        return await ContentActions.take_screenshot(browser_automation, action)
    
    return router
