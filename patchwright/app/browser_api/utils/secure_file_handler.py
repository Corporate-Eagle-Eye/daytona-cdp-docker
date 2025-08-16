"""
Secure File Handler with Permission Management
Enhanced file operations with security and permission checks
"""
import os
import stat
import time
from pathlib import Path
from typing import Dict, Any
import hashlib
import logging
import mimetypes

logger = logging.getLogger(__name__)

class SecureFileHandler:
    """Secure file handling with proper permission management"""
    
    def __init__(self):
        self.upload_dir = "/tmp/automation_uploads"
        self.base64_dir = "/tmp/base64_uploads"
        self.max_file_size = 100 * 1024 * 1024  # 100MB
        self.allowed_extensions = {
            '.pdf', '.doc', '.docx', '.txt', '.csv', '.xlsx', '.xls',
            '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.svg',
            '.zip', '.rar', '.7z', '.tar', '.gz', '.json', '.xml',
            '.mp4', '.avi', '.mov', '.wmv', '.flv', '.webm',
            '.mp3', '.wav', '.ogg', '.m4a'
        }
        
        # Ensure directories exist with proper permissions
        self._setup_secure_directories()
    
    def _setup_secure_directories(self):
        """Setup directories with secure permissions"""
        for directory in [self.upload_dir, self.base64_dir]:
            try:
                Path(directory).mkdir(parents=True, exist_ok=True)
                
                # Set secure permissions: owner rwx, group rx, others none
                os.chmod(directory, stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP)
                logger.info(f"✅ Secure directory setup: {directory}")
            except Exception as e:
                logger.error(f"❌ Failed to setup secure directory {directory}: {str(e)}")
    
    def validate_file_upload(self, filename: str, file_data: bytes) -> Dict[str, Any]:
        """Validate file before upload with security checks"""
        validation_result = {
            "valid": True,
            "errors": [],
            "warnings": [],
            "metadata": {}
        }
        
        # Check file size
        file_size = len(file_data)
        if file_size > self.max_file_size:
            validation_result["valid"] = False
            validation_result["errors"].append(f"File size ({file_size} bytes) exceeds limit ({self.max_file_size} bytes)")
        
        # Check file extension
        file_ext = Path(filename).suffix.lower()
        if file_ext not in self.allowed_extensions:
            validation_result["valid"] = False
            validation_result["errors"].append(f"File extension '{file_ext}' not allowed")
        
        # Check filename for suspicious patterns
        suspicious_filename_patterns = ['../', '.\\', '<', '>', ':', '"', '|', '?', '*']
        for pattern in suspicious_filename_patterns:
            if pattern in filename:
                validation_result["valid"] = False
                validation_result["errors"].append("Suspicious characters in filename")
                break
        
        # Check for suspicious content (basic malware detection)
        suspicious_patterns = [
            b'<script', b'javascript:', b'vbscript:', b'<?php',
            b'<%', b'<iframe', b'eval(', b'document.write'
        ]
        file_start = file_data[:2048]  # Check first 2KB
        for pattern in suspicious_patterns:
            if pattern in file_start:
                validation_result["valid"] = False
                validation_result["errors"].append("Suspicious content detected")
                break
        
        # Generate file hash for integrity
        file_hash = hashlib.sha256(file_data).hexdigest()
        validation_result["metadata"]["file_hash"] = file_hash
        validation_result["metadata"]["file_size"] = file_size
        validation_result["metadata"]["mime_type"] = mimetypes.guess_type(filename)[0]
        
        # Check for empty files
        if file_size == 0:
            validation_result["warnings"].append("File is empty")
        
        return validation_result
    
    def secure_save_file(self, filename: str, file_data: bytes, directory: str = None) -> Dict[str, Any]:
        """Securely save file with proper permissions"""
        if directory is None:
            directory = self.upload_dir
        
        try:
            # Validate file first
            validation = self.validate_file_upload(filename, file_data)
            if not validation["valid"]:
                return {
                    "success": False,
                    "error": "File validation failed",
                    "validation_errors": validation["errors"]
                }
            
            # Create secure filename (prevent directory traversal)
            safe_filename = self._create_safe_filename(filename)
            file_path = os.path.join(directory, safe_filename)
            
            # Ensure directory exists
            Path(directory).mkdir(parents=True, exist_ok=True)
            
            # Ensure we're not overwriting existing files
            if os.path.exists(file_path):
                base_name = Path(safe_filename).stem
                extension = Path(safe_filename).suffix
                counter = 1
                while os.path.exists(file_path):
                    safe_filename = f"{base_name}_{counter}{extension}"
                    file_path = os.path.join(directory, safe_filename)
                    counter += 1
            
            # Write file with secure permissions
            with open(file_path, 'wb') as f:
                f.write(file_data)
            
            # Set secure file permissions: owner rw, group r, others none
            os.chmod(file_path, stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP)
            
            logger.info(f"✅ Securely saved file: {file_path}")
            
            return {
                "success": True,
                "file_path": file_path,
                "filename": safe_filename,
                "file_hash": validation["metadata"]["file_hash"],
                "file_size": len(file_data),
                "mime_type": validation["metadata"]["mime_type"],
                "warnings": validation["warnings"]
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to save file: {str(e)}")
            return {
                "success": False,
                "error": f"Failed to save file: {str(e)}"
            }
    
    def _create_safe_filename(self, filename: str) -> str:
        """Create safe filename preventing directory traversal and special characters"""
        # Remove directory traversal attempts
        safe_name = os.path.basename(filename)
        
        # Replace problematic characters
        unsafe_chars = ['<', '>', ':', '"', '|', '?', '*', '\\', '/', '\x00']
        for char in unsafe_chars:
            safe_name = safe_name.replace(char, '_')
        
        # Remove leading dots (hidden files)
        while safe_name.startswith('.'):
            safe_name = safe_name[1:]
        
        # Ensure filename isn't empty after cleaning
        if not safe_name.strip():
            safe_name = f"file_{int(time.time())}"
        
        # Limit filename length
        if len(safe_name) > 100:
            name_part = safe_name[:95]
            ext_part = Path(safe_name).suffix
            safe_name = name_part + ext_part
        
        return safe_name
    
    def secure_delete_file(self, file_path: str) -> Dict[str, Any]:
        """Securely delete file with permission checks"""
        try:
            if not os.path.exists(file_path):
                return {"success": False, "error": "File does not exist"}
            
            # Check if we have permission to delete
            if not os.access(file_path, os.W_OK):
                return {"success": False, "error": "No permission to delete file"}
            
            # Verify file is in allowed directories
            allowed_dirs = [self.upload_dir, self.base64_dir, "/tmp/screenshots"]
            file_parent = str(Path(file_path).parent)
            if not any(file_parent.startswith(allowed_dir) for allowed_dir in allowed_dirs):
                return {"success": False, "error": "File not in allowed directory"}
            
            # Secure delete (overwrite with random data before unlinking)
            file_size = os.path.getsize(file_path)
            with open(file_path, 'r+b') as f:
                f.write(os.urandom(file_size))
                f.flush()
                os.fsync(f.fileno())
            
            os.unlink(file_path)
            
            logger.info(f"✅ Securely deleted file: {file_path}")
            return {"success": True, "message": f"File {file_path} securely deleted"}
            
        except Exception as e:
            logger.error(f"❌ Failed to delete file {file_path}: {str(e)}")
            return {"success": False, "error": f"Failed to delete file: {str(e)}"}
    
    def cleanup_old_files(self, max_age_hours: int = 24) -> Dict[str, Any]:
        """Clean up old files with permission checks"""
        import time
        
        cleanup_results = {
            "files_cleaned": 0,
            "total_size_freed": 0,
            "errors": []
        }
        
        current_time = time.time()
        max_age_seconds = max_age_hours * 3600
        
        for directory in [self.upload_dir, self.base64_dir]:
            try:
                if not os.path.exists(directory):
                    continue
                    
                for file_path in Path(directory).glob("*"):
                    if file_path.is_file():
                        file_age = current_time - file_path.stat().st_mtime
                        if file_age > max_age_seconds:
                            try:
                                file_size = file_path.stat().st_size
                                file_path.unlink()
                                cleanup_results["files_cleaned"] += 1
                                cleanup_results["total_size_freed"] += file_size
                            except PermissionError:
                                cleanup_results["errors"].append(f"Permission denied: {file_path}")
                            except Exception as e:
                                cleanup_results["errors"].append(f"Error deleting {file_path}: {str(e)}")
            
            except Exception as e:
                cleanup_results["errors"].append(f"Error accessing directory {directory}: {str(e)}")
        
        cleanup_results["size_freed_mb"] = round(cleanup_results["total_size_freed"] / (1024*1024), 2)
        return cleanup_results
    
    def get_file_info(self, file_path: str) -> Dict[str, Any]:
        """Get comprehensive file information"""
        try:
            if not os.path.exists(file_path):
                return {"success": False, "error": "File does not exist"}
            
            file_stat = os.stat(file_path)
            file_info = {
                "success": True,
                "filename": os.path.basename(file_path),
                "file_path": file_path,
                "size_bytes": file_stat.st_size,
                "size_mb": round(file_stat.st_size / (1024*1024), 2),
                "created_time": file_stat.st_ctime,
                "modified_time": file_stat.st_mtime,
                "permissions": oct(stat.S_IMODE(file_stat.st_mode)),
                "mime_type": mimetypes.guess_type(file_path)[0],
                "extension": Path(file_path).suffix.lower(),
                "is_readable": os.access(file_path, os.R_OK),
                "is_writable": os.access(file_path, os.W_OK),
            }
            
            # Calculate file hash if file is small enough
            if file_stat.st_size < 10 * 1024 * 1024:  # 10MB limit for hashing
                try:
                    with open(file_path, 'rb') as f:
                        file_info["file_hash"] = hashlib.sha256(f.read()).hexdigest()
                except Exception:
                    file_info["file_hash"] = "unavailable"
            
            return file_info
            
        except Exception as e:
            return {"success": False, "error": f"Failed to get file info: {str(e)}"}
