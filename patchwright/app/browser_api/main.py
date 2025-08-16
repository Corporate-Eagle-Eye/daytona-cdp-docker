"""
Main entry point for the browser API.
This module integrates all the functionality into a single FastAPI application.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from browser_api.core.browser_automation import BrowserAutomation

# Import all routers
from browser_api.actions.workflow_actions import router as workflow_router
from browser_api.actions.ai_actions import router as ai_router
from browser_api.routers.content_router import create_content_router
from browser_api.routers.navigation_router import create_navigation_router
from browser_api.routers.interaction_router import create_interaction_router
from browser_api.routers.files_animation_router import create_files_animation_router
from browser_api.routers.human_intervention_router import create_human_intervention_router
from browser_api.routers.state_router import router as state_router
from browser_api.routers.extended_router import create_extended_router
# Note: core_router and security_router need additional dependencies, skipping for now

# Global browser automation instance
browser_automation = BrowserAutomation()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan"""
    try:
        print("🚀 Starting browser automation service...")
        # Startup
        await browser_automation.startup()
        print("✅ Browser automation service started successfully")
        yield
    except Exception as e:
        print(f"❌ Failed to start browser automation service: {e}")
        import traceback
        traceback.print_exc()
        # Still yield to allow the app to start even if browser automation fails
        yield
    finally:
        try:
            print("🛑 Shutting down browser automation service...")
            # Shutdown
            await browser_automation.shutdown()
            print("✅ Browser automation service shut down successfully")
        except Exception as e:
            print(f"⚠️ Error during shutdown: {e}")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application"""
    app = FastAPI(
        title="Browser Automation API",
        description="Comprehensive browser automation API with CDP, and human intervention",
        version="2.0.0-modular",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
        tags_metadata=[
            {"name": "navigation", "description": "Browser navigation operations"},
            {"name": "interaction", "description": "Element interaction operations"},
            {"name": "tab_management", "description": "Tab and window management"},
            {"name": "content", "description": "Content extraction and generation"},
            {"name": "scroll", "description": "Page scrolling operations"},
            {"name": "cookies", "description": "Cookie and storage management"},
            {"name": "dialog", "description": "Dialog and alert handling"},
            {"name": "frame", "description": "Frame switching operations"},
            {"name": "network", "description": "Network condition management"},
            {"name": "human_intervention", "description": "Human intervention workflows"},
            {"name": "animation", "description": "Animation and recording features"},
            {"name": "files", "description": "File upload and management"},
            {"name": "coordination", "description": "Browser status"},
            {"name": "workflow", "description": "Advanced workflow automation"},
            {"name": "ai_enhanced", "description": "AI-powered smart automation"},
            {"name": "state_management", "description": "Browser state management"},
            {"name": "security", "description": "Security and permissions"},
            {"name": "core", "description": "Core browser functionality"},
        ],
    )

    # Include standalone routers that don't need browser_automation instance
    app.include_router(workflow_router)
    app.include_router(ai_router)
    app.include_router(state_router)
    
    # Include routers that need browser_automation instance
    app.include_router(create_content_router(browser_automation))
    app.include_router(create_navigation_router(browser_automation))
    app.include_router(create_interaction_router(browser_automation))
    app.include_router(create_files_animation_router(browser_automation))
    app.include_router(create_human_intervention_router(browser_automation))
    app.include_router(create_extended_router(browser_automation))

    # Add health check endpoint for Daytona monitoring
    @app.get("/health")
    async def health_check():
        """Health check endpoint for monitoring and deployment"""
        return {
            "success": True,
            "message": "Browser automation API is healthy",
            "status": "healthy",
            "service": "browser_automation_api",
            "version": "2.0.0-modular",
        }

    # Add CDP status endpoint
    @app.get("/cdp-status")
    async def cdp_status():
        """Check Chrome DevTools Protocol availability"""
        try:
            import aiohttp
        except ImportError:
            return {
                "success": False,
                "message": "aiohttp not available for CDP check",
                "error": "Missing dependency"
            }
            
        import os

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
                            "pages": data[:3],  # Show first 3 pages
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

    # =================== COORDINATION ROUTES ===================
    @app.get("/coordination/status", tags=["coordination"])
    async def get_coordination_status():
        """Get simple browser status"""
        try:
            from browser_api.actions.human_intervention import HumanIntervention
            active_interventions = len(HumanIntervention._active_interventions)
        except ImportError:
            active_interventions = 0

        return {
            "browser_available": active_interventions == 0,
            "active_interventions": active_interventions,
            "status": ("available" if active_interventions == 0 else "intervention_active"),
        }

    @app.post("/browser/restart")
    async def restart_browser():
        await browser_automation.shutdown()
        await browser_automation.startup()
        return {"success": True, "message": "Browser restarted successfully"}

    return app


app = create_app()

# Allow access to the browser automation instance for testing
automation_service = BrowserAutomation()


# Initialize the automation service on first import
async def initialize_automation():
    """Initialize the automation service"""
    await automation_service.startup()


# Cleanup the automation service
async def cleanup_automation():
    """Clean up the automation service"""
    await automation_service.shutdown()


if __name__ == "__main__":
    import uvicorn
    import sys
    import os

    try:
        # Check command line arguments for test mode
        test_mode_1 = "--test" in sys.argv or "--test1" in sys.argv
        test_mode_2 = "--test2" in sys.argv
        test_all = "--all" in sys.argv

        if test_mode_1 or test_mode_2 or test_all:
            print("Test modes are disabled in production container")
        else:
            port = int(os.getenv("API_PORT", 8000))
            host = "0.0.0.0"
            print(f"🌐 Starting Browser Automation API server on {host}:{port}")
            print(f"📚 API docs will be available at: http://{host}:{port}/docs")
            print(f"🏥 Health check available at: http://{host}:{port}/health")
            print("=" * 60)

            # Create the app instance
            app = create_app()

            # Run the server
            uvicorn.run(app, host=host, port=port, log_level="info")

    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
