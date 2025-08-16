"""
Security and AI detection routes module
Handles all security, permissions, and AI-powered element detection endpoints
"""
from fastapi import APIRouter, File, UploadFile

def create_security_router(browser_automation, permission_manager, 
                          secure_file_handler, element_detector, upload_pipeline) -> APIRouter:
    """Create security router with lazy initialization"""
    router = APIRouter(tags=["security"])
    
    # ===== SECURITY ENDPOINTS =====
    
    @router.get("/security/permissions/status")
    async def get_permission_status():
        """Get current permission status and directory information"""
        return permission_manager.check_directory_permissions()
    
    @router.post("/security/permissions/setup")
    async def setup_secure_directories():
        """Setup secure directories with proper permissions"""
        return permission_manager.setup_directory_permissions()
    
    @router.get("/security/permissions/stats")
    async def get_directory_stats():
        """Get directory statistics and information"""
        return permission_manager.get_directory_stats()
    
    @router.post("/security/permissions/cleanup")
    async def cleanup_temp_files(max_age_hours: int = 24):
        """Clean up temporary files and maintain security"""
        return permission_manager.cleanup_temp_files(max_age_hours)
    
    @router.get("/security/file/info")
    async def get_file_info(file_path: str):
        """Get comprehensive file information with security details"""
        return secure_file_handler.get_file_info(file_path)
    
    @router.post("/security/file/validate")
    async def validate_file_upload(file: UploadFile = File(...)):
        """Validate file upload with security checks"""
        file_data = await file.read()
        return secure_file_handler.validate_file_upload(file.filename, file_data)
    
    @router.delete("/security/file/delete")
    async def secure_delete_file(file_path: str):
        """Securely delete file with permission checks"""
        return secure_file_handler.secure_delete_file(file_path)
    
    @router.post("/security/cleanup/comprehensive")
    async def comprehensive_security_cleanup():
        """Perform comprehensive security cleanup"""
        results = {
            "permission_cleanup": permission_manager.cleanup_temp_files(),
            "file_cleanup": secure_file_handler.cleanup_old_files(),
            "directory_status": permission_manager.check_directory_permissions()
        }
        return results
    
    # ===== AI DETECTION ENDPOINTS =====
    
    @router.post("/automation/element/classify")
    async def classify_page_element(selector: str):
        """AI-powered element classification with security assessment"""
        if not browser_automation.page:
            return {"error": "No active page session"}
        
        try:
            element = await browser_automation.page.query_selector(selector)
            if not element:
                return {"error": f"Element not found: {selector}"}
            
            return await element_detector.classify_element(element)
        except Exception as e:
            return {"error": f"Element classification failed: {str(e)}"}
    
    @router.post("/automation/element/find_by_intent")
    async def find_elements_by_intent(intent: str):
        """Find elements based on AI-classified intent"""
        if not browser_automation.page:
            return {"error": "No active page session"}
        
        return await element_detector.find_elements_by_intent(browser_automation.page, intent)
    
    @router.get("/automation/page/interaction_map")
    async def get_page_interaction_map():
        """Generate comprehensive AI-powered interaction map for current page"""
        if not browser_automation.page:
            return {"error": "No active page session"}
        
        return await element_detector.get_page_interaction_map(browser_automation.page)
    
    @router.post("/automation/element/multi_strategy_detect")
    async def multi_strategy_element_detection(target_purpose: str = None):
        """Advanced multi-strategy element detection with purpose classification"""
        if not browser_automation.page:
            return {"error": "No active page session"}
        
        return await element_detector.multi_strategy_element_detection(
            browser_automation.page, target_purpose
        )
    
    @router.get("/automation/element/auto_detect_uploads")
    async def auto_detect_upload_elements():
        """Auto-detect best file upload elements on current page"""
        if not browser_automation.page:
            return {"error": "No active page session"}
        
        return await upload_pipeline._auto_detect_upload_elements(browser_automation.page)
    
    # ===== BASE64 FILE UPLOAD PIPELINE ENDPOINTS =====
    
    @router.post("/automation/upload/base64_file")
    async def upload_base64_file(base64_data: str, filename: str, 
                                strategy: str = "auto", target_selector: str = None):
        """Upload file from base64 data using advanced multi-strategy pipeline"""
        if not browser_automation.page:
            return {"error": "No active page session"}
        
        return await upload_pipeline.upload_base64_file(
            browser_automation.page, base64_data, filename, strategy, target_selector
        )
    
    @router.post("/automation/upload/bulk_base64_files")
    async def bulk_upload_base64_files(files: list, strategy: str = "auto"):
        """Bulk upload multiple base64 files with parallel processing"""
        if not browser_automation.page:
            return {"error": "No active page session"}
        
        return await upload_pipeline.bulk_upload_base64_files(browser_automation.page, files, strategy)
    
    @router.get("/automation/upload/strategies")
    async def get_upload_strategies():
        """Get available upload strategies and their descriptions"""
        return {
            "available_strategies": upload_pipeline.upload_strategies,
            "strategy_descriptions": {
                "auto": "Automatically detect and use best strategy with fallbacks",
                "direct_file_input": "Upload via standard file input elements",
                "drag_drop_zone": "Upload via drag & drop zone simulation", 
                "javascript_injection": "Upload via JavaScript file injection",
                "hidden_input_injection": "Upload via hidden input manipulation",
                "clipboard_paste": "Upload via clipboard paste simulation",
                "ajax_upload": "Upload via AJAX/fetch API injection"
            }
        }
    
    return router
