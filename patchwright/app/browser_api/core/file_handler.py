"""
File upload and handling functionality for browser automation.
"""
import asyncio
import os
import tempfile
from typing import Dict, Optional
import logging

class BrowserFileHandler:
    """Handles file operations for browser automation."""
    
    def __init__(self, logger: logging.Logger):
        self.logger = logger
    
    async def upload_file(self, page, selector: str, file_path: str) -> Dict:
        """Upload file using file input selector."""
        try:
            await page.set_input_files(selector, file_path)
            
            return {
                "success": True,
                "message": f"File uploaded: {file_path}",
                "file_path": file_path,
                "selector": selector
            }
            
        except Exception as e:
            self.logger.error(f"File upload error: {e}")
            return {"success": False, "error": str(e)}
    
    async def upload_file_from_content(self, page, selector: str, 
                                     content: bytes, filename: str) -> Dict:
        """Upload file from content bytes."""
        try:
            # Create temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix=f"_{filename}") as tmp_file:
                tmp_file.write(content)
                tmp_file_path = tmp_file.name
            
            try:
                result = await self.upload_file(page, selector, tmp_file_path)
                return result
            finally:
                # Clean up temporary file
                try:
                    os.unlink(tmp_file_path)
                except:
                    pass
                    
        except Exception as e:
            self.logger.error(f"File upload from content error: {e}")
            return {"success": False, "error": str(e)}
    
    async def download_file(self, page, selector: str, download_path: str = None) -> Dict:
        """Handle file download operations."""
        try:
            if not download_path:
                download_path = "/tmp/downloads"
                os.makedirs(download_path, exist_ok=True)
            
            # Set up download handling
            async with page.expect_download() as download_info:
                await page.click(selector)
            
            download = await download_info.value
            file_path = os.path.join(download_path, download.suggested_filename)
            await download.save_as(file_path)
            
            return {
                "success": True,
                "message": f"File downloaded: {download.suggested_filename}",
                "file_path": file_path,
                "filename": download.suggested_filename
            }
            
        except Exception as e:
            self.logger.error(f"File download error: {e}")
            return {"success": False, "error": str(e)}