"""
Files and Animation Router Module
Handles file upload operations and animation/recording endpoints for browser automation.
"""
from fastapi import APIRouter, HTTPException
import base64
import tempfile
import os

from browser_api.models.action_models import (
    FileUploadAction,
    AnimationAction,
    ScreenRecordingAction,
)


def create_files_animation_router(browser_automation) -> APIRouter:
    """
    Create router for file operations and animation features.
    
    Args:
        browser_automation: Browser automation instance
        
    Returns:
        APIRouter: Configured router with file and animation endpoints
    """
    router = APIRouter(prefix="/automation", tags=["files", "animation"])

    # ===== FILE UPLOAD ENDPOINTS =====
    
    @router.post("/files/upload", summary="Upload File", description="Upload a file to a form input element")
    async def upload_file(action: FileUploadAction):
        """Upload a base64-encoded file to a browser form input element."""
        try:
            # Validate browser state
            if not hasattr(browser_automation, "page") or not browser_automation.page:
                raise HTTPException(status_code=503, detail="No active browser page available")

            # Initialize file handler if needed
            if not hasattr(browser_automation, "file_handler"):
                from browser_api.core.file_handler import BrowserFileHandler
                browser_automation.file_handler = BrowserFileHandler(browser_automation.logger)

            # Validate and decode file data
            try:
                file_data = base64.b64decode(action.file_data)
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Invalid base64 file data: {str(e)}")

            # Create secure temporary file
            temp_path = None
            try:
                with tempfile.NamedTemporaryFile(
                    delete=False, 
                    suffix=f"_{action.filename}",
                    prefix="upload_"
                ) as temp_file:
                    temp_file.write(file_data)
                    temp_path = temp_file.name

                # Perform file upload
                result = await browser_automation.file_handler.upload_file(
                    browser_automation.page, 
                    action.selector, 
                    temp_path
                )
                
                return result
                
            finally:
                # Always clean up temporary file
                if temp_path and os.path.exists(temp_path):
                    try:
                        os.unlink(temp_path)
                    except OSError as e:
                        browser_automation.logger.warning(f"Failed to cleanup temp file {temp_path}: {e}")

        except HTTPException:
            raise
        except Exception as e:
            browser_automation.logger.error(f"File upload error: {e}")
            return {"success": False, "error": str(e), "action": "file_upload"}

    # ===== ANIMATION ENDPOINTS =====
    
    @router.post("/animation/create", summary="Create Animation", description="Create a GIF animation of browser actions")
    async def create_animation(action: AnimationAction):
        """Create a GIF animation showing a sequence of browser actions."""
        try:
            # Validate browser state
            if not hasattr(browser_automation, "page") or not browser_automation.page:
                raise HTTPException(status_code=503, detail="No active browser page available")

            # Initialize animator if needed
            if not hasattr(browser_automation, "animator"):
                from browser_api.core.animation import BrowserAnimator
                browser_automation.animator = BrowserAnimator(
                    browser_automation.logger, 
                    getattr(browser_automation, 'screenshot_dir', '/tmp/screenshots')
                )

            # Create animation
            result = await browser_automation.animator.create_browsing_animation(
                browser_automation.page,
                action.actions,
                action.output_path,
                action.fps,
                action.duration_per_action,
            )

            return result

        except HTTPException:
            raise
        except Exception as e:
            browser_automation.logger.error(f"Animation creation error: {e}")
            return {"success": False, "error": str(e), "action": "create_animation"}

    @router.post("/animation/record-screen", summary="Record Screen", description="Start screen recording session")
    async def record_screen(action: ScreenRecordingAction):
        """Start a screen recording session."""
        try:
            # Initialize animator if needed
            if not hasattr(browser_automation, "animator"):
                from browser_api.core.animation import BrowserAnimator
                browser_automation.animator = BrowserAnimator(
                    browser_automation.logger, 
                    getattr(browser_automation, 'screenshot_dir', '/tmp/screenshots')
                )

            # Start screen recording
            result = await browser_automation.animator.start_screen_recording(
                action.duration, 
                action.output_path
            )

            return result

        except Exception as e:
            browser_automation.logger.error(f"Screen recording error: {e}")
            return {"success": False, "error": str(e), "action": "record_screen"}

    return router
