"""
AI Agent Coordination System
Prevents conflicts between human intervention and AI agent human-in-the-loop systems
"""
import asyncio
import logging
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from enum import Enum

class CoordinationState(str, Enum):
    AVAILABLE = "available"
    AI_AGENT_ACTIVE = "ai_agent_active" 
    HUMAN_INTERVENTION_ACTIVE = "human_intervention_active"
    COORDINATION_CONFLICT = "coordination_conflict"

class AgentCoordinator:
    """Coordinates between AI agents and human intervention systems"""
    
    def __init__(self):
        self.logger = logging.getLogger("agent_coordinator")
        self.current_state = CoordinationState.AVAILABLE
        self.active_agent_id: Optional[str] = None
        self.active_intervention_id: Optional[str] = None
        self.state_changed_at = datetime.now()
        self.coordination_locks: Dict[str, asyncio.Lock] = {}
    
    async def request_browser_control(self, 
                                    requester_id: str, 
                                    requester_type: str,
                                    timeout_seconds: int = 300) -> Dict[str, Any]:
        """Request exclusive browser control"""
        try:
            # Check current state
            if self.current_state == CoordinationState.AVAILABLE:
                # Grant control
                if requester_type == "ai_agent":
                    self.current_state = CoordinationState.AI_AGENT_ACTIVE
                    self.active_agent_id = requester_id
                elif requester_type == "human_intervention":
                    self.current_state = CoordinationState.HUMAN_INTERVENTION_ACTIVE
                    self.active_intervention_id = requester_id
                
                self.state_changed_at = datetime.now()
                
                self.logger.info(f"🎯 Browser control granted to {requester_type}: {requester_id}")
                
                return {
                    "success": True,
                    "granted": True,
                    "state": self.current_state,
                    "message": f"Browser control granted to {requester_type}",
                    "requester_id": requester_id,
                    "expires_at": (datetime.now() + timedelta(seconds=timeout_seconds)).isoformat()
                }
            
            else:
                # Control already taken
                current_controller = self.active_agent_id or self.active_intervention_id
                
                return {
                    "success": True,
                    "granted": False,
                    "state": self.current_state,
                    "message": f"Browser control currently held by: {current_controller}",
                    "current_controller": current_controller,
                    "wait_required": True
                }
        
        except Exception as e:
            self.logger.error(f"Error requesting browser control: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def release_browser_control(self, requester_id: str) -> Dict[str, Any]:
        """Release browser control"""
        try:
            # Verify requester has control
            if (self.active_agent_id == requester_id or 
                self.active_intervention_id == requester_id):
                
                old_state = self.current_state
                self.current_state = CoordinationState.AVAILABLE
                self.active_agent_id = None
                self.active_intervention_id = None
                self.state_changed_at = datetime.now()
                
                self.logger.info(f"🔓 Browser control released by: {requester_id}")
                
                return {
                    "success": True,
                    "message": "Browser control released",
                    "previous_state": old_state,
                    "current_state": self.current_state
                }
            
            else:
                return {
                    "success": False,
                    "message": f"Requester {requester_id} does not have browser control",
                    "current_controller": self.active_agent_id or self.active_intervention_id
                }
        
        except Exception as e:
            self.logger.error(f"Error releasing browser control: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_coordination_status(self) -> Dict[str, Any]:
        """Get current coordination status"""
        return {
            "state": self.current_state,
            "active_agent_id": self.active_agent_id,
            "active_intervention_id": self.active_intervention_id,
            "state_changed_at": self.state_changed_at.isoformat(),
            "browser_available": self.current_state == CoordinationState.AVAILABLE
        }
    
    async def wait_for_availability(self, timeout_seconds: int = 300) -> bool:
        """Wait for browser to become available"""
        start_time = datetime.now()
        
        while (datetime.now() - start_time).seconds < timeout_seconds:
            if self.current_state == CoordinationState.AVAILABLE:
                return True
            await asyncio.sleep(1)
        
        return False

# Global coordinator instance
coordination_manager = AgentCoordinator()