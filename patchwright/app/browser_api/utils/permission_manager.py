"""
Directory Permission Management for Browser Automation
Ensures proper permissions for file operations and security
"""
import os
import stat
import subprocess
from pathlib import Path
from typing import Dict, List, Optional
import time
import logging

logger = logging.getLogger(__name__)

class PermissionManager:
    """Manage directory and file permissions for browser automation"""
    
    def __init__(self):
        self.required_dirs = [
            "/tmp/automation_uploads",
            "/tmp/base64_uploads", 
            "/tmp/screenshots",
            "/tmp/recordings",
            "/app/logs",
            "/app/cache"
        ]
        
    def setup_directory_permissions(self) -> Dict[str, bool]:
        """Setup all required directories with proper permissions"""
        results = {}
        
        for dir_path in self.required_dirs:
            try:
                # Create directory if it doesn't exist
                Path(dir_path).mkdir(parents=True, exist_ok=True)
                
                # Set permissions: owner read/write/execute, group read/execute, others none
                os.chmod(dir_path, stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP)
                
                results[dir_path] = True
                logger.info(f"✅ Directory setup: {dir_path}")
                
            except Exception as e:
                results[dir_path] = False
                logger.error(f"❌ Failed to setup {dir_path}: {str(e)}")
        
        return results
    
    def set_secure_file_permissions(self, file_path: str) -> bool:
        """Set secure permissions for uploaded files"""
        try:
            # Owner read/write, group read, others none
            os.chmod(file_path, stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP)
            return True
        except Exception as e:
            logger.error(f"❌ Failed to set permissions for {file_path}: {str(e)}")
            return False
    
    def cleanup_temp_files(self, max_age_hours: int = 24) -> Dict[str, int]:
        """Clean up temporary files older than specified hours"""
        cleanup_results = {}
        current_time = time.time()
        max_age_seconds = max_age_hours * 3600
        
        for dir_path in self.required_dirs:
            if not os.path.exists(dir_path):
                cleanup_results[dir_path] = 0
                continue
                
            cleaned_count = 0
            try:
                for file_path in Path(dir_path).rglob("*"):
                    if file_path.is_file():
                        file_age = current_time - file_path.stat().st_mtime
                        if file_age > max_age_seconds:
                            file_path.unlink()
                            cleaned_count += 1
                            
                cleanup_results[dir_path] = cleaned_count
                logger.info(f"🧹 Cleaned {cleaned_count} files from {dir_path}")
                
            except Exception as e:
                cleanup_results[dir_path] = -1
                logger.error(f"❌ Cleanup failed for {dir_path}: {str(e)}")
        
        return cleanup_results
    
    def check_directory_permissions(self) -> Dict[str, Dict[str, any]]:
        """Check current directory permissions"""
        permission_status = {}
        
        for dir_path in self.required_dirs:
            if not os.path.exists(dir_path):
                permission_status[dir_path] = {"exists": False}
                continue
            
            try:
                dir_stat = os.stat(dir_path)
                permissions = {
                    "exists": True,
                    "readable": os.access(dir_path, os.R_OK),
                    "writable": os.access(dir_path, os.W_OK),
                    "executable": os.access(dir_path, os.X_OK),
                    "owner_permissions": oct(stat.S_IMODE(dir_stat.st_mode)),
                    "size_mb": sum(f.stat().st_size for f in Path(dir_path).rglob("*") if f.is_file()) / (1024*1024)
                }
                permission_status[dir_path] = permissions
                
            except Exception as e:
                permission_status[dir_path] = {"exists": True, "error": str(e)}
        
        return permission_status
    
    def ensure_directory_exists(self, dir_path: str) -> bool:
        """Ensure a directory exists with proper permissions"""
        try:
            Path(dir_path).mkdir(parents=True, exist_ok=True)
            os.chmod(dir_path, stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP)
            return True
        except Exception as e:
            logger.error(f"Failed to ensure directory {dir_path}: {str(e)}")
            return False
    
    def get_directory_stats(self) -> Dict[str, Dict[str, any]]:
        """Get comprehensive directory statistics"""
        stats = {}
        
        for dir_path in self.required_dirs:
            if not os.path.exists(dir_path):
                stats[dir_path] = {"exists": False}
                continue
            
            try:
                files = list(Path(dir_path).rglob("*"))
                file_count = len([f for f in files if f.is_file()])
                total_size = sum(f.stat().st_size for f in files if f.is_file())
                
                stats[dir_path] = {
                    "exists": True,
                    "file_count": file_count,
                    "total_size_bytes": total_size,
                    "total_size_mb": round(total_size / (1024*1024), 2),
                    "readable": os.access(dir_path, os.R_OK),
                    "writable": os.access(dir_path, os.W_OK),
                    "permissions": oct(stat.S_IMODE(os.stat(dir_path).st_mode))
                }
            except Exception as e:
                stats[dir_path] = {"exists": True, "error": str(e)}
        
        return stats
