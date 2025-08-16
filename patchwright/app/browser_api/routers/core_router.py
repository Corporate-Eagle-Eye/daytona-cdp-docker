"""
Core routes module
Handles basic health, status, and utility endpoints
"""
import os
from fastapi import APIRouter

def create_core_router(browser_automation) -> APIRouter:
    """Create core router for basic endpoints"""
    router = APIRouter(tags=["core"])
    
    @router.get("/health")
    async def health_check():
        """Health check endpoint for monitoring and deployment"""
        return {
            "success": True,
            "message": "Browser automation API is healthy",
            "status": "healthy",
            "service": "browser_automation_api",
            "version": "2.0.0-modular",
        }

    @router.get("/cdp-status")
    async def cdp_status():
        """Check Chrome DevTools Protocol availability"""
        try:
            import aiohttp
        except ImportError:
            return {
                "success": False,
                "message": "aiohttp not available",
                "error": "aiohttp module not installed"
            }
        
        cdp_port = os.getenv("CHROME_DEBUGGING_PORT", "9221")
        cdp_url = f"http://localhost:{cdp_port}"

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{cdp_url}/json") as response:
                    if response.status == 200:
                        data = await response.json()
                        return {
                            "success": True,
                            "message": "CDP is available",
                            "cdp_url": cdp_url,
                            "cdp_port": cdp_port,
                            "pages_count": len(data),
                            "pages": data[:3],
                        }
        except Exception:
            pass

        return {
            "success": False,
            "message": "CDP is not available",
            "cdp_url": cdp_url,
            "cdp_port": cdp_port,
            "error": "Connection failed",
        }

    @router.get("/coordination/status")
    async def get_coordination_status():
        """Get simple browser status"""
        from browser_api.actions.human_intervention import HumanInterventionActions
        active_interventions = len(HumanInterventionActions._active_interventions)

        return {
            "browser_available": active_interventions == 0,
            "active_interventions": active_interventions,
            "status": (
                "available" if active_interventions == 0 else "intervention_active"
            ),
        }

    @router.post("/browser/restart")
    async def restart_browser():
        """Restart browser instance"""
        await browser_automation.shutdown()
        await browser_automation.startup()
        return {"success": True, "message": "Browser restarted"}
    
    return router
