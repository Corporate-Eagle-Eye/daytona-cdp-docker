"""
Advanced State Management System for Browser Automation
Handles page state tracking, cross-page data persistence, and workflow context.
"""
import asyncio
import json
import time
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import hashlib

class PageStateType(Enum):
    """Types of page states"""
    STATIC = "static"
    DYNAMIC = "dynamic"
    SPA = "spa"
    AJAX_HEAVY = "ajax_heavy"
    FORM_BASED = "form_based"

@dataclass
class PageState:
    """Individual page state snapshot"""
    url: str
    title: str
    html_hash: str
    timestamp: datetime
    dom_elements_count: int
    page_type: PageStateType
    metadata: Dict[str, Any] = field(default_factory=dict)
    extracted_data: Dict[str, Any] = field(default_factory=dict)
    interactions_performed: List[str] = field(default_factory=list)
    load_time: float = 0.0
    ready_state: str = ""

@dataclass
class SessionState:
    """Cross-page session state"""
    session_id: str
    start_time: datetime
    pages_visited: List[PageState] = field(default_factory=list)
    global_data: Dict[str, Any] = field(default_factory=dict)
    cookies: Dict[str, Any] = field(default_factory=dict)
    local_storage: Dict[str, str] = field(default_factory=dict)
    workflow_variables: Dict[str, Any] = field(default_factory=dict)
    
class SmartStateManager:
    """Advanced state management for sophisticated web flows"""
    
    def __init__(self, logger):
        self.logger = logger
        self.current_session: Optional[SessionState] = None
        self.page_states: Dict[str, PageState] = {}  # url -> PageState
        self.session_history: Dict[str, SessionState] = {}
        self.change_listeners: List[callable] = []
        self.monitoring_enabled = False
        
    def start_session(self, session_id: str = None) -> str:
        """Start a new session for state tracking"""
        if session_id is None:
            session_id = f"session_{int(time.time())}_{hash(time.time()) % 10000}"
        
        self.current_session = SessionState(
            session_id=session_id,
            start_time=datetime.now()
        )
        
        self.session_history[session_id] = self.current_session
        self.logger.info(f"Started new session: {session_id}")
        
        return session_id
    
    async def capture_page_state(self, page, interaction_type: str = None) -> PageState:
        """Capture current page state with comprehensive information"""
        try:
            url = page.url
            title = await page.title()
            
            # Get HTML content and create hash for change detection
            html_content = await page.content()
            html_hash = hashlib.md5(html_content.encode()).hexdigest()
            
            # Determine page type
            page_type = await self._analyze_page_type(page)
            
            # Get DOM elements count
            elements_count = await page.evaluate("""
            () => document.querySelectorAll('*').length
            """)
            
            # Get page metadata
            metadata = await page.evaluate("""
            () => ({
                readyState: document.readyState,
                referrer: document.referrer,
                domain: document.domain,
                viewport: {
                    width: window.innerWidth,
                    height: window.innerHeight
                },
                scroll: {
                    x: window.scrollX,
                    y: window.scrollY
                },
                documentSize: {
                    width: document.documentElement.scrollWidth,
                    height: document.documentElement.scrollHeight
                },
                forms: document.forms.length,
                links: document.links.length,
                images: document.images.length
            })
            """)
            
            # Create page state
            page_state = PageState(
                url=url,
                title=title,
                html_hash=html_hash,
                timestamp=datetime.now(),
                dom_elements_count=elements_count,
                page_type=page_type,
                metadata=metadata,
                ready_state=metadata.get('readyState', 'unknown')
            )
            
            # Add interaction if specified
            if interaction_type:
                page_state.interactions_performed.append(
                    f"{interaction_type}@{datetime.now().isoformat()}"
                )
            
            # Store in session if available
            if self.current_session:
                self.current_session.pages_visited.append(page_state)
                
                # Update global data with page data
                self._update_global_data(page_state)
            
            # Store in page states map
            self.page_states[url] = page_state
            
            # Notify listeners
            await self._notify_state_change("page_captured", page_state)
            
            return page_state
            
        except Exception as e:
            self.logger.error(f"Error capturing page state: {e}")
            raise
    
    async def _analyze_page_type(self, page) -> PageStateType:
        """Analyze the page to determine its type"""
        try:
            analysis = await page.evaluate("""
            () => {
                const hasReactRoot = !!document.querySelector('[data-reactroot], #root, #react-root');
                const hasVueApp = !!document.querySelector('[data-v-], .vue-app');
                const hasAngularApp = !!document.querySelector('[ng-app], [ng-controller]');
                const hasAjaxIndicators = document.querySelectorAll('script').length > 5;
                const formCount = document.forms.length;
                const isSPA = hasReactRoot || hasVueApp || hasAngularApp || 
                           window.history.pushState !== undefined;
                
                return {
                    isSPA,
                    hasReactRoot,
                    hasVueApp, 
                    hasAngularApp,
                    hasAjaxIndicators,
                    formCount,
                    scriptCount: document.scripts.length
                };
            }
            """)
            
            if analysis['isSPA']:
                return PageStateType.SPA
            elif analysis['formCount'] > 2:
                return PageStateType.FORM_BASED
            elif analysis['hasAjaxIndicators'] and analysis['scriptCount'] > 10:
                return PageStateType.AJAX_HEAVY
            elif analysis['scriptCount'] < 3:
                return PageStateType.STATIC
            else:
                return PageStateType.DYNAMIC
                
        except Exception:
            return PageStateType.STATIC
    
    def _update_global_data(self, page_state: PageState):
        """Update global session data with page information"""
        if not self.current_session:
            return
            
        global_data = self.current_session.global_data
        
        # Track visited URLs
        if 'visited_urls' not in global_data:
            global_data['visited_urls'] = []
        if page_state.url not in global_data['visited_urls']:
            global_data['visited_urls'].append(page_state.url)
        
        # Track domains
        if 'domains' not in global_data:
            global_data['domains'] = set()
        from urllib.parse import urlparse
        domain = urlparse(page_state.url).netloc
        global_data['domains'].add(domain)
        global_data['domains'] = list(global_data['domains'])  # Convert back to list for JSON serialization
        
        # Aggregate metadata
        if 'total_forms' not in global_data:
            global_data['total_forms'] = 0
        global_data['total_forms'] += page_state.metadata.get('forms', 0)
        
        if 'total_images' not in global_data:
            global_data['total_images'] = 0
        global_data['total_images'] += page_state.metadata.get('images', 0)
        
        # Track page types
        if 'page_types' not in global_data:
            global_data['page_types'] = {}
        page_type = page_state.page_type.value
        global_data['page_types'][page_type] = global_data['page_types'].get(page_type, 0) + 1
    
    async def detect_page_changes(self, page) -> Dict[str, Any]:
        """Detect changes in page state since last capture"""
        current_url = page.url
        
        if current_url not in self.page_states:
            return {"changed": True, "reason": "first_visit"}
        
        previous_state = self.page_states[current_url]
        
        # Get current HTML hash
        current_html = await page.content()
        current_hash = hashlib.md5(current_html.encode()).hexdigest()
        
        changes = {
            "changed": current_hash != previous_state.html_hash,
            "html_changed": current_hash != previous_state.html_hash,
            "time_since_last": (datetime.now() - previous_state.timestamp).total_seconds()
        }
        
        if changes["changed"]:
            # Get current elements count for comparison
            current_elements = await page.evaluate("""
            () => document.querySelectorAll('*').length
            """)
            
            changes["elements_changed"] = current_elements != previous_state.dom_elements_count
            changes["elements_delta"] = current_elements - previous_state.dom_elements_count
        
        return changes
    
    async def wait_for_stable_state(self, page, timeout: int = 10, stability_time: int = 2) -> bool:
        """Wait for page to reach a stable state (no changes for specified time)"""
        stable_count = 0
        last_hash = None
        
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                current_html = await page.content()
                current_hash = hashlib.md5(current_html.encode()).hexdigest()
                
                if current_hash == last_hash:
                    stable_count += 1
                    if stable_count >= stability_time:
                        return True
                else:
                    stable_count = 0
                    last_hash = current_hash
                
                await asyncio.sleep(1)
                
            except Exception as e:
                self.logger.warning(f"Error while waiting for stable state: {e}")
                break
        
        return False
    
    def store_workflow_data(self, key: str, value: Any):
        """Store data that persists across workflow steps"""
        if not self.current_session:
            self.start_session()
        
        self.current_session.workflow_variables[key] = value
        self.logger.debug(f"Stored workflow data: {key}")
    
    def get_workflow_data(self, key: str, default: Any = None) -> Any:
        """Retrieve workflow data"""
        if not self.current_session:
            return default
        
        return self.current_session.workflow_variables.get(key, default)
    
    def get_session_summary(self, session_id: str = None) -> Dict[str, Any]:
        """Get comprehensive session summary"""
        session = self.current_session if session_id is None else self.session_history.get(session_id)
        
        if not session:
            return {"error": "Session not found"}
        
        return {
            "session_id": session.session_id,
            "start_time": session.start_time.isoformat(),
            "duration": (datetime.now() - session.start_time).total_seconds(),
            "pages_visited": len(session.pages_visited),
            "unique_domains": len(set(page.metadata.get('domain', '') for page in session.pages_visited)),
            "total_interactions": sum(len(page.interactions_performed) for page in session.pages_visited),
            "page_types": session.global_data.get('page_types', {}),
            "workflow_variables": list(session.workflow_variables.keys()),
            "recent_pages": [
                {
                    "url": page.url,
                    "title": page.title,
                    "timestamp": page.timestamp.isoformat(),
                    "type": page.page_type.value
                }
                for page in session.pages_visited[-5:]  # Last 5 pages
            ]
        }
    
    def add_change_listener(self, callback: callable):
        """Add a callback for state changes"""
        self.change_listeners.append(callback)
    
    async def _notify_state_change(self, event_type: str, data: Any):
        """Notify all registered listeners of state changes"""
        for callback in self.change_listeners:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(event_type, data)
                else:
                    callback(event_type, data)
            except Exception as e:
                self.logger.error(f"Error in state change listener: {e}")
    
    def enable_monitoring(self):
        """Enable continuous state monitoring"""
        self.monitoring_enabled = True
    
    def disable_monitoring(self):
        """Disable continuous state monitoring"""  
        self.monitoring_enabled = False
    
    def export_session_data(self, session_id: str = None) -> str:
        """Export session data as JSON"""
        session = self.current_session if session_id is None else self.session_history.get(session_id)
        
        if not session:
            return json.dumps({"error": "Session not found"})
        
        # Convert to JSON-serializable format
        export_data = {
            "session_id": session.session_id,
            "start_time": session.start_time.isoformat(),
            "pages_visited": [
                {
                    "url": page.url,
                    "title": page.title,
                    "html_hash": page.html_hash,
                    "timestamp": page.timestamp.isoformat(),
                    "dom_elements_count": page.dom_elements_count,
                    "page_type": page.page_type.value,
                    "metadata": page.metadata,
                    "extracted_data": page.extracted_data,
                    "interactions_performed": page.interactions_performed,
                    "ready_state": page.ready_state
                }
                for page in session.pages_visited
            ],
            "global_data": session.global_data,
            "workflow_variables": session.workflow_variables
        }
        
        return json.dumps(export_data, indent=2, default=str)
