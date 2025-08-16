"""
Advanced Base64 File Upload Pipeline
Direct base64 → temp file → browser memory → DOM pipeline with multiple strategies
"""
import os
import base64
import asyncio
import logging
from typing import Dict, List, Any
from pathlib import Path
from playwright.async_api import Page, ElementHandle

logger = logging.getLogger(__name__)

class Base64FileUploadPipeline:
    """Advanced Base64 file upload pipeline with multiple strategies and auto-detection"""
    
    def __init__(self, secure_file_handler=None, element_detector=None):
        self.secure_file_handler = secure_file_handler
        self.element_detector = element_detector
        self.temp_dir = "/tmp/base64_uploads"
        self.upload_strategies = [
            "direct_file_input",
            "drag_drop_zone",
            "hidden_input_injection",
            "javascript_injection",
            "clipboard_paste",
            "ajax_upload"
        ]
        
        # Ensure temp directory exists
        Path(self.temp_dir).mkdir(parents=True, exist_ok=True)
    
    async def upload_base64_file(self, page: Page, base64_data: str, filename: str, 
                               strategy: str = "auto", target_selector: str = None) -> Dict[str, Any]:
        """Main pipeline: Base64 → Temp File → Browser Upload with strategy selection"""
        try:
            upload_result = {
                "success": False,
                "strategy_used": None,
                "file_info": {},
                "upload_details": {},
                "fallback_attempts": []
            }
            
            # Step 1: Decode and validate base64 data
            file_data = await self._decode_and_validate_base64(base64_data, filename)
            if not file_data["success"]:
                return file_data
            
            # Step 2: Create secure temporary file
            temp_file_result = await self._create_temp_file(file_data["decoded_data"], filename)
            if not temp_file_result["success"]:
                return temp_file_result
            
            upload_result["file_info"] = temp_file_result
            
            # Step 3: Auto-detect best upload elements if no strategy specified
            if strategy == "auto":
                best_elements = await self._auto_detect_upload_elements(page)
                upload_result["detected_elements"] = best_elements
            
            # Step 4: Execute upload strategy with fallbacks
            if strategy == "auto":
                success = await self._execute_auto_upload(page, temp_file_result["file_path"], 
                                                        filename, target_selector)
            else:
                success = await self._execute_specific_strategy(page, strategy, 
                                                              temp_file_result["file_path"], 
                                                              filename, target_selector)
            
            upload_result.update(success)
            
            # Step 5: Cleanup temp file
            await self._cleanup_temp_file(temp_file_result["file_path"])
            
            return upload_result
            
        except Exception as e:
            logger.error(f"❌ Base64 upload pipeline failed: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def bulk_upload_base64_files(self, page: Page, files: List[Dict[str, str]], 
                                     strategy: str = "auto") -> Dict[str, Any]:
        """Bulk upload multiple base64 files with parallel processing"""
        try:
            bulk_result = {
                "total_files": len(files),
                "successful_uploads": 0,
                "failed_uploads": 0,
                "upload_results": [],
                "overall_success": False
            }
            
            # Process uploads with concurrency limit
            semaphore = asyncio.Semaphore(3)  # Limit concurrent uploads
            
            async def upload_single_file(file_data):
                async with semaphore:
                    return await self.upload_base64_file(
                        page, 
                        file_data["base64_data"], 
                        file_data["filename"], 
                        strategy,
                        file_data.get("target_selector")
                    )
            
            # Execute uploads concurrently
            upload_tasks = [upload_single_file(file_data) for file_data in files]
            results = await asyncio.gather(*upload_tasks, return_exceptions=True)
            
            # Process results
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    bulk_result["upload_results"].append({
                        "filename": files[i]["filename"],
                        "success": False,
                        "error": str(result)
                    })
                    bulk_result["failed_uploads"] += 1
                else:
                    bulk_result["upload_results"].append(result)
                    if result.get("success"):
                        bulk_result["successful_uploads"] += 1
                    else:
                        bulk_result["failed_uploads"] += 1
            
            bulk_result["overall_success"] = bulk_result["successful_uploads"] > 0
            bulk_result["success_rate"] = bulk_result["successful_uploads"] / len(files)
            
            return bulk_result
            
        except Exception as e:
            logger.error(f"❌ Bulk base64 upload failed: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def _decode_and_validate_base64(self, base64_data: str, filename: str) -> Dict[str, Any]:
        """Decode and validate base64 data"""
        try:
            # Remove data URL prefix if present
            if base64_data.startswith('data:'):
                base64_data = base64_data.split(',')[1]
            
            # Decode base64
            decoded_data = base64.b64decode(base64_data)
            
            # Validate with secure file handler if available
            if self.secure_file_handler:
                validation = self.secure_file_handler.validate_file_upload(filename, decoded_data)
                if not validation["valid"]:
                    return {"success": False, "errors": validation["errors"]}
            
            return {
                "success": True,
                "decoded_data": decoded_data,
                "file_size": len(decoded_data),
                "validation_passed": True
            }
            
        except Exception as e:
            return {"success": False, "error": f"Base64 decode failed: {str(e)}"}
    
    async def _create_temp_file(self, file_data: bytes, filename: str) -> Dict[str, Any]:
        """Create secure temporary file"""
        try:
            if self.secure_file_handler:
                return self.secure_file_handler.secure_save_file(filename, file_data, self.temp_dir)
            else:
                # Fallback to basic temp file creation
                safe_filename = self._make_safe_filename(filename)
                file_path = os.path.join(self.temp_dir, safe_filename)
                
                with open(file_path, 'wb') as f:
                    f.write(file_data)
                
                return {
                    "success": True,
                    "file_path": file_path,
                    "filename": safe_filename,
                    "file_size": len(file_data)
                }
                
        except Exception as e:
            return {"success": False, "error": f"Temp file creation failed: {str(e)}"}
    
    async def _auto_detect_upload_elements(self, page: Page) -> List[Dict[str, Any]]:
        """Auto-detect best file upload elements on the page"""
        try:
            upload_elements = []
            
            # Strategy 1: Direct file inputs
            file_inputs = await page.query_selector_all('input[type="file"]')
            for input_elem in file_inputs:
                element_data = await self._analyze_upload_element(input_elem, "file_input")
                upload_elements.append(element_data)
            
            # Strategy 2: Drag & drop zones
            drop_zones = await page.query_selector_all(
                '.dropzone, .drop-zone, .file-drop, [ondrop], [data-drop]'
            )
            for drop_elem in drop_zones:
                element_data = await self._analyze_upload_element(drop_elem, "drop_zone")
                upload_elements.append(element_data)
            
            # Strategy 3: Upload buttons that might trigger file dialogs
            upload_buttons = await page.query_selector_all(
                'button:has-text("upload"), .upload-btn, [data-upload], .file-upload'
            )
            for button_elem in upload_buttons:
                element_data = await self._analyze_upload_element(button_elem, "upload_button")
                upload_elements.append(element_data)
            
            # Sort by confidence/viability
            upload_elements.sort(key=lambda x: x.get("confidence_score", 0), reverse=True)
            
            return upload_elements
            
        except Exception as e:
            logger.error(f"❌ Upload element detection failed: {str(e)}")
            return []
    
    async def _analyze_upload_element(self, element: ElementHandle, element_type: str) -> Dict[str, Any]:
        """Analyze upload element for viability and generate smart selectors"""
        try:
            # Get basic element info
            tag_name = await element.evaluate('el => el.tagName.toLowerCase()')
            attributes = await element.evaluate('''el => {
                const attrs = {};
                for (let attr of el.attributes) {
                    attrs[attr.name] = attr.value;
                }
                return attrs;
            }''')
            
            # Check visibility
            is_visible = await element.is_visible()
            bounding_box = await element.bounding_box()
            
            # Generate confidence score
            confidence_score = await self._calculate_upload_confidence(
                element_type, attributes, is_visible, bounding_box
            )
            
            # Generate smart selectors
            smart_selectors = []
            if self.element_detector:
                smart_selectors = await self.element_detector._generate_smart_selectors(
                    element, tag_name, attributes
                )
            
            return {
                "element": element,
                "element_type": element_type,
                "tag_name": tag_name,
                "attributes": attributes,
                "is_visible": is_visible,
                "bounding_box": bounding_box,
                "confidence_score": confidence_score,
                "smart_selectors": smart_selectors
            }
            
        except Exception as e:
            return {"element": element, "error": str(e), "confidence_score": 0}
    
    async def _calculate_upload_confidence(self, element_type: str, attributes: Dict[str, str], 
                                         is_visible: bool, bounding_box: Dict) -> float:
        """Calculate confidence score for upload element viability"""
        confidence = 0.5  # Base confidence
        
        # Element type scoring
        if element_type == "file_input":
            confidence += 0.4
        elif element_type == "drop_zone":
            confidence += 0.3
        elif element_type == "upload_button":
            confidence += 0.2
        
        # Visibility scoring
        if is_visible:
            confidence += 0.2
        else:
            confidence -= 0.3
        
        # Size scoring (reasonable size elements are better)
        if bounding_box and bounding_box.get("width", 0) > 20 and bounding_box.get("height", 0) > 20:
            confidence += 0.1
        
        # Attribute scoring
        if "multiple" in attributes:
            confidence += 0.1
        if "accept" in attributes:
            confidence += 0.1
        if "required" in attributes:
            confidence += 0.05
        
        return min(confidence, 1.0)
    
    async def _execute_auto_upload(self, page: Page, file_path: str, filename: str, 
                                 target_selector: str = None) -> Dict[str, Any]:
        """Execute upload using auto-detected best strategy"""
        strategies_tried = []
        
        # Try direct file input first
        result = await self._execute_specific_strategy(page, "direct_file_input", 
                                                     file_path, filename, target_selector)
        strategies_tried.append({"strategy": "direct_file_input", "result": result})
        
        if result.get("success"):
            return {**result, "strategies_tried": strategies_tried}
        
        # Try drag & drop
        result = await self._execute_specific_strategy(page, "drag_drop_zone", 
                                                     file_path, filename, target_selector)
        strategies_tried.append({"strategy": "drag_drop_zone", "result": result})
        
        if result.get("success"):
            return {**result, "strategies_tried": strategies_tried}
        
        # Try JavaScript injection
        result = await self._execute_specific_strategy(page, "javascript_injection", 
                                                     file_path, filename, target_selector)
        strategies_tried.append({"strategy": "javascript_injection", "result": result})
        
        return {**result, "strategies_tried": strategies_tried}
    
    async def _execute_specific_strategy(self, page: Page, strategy: str, file_path: str, 
                                       filename: str, target_selector: str = None) -> Dict[str, Any]:
        """Execute specific upload strategy"""
        try:
            if strategy == "direct_file_input":
                return await self._upload_direct_file_input(page, file_path, target_selector)
            elif strategy == "drag_drop_zone":
                return await self._upload_drag_drop(page, file_path, filename, target_selector)
            elif strategy == "javascript_injection":
                return await self._upload_javascript_injection(page, file_path, filename)
            elif strategy == "hidden_input_injection":
                return await self._upload_hidden_input(page, file_path, filename)
            elif strategy == "clipboard_paste":
                return await self._upload_clipboard_paste(page, file_path, filename)
            else:
                return {"success": False, "error": f"Unknown strategy: {strategy}"}
                
        except Exception as e:
            return {"success": False, "error": f"Strategy {strategy} failed: {str(e)}"}
    
    async def _upload_direct_file_input(self, page: Page, file_path: str, 
                                      target_selector: str = None) -> Dict[str, Any]:
        """Upload via direct file input element"""
        try:
            if target_selector:
                file_input = await page.query_selector(target_selector)
            else:
                file_input = await page.query_selector('input[type="file"]')
            
            if not file_input:
                return {"success": False, "error": "No file input found"}
            
            await file_input.set_input_files(file_path)
            
            # Wait for potential upload indicators
            try:
                await page.wait_for_selector('.upload-success, .file-uploaded, .success', 
                                           timeout=5000)
            except Exception:
                pass  # Upload success indicators are optional
            
            return {
                "success": True,
                "strategy_used": "direct_file_input",
                "details": "File uploaded via direct file input"
            }
            
        except Exception as e:
            return {"success": False, "error": f"Direct file input upload failed: {str(e)}"}
    
    async def _upload_drag_drop(self, page: Page, file_path: str, filename: str, 
                              target_selector: str = None) -> Dict[str, Any]:
        """Upload via drag & drop simulation"""
        try:
            if target_selector:
                drop_zone = await page.query_selector(target_selector)
            else:
                drop_zone = await page.query_selector(
                    '.dropzone, .drop-zone, .file-drop, [ondrop]'
                )
            
            if not drop_zone:
                return {"success": False, "error": "No drop zone found"}
            
            # Read file data for drag & drop simulation
            with open(file_path, 'rb') as f:
                file_data = f.read()
            
            # Simulate drag & drop with file data
            await drop_zone.dispatch_event('dragover', {
                'dataTransfer': {
                    'files': [{
                        'name': filename,
                        'size': len(file_data),
                        'type': 'application/octet-stream'
                    }]
                }
            })
            
            await drop_zone.dispatch_event('drop', {
                'dataTransfer': {
                    'files': [{
                        'name': filename,
                        'size': len(file_data),
                        'type': 'application/octet-stream'
                    }]
                }
            })
            
            return {
                "success": True,
                "strategy_used": "drag_drop_zone",
                "details": "File uploaded via drag & drop simulation"
            }
            
        except Exception as e:
            return {"success": False, "error": f"Drag & drop upload failed: {str(e)}"}
    
    async def _upload_javascript_injection(self, page: Page, file_path: str, 
                                         filename: str) -> Dict[str, Any]:
        """Upload via JavaScript injection"""
        try:
            # Read file as base64 for JavaScript injection
            with open(file_path, 'rb') as f:
                file_data = f.read()
            
            base64_data = base64.b64encode(file_data).decode('utf-8')
            
            # Inject JavaScript to handle file upload
            js_code = f'''
            (function() {{
                // Create a virtual file
                const byteString = atob('{base64_data}');
                const arrayBuffer = new ArrayBuffer(byteString.length);
                const uint8Array = new Uint8Array(arrayBuffer);
                for (let i = 0; i < byteString.length; i++) {{
                    uint8Array[i] = byteString.charCodeAt(i);
                }}
                
                const blob = new Blob([arrayBuffer]);
                const file = new File([blob], '{filename}', {{
                    type: 'application/octet-stream'
                }});
                
                // Try to find file input and assign file
                const fileInputs = document.querySelectorAll('input[type="file"]');
                if (fileInputs.length > 0) {{
                    const fileInput = fileInputs[0];
                    const dataTransfer = new DataTransfer();
                    dataTransfer.items.add(file);
                    fileInput.files = dataTransfer.files;
                    
                    // Trigger change event
                    fileInput.dispatchEvent(new Event('change', {{ bubbles: true }}));
                    return true;
                }}
                
                return false;
            }})();
            '''
            
            result = await page.evaluate(js_code)
            
            if result:
                return {
                    "success": True,
                    "strategy_used": "javascript_injection",
                    "details": "File uploaded via JavaScript injection"
                }
            else:
                return {"success": False, "error": "JavaScript injection failed to find target"}
                
        except Exception as e:
            return {"success": False, "error": f"JavaScript injection failed: {str(e)}"}
    
    async def _upload_hidden_input(self, page: Page, file_path: str, filename: str) -> Dict[str, Any]:
        """Upload via hidden input manipulation"""
        # Implementation for hidden input strategy
        return {"success": False, "error": "Hidden input strategy not implemented yet"}
    
    async def _upload_clipboard_paste(self, page: Page, file_path: str, filename: str) -> Dict[str, Any]:
        """Upload via clipboard paste simulation"""
        # Implementation for clipboard paste strategy
        return {"success": False, "error": "Clipboard paste strategy not implemented yet"}
    
    def _make_safe_filename(self, filename: str) -> str:
        """Create safe filename for temporary storage"""
        safe_name = "".join(c for c in filename if c.isalnum() or c in '._-')
        return safe_name[:100]  # Limit length
    
    async def _cleanup_temp_file(self, file_path: str):
        """Clean up temporary file"""
        try:
            if os.path.exists(file_path):
                os.unlink(file_path)
        except Exception as e:
            logger.warning(f"⚠️ Failed to cleanup temp file {file_path}: {str(e)}")
