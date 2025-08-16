"""
Core browser automation functionality.
Enhanced with modular architecture and animation capabilities.
"""
import asyncio
import base64
import io
import logging
import os
import time
import traceback
from typing import Dict, List, Tuple, Optional, Any

from fastapi import APIRouter, Body, HTTPException
from patchright.async_api import async_playwright, Browser, Page

from browser_api.models.dom_models import DOMState, DOMElementNode
from browser_api.models.result_models import BrowserActionResult
from browser_api.core.animation import BrowserAnimator
from browser_api.core.file_handler import BrowserFileHandler

class BrowserAutomation:
    """Enhanced browser automation with modular architecture."""
    
    def __init__(self):
        self.playwright = None
        self.browser = None
        self.context = None
        self.pages = []
        self.current_page_index = 0
        self.logger = logging.getLogger(__name__)
        self.screenshot_dir = "/tmp/screenshots"
        
        # Create screenshot directory
        os.makedirs(self.screenshot_dir, exist_ok=True)
        
        # Initialize modular components
        self.animator = BrowserAnimator(self.logger, self.screenshot_dir)
        self.file_handler = BrowserFileHandler(self.logger)
        
        # Register routes
        self.router = APIRouter()
        self.router.on_startup.append(self.startup)
        self.router.on_shutdown.append(self.shutdown)
        
        # We'll register specific routes in main.py after importing all action modules
        
    async def startup(self):
        """Initialize the browser instance on startup"""
        try:
            print("🚀 Starting browser initialization...")
            
            # Wait for display to be ready
            print("⏳ Waiting for display server...")
            await self._wait_for_display()
            
            print("📺 Display server ready, starting Playwright...")
            
            # Set environment variables to suppress Google API key warnings
            os.environ['GOOGLE_API_KEY'] = 'not_needed'
            os.environ['GOOGLE_DEFAULT_CLIENT_ID'] = 'not_needed'
            os.environ['GOOGLE_DEFAULT_CLIENT_SECRET'] = 'not_needed'
            
            playwright = await async_playwright().start()
            print("✅ Patchright started, launching browser...")
            
            # Use non-headless mode for VNC visibility with slower timeouts
            cdp_port = os.getenv('CHROME_DEBUGGING_PORT', '9221')
            print(f"🔧 Configuring Chrome with CDP on port {cdp_port}")
            launch_options = {
                "headless": False,
                "timeout": 120000,
                "args": [
                    # Container/security flags
                    "--no-sandbox",
                    "--test-type",  # Required for CDP functionality
                    "--disable-setuid-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                    "--use-gl=swiftshader",
                    
                    # Display configuration
                    f"--display={os.getenv('DISPLAY', ':99')}",
                    "--window-size=1920,1080",
                    "--disable-dbus",
                    
                    # CDP configuration
                    f"--remote-debugging-port={cdp_port}",
                    "--remote-debugging-address=0.0.0.0",
                    "--user-data-dir=/tmp/browser-automation-profile",
                    
                    # Anti-detection flags (match CDP proxy)
                    "--disable-features=TranslateUI,VizDisplayCompositor,AutomationControlled,PasswordManager,FormControls",
                    "--disable-infobars",
                    "--disable-notifications",
                    "--disable-translate",
                    "--disable-extensions",
                    "--disable-default-apps",
                    "--disable-plugins-discovery",
                    "--disable-component-extensions-with-background-pages",
                    "--no-first-run",
                    "--no-default-browser-check",
                    
                    # Performance optimizations
                    "--disable-background-timer-throttling",
                    "--disable-renderer-backgrounding",
                    "--disable-backgrounding-occluded-windows",
                    "--disable-background-networking",
                    "--disable-ipc-flooding-protection",
                    
                    # Session management
                    "--disable-save-password-bubble",
                    "--disable-session-crashed-bubble",
                    "--password-store=basic",
                    "--use-mock-keychain",
                    
                    # Error reporting
                    "--disable-breakpad",
                    "--disable-logging",
                    "--metrics-recording-only",
                ]
            }
            
            try:
                # First attempt: visible browser
                self.browser = await playwright.chromium.launch(**launch_options)
                print("✅ Browser launched successfully in visible mode")
                print(f"🌐 CDP should be available at: http://localhost:{cdp_port}")
            except Exception as browser_error:
                print(f"❌ Failed to launch visible browser: {browser_error}")
                print("🔄 Retrying with simplified visible options...")
                
                # Second attempt: simplified visible options
                simplified_options = {
                    "headless": False,  # Keep visible!
                    "timeout": 120000,
                    "args": [
                        "--no-sandbox",
                        "--disable-dev-shm-usage",
                        f"--display={os.getenv('DISPLAY', ':99')}",
                        "--window-size=1920,1080",
                        f"--remote-debugging-port={cdp_port}",
                        "--remote-debugging-address=0.0.0.0",
                        "--disable-infobars",
                        "--no-default-browser-check",
                        "--disable-extensions"
                    ]
                }
                
                try:
                    self.browser = await playwright.chromium.launch(**simplified_options)
                    print("✅ Browser launched with simplified visible options")
                except Exception as second_error:
                    print(f"❌ Second attempt failed: {second_error}")
                    print("⚠️ Browser startup failed - API will not work")
                    raise second_error

            try:
                # Check if browser already has pages
                existing_pages = self.browser.contexts[0].pages if self.browser.contexts else []
                if existing_pages:
                    self.pages = existing_pages
                    self.current_page_index = 0
                    print(f"✅ Found {len(existing_pages)} existing page(s)")
                else:
                    raise Exception("No existing pages found")
            except Exception as page_error:
                print(f"📄 Creating new page... ({page_error})")
                context = await self.browser.new_context()
                page = await context.new_page()
                self.pages.append(page)
                self.current_page_index = 0
                print("✅ New page created successfully")
                
            print("🎉 Browser initialization completed successfully")
                
        except Exception as e:
            print(f"❌ Browser startup error: {str(e)}")
            traceback.print_exc()
            # Don't raise here - let the service start without browser for debugging
            print("⚠️ Browser failed to start, but API will still be available for debugging")
            
    async def _wait_for_display(self, max_attempts=30):
        """Wait for the display server to be ready"""
        import subprocess
        
        display = os.getenv('DISPLAY', ':99')
        for attempt in range(max_attempts):
            try:
                # Check if display is available
                result = subprocess.run(['xdpyinfo', '-display', display], 
                                      capture_output=True, timeout=5)
                if result.returncode == 0:
                    print(f"✅ Display {display} is ready")
                    return
            except (subprocess.TimeoutExpired, subprocess.CalledProcessError, FileNotFoundError):
                pass
            
            if attempt < max_attempts - 1:
                print(f"⏳ Display {display} not ready, waiting... (attempt {attempt + 1}/{max_attempts})")
                await asyncio.sleep(2)
        
        print(f"⚠️ Display {display} may not be ready, proceeding anyway...")
            
    async def shutdown(self):
        """Clean up browser instance on shutdown"""
        if self.browser:
            await self.browser.close()

    async def get_current_page(self) -> Page:
        """Get the current active page"""
        if not self.pages:
            raise HTTPException(status_code=500, detail="No browser pages available")
        return self.pages[self.current_page_index]
        
    async def get_current_context(self):
        """Get the current context (page or frame) for interactions"""
        if self.current_frame:
            return self.current_frame
        return await self.get_current_page()

    async def get_updated_browser_state(self, action_name: str = "action") -> Tuple[DOMState, str, str, Dict[str, Any]]:
        """Get updated browser state after an action
        
        Returns:
            Tuple containing:
            - DOM state
            - Screenshot base64
            - Formatted elements string
            - Metadata dictionary
        """
        # This method should be implemented in dom_handler.py
        # For now, we'll provide a placeholder implementation
        return None, "", "", {}
        
    def build_action_result(self, success: bool, message: str, dom_state: Optional[DOMState],
                        screenshot_base64: str, elements: str, metadata: Dict[str, Any],
                        error: str = "", content: Any = None) -> BrowserActionResult:
        """Build a standardized action result
        
        Args:
            success: Whether the action was successful
            message: Message describing the result
            dom_state: Current DOM state
            screenshot_base64: Base64 encoded screenshot
            elements: Formatted string of interactive elements
            metadata: Additional metadata
            error: Error message if any
            content: Additional content to return
            
        Returns:
            BrowserActionResult object
        """
        # This should also be implemented in a separate module
        # For now, we'll provide a placeholder implementation
        result = BrowserActionResult(
            success=success,
            message=message,
            error=error,
            content=content
        )
        
        if dom_state:
            result.url = dom_state.url
            result.title = dom_state.title
            result.elements = elements
            result.screenshot_base64 = screenshot_base64
            result.pixels_above = dom_state.pixels_above
            result.pixels_below = dom_state.pixels_below
            
            # Add metadata
            if metadata:
                result.element_count = metadata.get("element_count", 0)
                result.interactive_elements = metadata.get("interactive_elements", [])
                result.viewport_width = metadata.get("viewport_width")
                result.viewport_height = metadata.get("viewport_height")
                
        return result

    # Animation Methods
    async def create_browsing_animation(self, actions: List[Dict], output_path: str = None, 
                                      fps: int = 2, duration_per_action: float = 1.0) -> BrowserActionResult:
        """Create animated GIF of browsing sequence."""
        try:
            page = await self.get_current_page()
            result = await self.animator.create_browsing_animation(
                page, actions, output_path, fps, duration_per_action
            )
            
            if result["success"]:
                return self.build_action_result(
                    success=True,
                    message=result["message"],
                    dom_state=None,
                    screenshot_base64="",
                    elements="",
                    metadata={
                        "animation_path": result["animation_path"],
                        "frame_count": result["frame_count"],
                        "action_descriptions": result["action_descriptions"]
                    },
                    content={"animation_file": result["animation_path"]}
                )
            else:
                return self.build_action_result(
                    success=False,
                    message="Animation creation failed",
                    dom_state=None,
                    screenshot_base64="",
                    elements="",
                    metadata={},
                    error=result["error"]
                )
                
        except Exception as e:
            return self.build_action_result(
                success=False,
                message="Animation creation failed",
                dom_state=None,
                screenshot_base64="",
                elements="",
                metadata={},
                error=str(e)
            )
    
    async def start_recording(self, output_path: str = None) -> BrowserActionResult:
        """Start screen recording."""
        result = await self.animator.start_screen_recording(output_path)
        
        return self.build_action_result(
            success=result["success"],
            message="Recording started" if result["success"] else "Recording failed",
            dom_state=None,
            screenshot_base64="",
            elements="",
            metadata={"recording_path": result.get("recording_path")},
            error=result.get("error")
        )
    
    async def stop_recording(self) -> BrowserActionResult:
        """Stop screen recording."""
        result = await self.animator.stop_screen_recording()
        
        return self.build_action_result(
            success=result["success"],
            message="Recording stopped" if result["success"] else "Recording failed",
            dom_state=None,
            screenshot_base64="",
            elements="",
            metadata={"recording_path": result.get("recording_path")},
            error=result.get("error")
        )
    
    # File Upload Methods
    async def upload_file(self, selector: str, file_path: str, 
                         page_index: int = None) -> BrowserActionResult:
        """Upload file via file input."""
        try:
            page = self.pages[page_index] if page_index is not None else await self.get_current_page()
            result = await self.file_handler.upload_file(page, selector, file_path)
            
            if result["success"]:
                dom_state, screenshot, elements, metadata = await self.get_updated_browser_state("file_upload")
                
                return self.build_action_result(
                    success=True,
                    message=result["message"],
                    dom_state=dom_state,
                    screenshot_base64=screenshot,
                    elements=elements,
                    metadata=metadata,
                    content={"uploaded_file": file_path, "selector": selector}
                )
            else:
                return self.build_action_result(
                    success=False,
                    message="File upload failed",
                    dom_state=None,
                    screenshot_base64="",
                    elements="",
                    metadata={},
                    error=result["error"]
                )
                
        except Exception as e:
            return self.build_action_result(
                success=False,
                message="File upload failed",
                dom_state=None,
                screenshot_base64="",
                elements="",
                metadata={},
                error=str(e)
            )
    
    async def upload_file_from_content(self, selector: str, content: bytes, 
                                     filename: str, page_index: int = None) -> BrowserActionResult:
        """Upload file from content bytes."""
        try:
            page = self.pages[page_index] if page_index is not None else await self.get_current_page()
            result = await self.file_handler.upload_file_from_content(
                page, selector, content, filename
            )
            
            if result["success"]:
                dom_state, screenshot, elements, metadata = await self.get_updated_browser_state("file_upload")
                
                return self.build_action_result(
                    success=True,
                    message=result["message"],
                    dom_state=dom_state,
                    screenshot_base64=screenshot,
                    elements=elements,
                    metadata=metadata,
                    content={"filename": filename, "selector": selector}
                )
            else:
                return self.build_action_result(
                    success=False,
                    message="File upload failed",
                    dom_state=None,
                    screenshot_base64="",
                    elements="",
                    metadata={},
                    error=result["error"]
                )
                
        except Exception as e:
            return self.build_action_result(
                success=False,
                message="File upload failed",
                dom_state=None,
                screenshot_base64="",
                elements="",
                metadata={},
                error=str(e)
            )
