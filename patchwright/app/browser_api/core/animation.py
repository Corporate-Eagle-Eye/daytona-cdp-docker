"""
Browser animation functionality for creating visual browsing flows.
"""
import asyncio
import io
import os
from typing import List, Dict
from PIL import Image
import logging


class BrowserAnimator:
    """Handles browser animation and recording functionality."""
    
    def __init__(self, logger: logging.Logger, screenshot_dir: str):
        self.logger = logger
        self.screenshot_dir = screenshot_dir
        self.recording_process = None
        self.recording_path = None
    
    async def create_browsing_animation(self, page, actions: List[Dict], 
                                      output_path: str = None, fps: int = 2, 
                                      duration_per_action: float = 1.0) -> Dict:
        """Create animated GIF of browsing actions."""
        try:
            screenshots = []
            action_descriptions = []
            
            # Take initial screenshot
            initial_screenshot = await page.screenshot()
            screenshots.append(Image.open(io.BytesIO(initial_screenshot)))
            action_descriptions.append("Initial state")
            
            # Execute actions and capture screenshots
            for i, action in enumerate(actions):
                try:
                    await self._execute_action(page, action)
                    
                    # Capture screenshot after action
                    screenshot_bytes = await page.screenshot()
                    screenshots.append(Image.open(io.BytesIO(screenshot_bytes)))
                    action_descriptions.append(f"Action {i+1}: {action.get('type', 'unknown')}")
                    
                    await asyncio.sleep(duration_per_action)
                    
                except Exception as action_error:
                    self.logger.error(f"Error in action {i}: {action_error}")
                    continue
            
            # Generate output path if not provided
            if not output_path:
                timestamp = int(asyncio.get_event_loop().time())
                output_path = os.path.join(self.screenshot_dir, f"browsing_animation_{timestamp}.gif")
            
            # Create animated GIF
            if screenshots:
                frame_duration = int(1000 / fps)
                screenshots[0].save(
                    output_path,
                    save_all=True,
                    append_images=screenshots[1:],
                    duration=frame_duration,
                    loop=0,
                    optimize=True
                )
            
            return {
                "success": True,
                "message": f"Animation created with {len(screenshots)} frames",
                "animation_path": output_path,
                "frame_count": len(screenshots),
                "action_descriptions": action_descriptions
            }
            
        except Exception as e:
            self.logger.error(f"Animation creation error: {e}")
            return {"success": False, "error": str(e)}
    
    async def _execute_action(self, page, action: Dict):
        """Execute a single browsing action."""
        action_type = action.get('type', 'unknown')
        
        if action_type == 'navigate':
            await page.goto(action['url'])
            await page.wait_for_load_state('networkidle')
            
        elif action_type == 'click':
            await page.click(action['selector'])
            await asyncio.sleep(0.5)
            
        elif action_type == 'type':
            await page.fill(action['selector'], action['text'])
            
        elif action_type == 'scroll':
            pixels = action.get('pixels', 500)
            await page.evaluate(f"window.scrollBy(0, {pixels})")
            
        elif action_type == 'wait':
            duration = action.get('duration', 1.0)
            await asyncio.sleep(duration)
    
    async def start_screen_recording(self, output_path: str = None) -> Dict:
        """Start recording browser screen using ffmpeg."""
        try:
            import subprocess
            
            if not output_path:
                timestamp = int(asyncio.get_event_loop().time())
                output_path = os.path.join(self.screenshot_dir, f"recording_{timestamp}.mp4")
            
            display = os.getenv('DISPLAY', ':99')
            
            self.recording_process = subprocess.Popen([
                'ffmpeg', '-f', 'x11grab', '-video_size', '1920x1080',
                '-framerate', '10', '-i', display, '-c:v', 'libx264',
                '-preset', 'fast', '-crf', '23', output_path, '-y'
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            
            self.recording_path = output_path
            
            return {"success": True, "recording_path": output_path}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def stop_screen_recording(self) -> Dict:
        """Stop current screen recording."""
        try:
            if self.recording_process:
                self.recording_process.terminate()
                self.recording_process.wait(timeout=10)
                
                return {"success": True, "recording_path": self.recording_path}
            else:
                return {"success": False, "error": "No active recording"}
                
        except Exception as e:
            return {"success": False, "error": str(e)}