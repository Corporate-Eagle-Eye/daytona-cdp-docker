"""
Advanced State Management for sophisticated browser automation.
Handles session persistence, state recovery, and complex navigation patterns.
"""
import json
import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

@dataclass
class NavigationState:
    """Represents navigation state"""
    url: str
    title: str
    timestamp: datetime
    dom_hash: str
    scroll_position: Dict[str, int] = field(default_factory=dict)
    form_data: Dict[str, Any] = field(default_factory=dict)
    local_storage: Dict[str, Any] = field(default_factory=dict)
    session_storage: Dict[str, Any] = field(default_factory=dict)
    cookies: List[Dict] = field(default_factory=list)

@dataclass
class SessionCheckpoint:
    """Session checkpoint for state recovery"""
    id: str
    name: str
    timestamp: datetime
    navigation_state: NavigationState
    browser_context: Dict[str, Any]
    workflow_context: Dict[str, Any] = field(default_factory=dict)

class BrowserStateManager:
    """Advanced browser state management"""
    
    def __init__(self, browser_automation, storage_dir: str = "/tmp/browser_states"):
        self.browser = browser_automation
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(exist_ok=True, parents=True)
        
        # State tracking
        self.navigation_history: List[NavigationState] = []
        self.checkpoints: Dict[str, SessionCheckpoint] = {}
        self.state_observers: List[callable] = []
        self.auto_checkpoint_enabled = True
        self.max_history_size = 100
        
        # Session recovery
        self.recovery_enabled = True
        self.last_stable_state: Optional[NavigationState] = None
        
    async def capture_current_state(self) -> NavigationState:
        """Capture complete current browser state"""
        page = await self.browser.get_current_page()
        
        # Get basic page info
        url = page.url
        title = await page.title()
        
        # Get scroll position
        scroll_position = await page.evaluate("""
        () => {
            return {
                x: window.scrollX || window.pageXOffset,
                y: window.scrollY || window.pageYOffset,
                maxY: Math.max(
                    document.body.scrollHeight,
                    document.documentElement.scrollHeight
                )
            };
        }
        """)
        
        # Get form data
        form_data = await page.evaluate("""
        () => {
            const forms = Array.from(document.querySelectorAll('form'));
            const formData = {};
            
            forms.forEach((form, index) => {
                const formInputs = {};
                const inputs = form.querySelectorAll('input, select, textarea');
                
                inputs.forEach(input => {
                    if (input.name || input.id) {
                        const key = input.name || input.id;
                        if (input.type === 'checkbox' || input.type === 'radio') {
                            formInputs[key] = input.checked;
                        } else {
                            formInputs[key] = input.value;
                        }
                    }
                });
                
                formData[`form_${index}`] = formInputs;
            });
            
            return formData;
        }
        """)
        
        # Get storage data
        try:
            local_storage = await page.evaluate("""
            () => {
                const storage = {};
                for (let i = 0; i < localStorage.length; i++) {
                    const key = localStorage.key(i);
                    storage[key] = localStorage.getItem(key);
                }
                return storage;
            }
            """)
        except:
            local_storage = {}
            
        try:
            session_storage = await page.evaluate("""
            () => {
                const storage = {};
                for (let i = 0; i < sessionStorage.length; i++) {
                    const key = sessionStorage.key(i);
                    storage[key] = sessionStorage.getItem(key);
                }
                return storage;
            }
            """)
        except:
            session_storage = {}
        
        # Get cookies
        try:
            cookies = await page.context.cookies()
        except:
            cookies = []
        
        # Create DOM hash for change detection
        dom_hash = await self._generate_dom_hash(page)
        
        state = NavigationState(
            url=url,
            title=title,
            timestamp=datetime.now(),
            dom_hash=dom_hash,
            scroll_position=scroll_position,
            form_data=form_data,
            local_storage=local_storage,
            session_storage=session_storage,
            cookies=cookies
        )
        
        # Add to history
        self.navigation_history.append(state)
        if len(self.navigation_history) > self.max_history_size:
            self.navigation_history.pop(0)
        
        # Auto-checkpoint on significant changes
        if self.auto_checkpoint_enabled and self._is_significant_change(state):
            await self.create_checkpoint(f"auto_{int(time.time())}")
        
        # Notify observers
        for observer in self.state_observers:
            try:
                await observer(state)
            except:
                pass
        
        return state
    
    async def _generate_dom_hash(self, page) -> str:
        """Generate hash of DOM structure for change detection"""
        import hashlib
        
        try:
            dom_structure = await page.evaluate("""
            () => {
                function getStructure(element, depth = 0) {
                    if (depth > 5) return null; // Limit recursion
                    
                    return {
                        tag: element.tagName,
                        id: element.id,
                        classes: element.className,
                        children: Array.from(element.children)
                            .slice(0, 10) // Limit children
                            .map(child => getStructure(child, depth + 1))
                            .filter(child => child !== null)
                    };
                }
                
                return JSON.stringify(getStructure(document.body));
            }
            """)
            
            return hashlib.md5(dom_structure.encode()).hexdigest()
        except:
            return str(hash(page.url + str(time.time())))
    
    def _is_significant_change(self, new_state: NavigationState) -> bool:
        """Determine if this represents a significant state change"""
        if not self.navigation_history:
            return True
            
        last_state = self.navigation_history[-2] if len(self.navigation_history) > 1 else None
        if not last_state:
            return True
        
        # URL change is always significant
        if new_state.url != last_state.url:
            return True
            
        # DOM structure change
        if new_state.dom_hash != last_state.dom_hash:
            return True
            
        # Significant scroll change (more than 500px)
        scroll_diff = abs(new_state.scroll_position.get('y', 0) - last_state.scroll_position.get('y', 0))
        if scroll_diff > 500:
            return True
            
        # Form data changes
        if new_state.form_data != last_state.form_data:
            return True
            
        return False
    
    async def create_checkpoint(self, name: str, include_workflow_context: bool = True) -> str:
        """Create a named checkpoint for later recovery"""
        current_state = await self.capture_current_state()
        
        # Get browser context info
        page = await self.browser.get_current_page()
        browser_context = {
            "viewport": await page.viewport_size(),
            "user_agent": await page.evaluate("navigator.userAgent"),
            "cookies": await page.context.cookies(),
            "page_count": len(self.browser.pages),
            "current_page_index": self.browser.current_page_index
        }
        
        # Get workflow context if available
        workflow_context = {}
        if include_workflow_context and hasattr(self.browser, 'workflow_engine'):
            # Get any running workflow contexts
            workflow_context = {
                "running_workflows": list(self.browser.workflow_engine.running_workflows.keys())
            }
        
        checkpoint_id = f"{name}_{int(time.time())}"
        checkpoint = SessionCheckpoint(
            id=checkpoint_id,
            name=name,
            timestamp=datetime.now(),
            navigation_state=current_state,
            browser_context=browser_context,
            workflow_context=workflow_context
        )
        
        self.checkpoints[checkpoint_id] = checkpoint
        
        # Save to disk
        await self._save_checkpoint(checkpoint)
        
        return checkpoint_id
    
    async def restore_checkpoint(self, checkpoint_id: str) -> bool:
        """Restore browser state from checkpoint"""
        if checkpoint_id not in self.checkpoints:
            # Try loading from disk
            if not await self._load_checkpoint(checkpoint_id):
                return False
        
        checkpoint = self.checkpoints[checkpoint_id]
        state = checkpoint.navigation_state
        
        try:
            page = await self.browser.get_current_page()
            
            # Navigate to URL
            if page.url != state.url:
                await page.goto(state.url)
                await page.wait_for_load_state("domcontentloaded")
            
            # Restore scroll position
            if state.scroll_position:
                await page.evaluate(f"""
                window.scrollTo({state.scroll_position.get('x', 0)}, {state.scroll_position.get('y', 0)});
                """)
            
            # Restore form data
            await self._restore_form_data(page, state.form_data)
            
            # Restore local storage
            await self._restore_storage(page, state.local_storage, "localStorage")
            
            # Restore session storage
            await self._restore_storage(page, state.session_storage, "sessionStorage")
            
            # Restore cookies
            if state.cookies:
                await page.context.clear_cookies()
                await page.context.add_cookies(state.cookies)
            
            self.last_stable_state = state
            return True
            
        except Exception as e:
            print(f"Failed to restore checkpoint: {e}")
            return False
    
    async def _restore_form_data(self, page, form_data: Dict[str, Any]):
        """Restore form field values"""
        for form_key, form_inputs in form_data.items():
            for field_name, field_value in form_inputs.items():
                try:
                    # Try multiple selector strategies
                    selectors = [
                        f"input[name='{field_name}']",
                        f"input[id='{field_name}']", 
                        f"select[name='{field_name}']",
                        f"select[id='{field_name}']",
                        f"textarea[name='{field_name}']",
                        f"textarea[id='{field_name}']"
                    ]
                    
                    for selector in selectors:
                        elements = await page.query_selector_all(selector)
                        if elements:
                            element = elements[0]
                            element_type = await element.get_attribute("type")
                            
                            if element_type in ["checkbox", "radio"]:
                                if field_value:
                                    await element.check()
                                else:
                                    await element.uncheck()
                            else:
                                await element.fill(str(field_value))
                            break
                except:
                    continue
    
    async def _restore_storage(self, page, storage_data: Dict[str, Any], storage_type: str):
        """Restore localStorage or sessionStorage"""
        if not storage_data:
            return
            
        storage_script = f"""
        Object.keys(arguments[0]).forEach(key => {{
            {storage_type}.setItem(key, arguments[0][key]);
        }});
        """
        
        try:
            await page.evaluate(storage_script, storage_data)
        except:
            pass
    
    async def _save_checkpoint(self, checkpoint: SessionCheckpoint):
        """Save checkpoint to disk"""
        checkpoint_file = self.storage_dir / f"{checkpoint.id}.json"
        
        # Convert to serializable format
        checkpoint_data = {
            "id": checkpoint.id,
            "name": checkpoint.name,
            "timestamp": checkpoint.timestamp.isoformat(),
            "navigation_state": {
                "url": checkpoint.navigation_state.url,
                "title": checkpoint.navigation_state.title,
                "timestamp": checkpoint.navigation_state.timestamp.isoformat(),
                "dom_hash": checkpoint.navigation_state.dom_hash,
                "scroll_position": checkpoint.navigation_state.scroll_position,
                "form_data": checkpoint.navigation_state.form_data,
                "local_storage": checkpoint.navigation_state.local_storage,
                "session_storage": checkpoint.navigation_state.session_storage,
                "cookies": checkpoint.navigation_state.cookies
            },
            "browser_context": checkpoint.browser_context,
            "workflow_context": checkpoint.workflow_context
        }
        
        try:
            with open(checkpoint_file, 'w') as f:
                json.dump(checkpoint_data, f, indent=2)
        except Exception as e:
            print(f"Failed to save checkpoint: {e}")
    
    async def _load_checkpoint(self, checkpoint_id: str) -> bool:
        """Load checkpoint from disk"""
        checkpoint_file = self.storage_dir / f"{checkpoint_id}.json"
        
        if not checkpoint_file.exists():
            return False
        
        try:
            with open(checkpoint_file, 'r') as f:
                checkpoint_data = json.load(f)
            
            # Reconstruct checkpoint object
            nav_state_data = checkpoint_data["navigation_state"]
            nav_state = NavigationState(
                url=nav_state_data["url"],
                title=nav_state_data["title"],
                timestamp=datetime.fromisoformat(nav_state_data["timestamp"]),
                dom_hash=nav_state_data["dom_hash"],
                scroll_position=nav_state_data["scroll_position"],
                form_data=nav_state_data["form_data"],
                local_storage=nav_state_data["local_storage"],
                session_storage=nav_state_data["session_storage"],
                cookies=nav_state_data["cookies"]
            )
            
            checkpoint = SessionCheckpoint(
                id=checkpoint_data["id"],
                name=checkpoint_data["name"],
                timestamp=datetime.fromisoformat(checkpoint_data["timestamp"]),
                navigation_state=nav_state,
                browser_context=checkpoint_data["browser_context"],
                workflow_context=checkpoint_data.get("workflow_context", {})
            )
            
            self.checkpoints[checkpoint_id] = checkpoint
            return True
            
        except Exception as e:
            print(f"Failed to load checkpoint: {e}")
            return False
    
    def list_checkpoints(self) -> List[Dict[str, Any]]:
        """List all available checkpoints"""
        checkpoints = []
        
        for checkpoint in self.checkpoints.values():
            checkpoints.append({
                "id": checkpoint.id,
                "name": checkpoint.name,
                "timestamp": checkpoint.timestamp,
                "url": checkpoint.navigation_state.url,
                "title": checkpoint.navigation_state.title
            })
        
        # Also check disk for saved checkpoints
        for checkpoint_file in self.storage_dir.glob("*.json"):
            checkpoint_id = checkpoint_file.stem
            if checkpoint_id not in self.checkpoints:
                try:
                    with open(checkpoint_file, 'r') as f:
                        data = json.load(f)
                    checkpoints.append({
                        "id": data["id"],
                        "name": data["name"],
                        "timestamp": datetime.fromisoformat(data["timestamp"]),
                        "url": data["navigation_state"]["url"],
                        "title": data["navigation_state"]["title"]
                    })
                except:
                    continue
        
        return sorted(checkpoints, key=lambda x: x["timestamp"], reverse=True)
    
    def add_state_observer(self, observer: callable):
        """Add observer for state changes"""
        self.state_observers.append(observer)
    
    def remove_state_observer(self, observer: callable):
        """Remove state observer"""
        if observer in self.state_observers:
            self.state_observers.remove(observer)
    
    async def auto_recover(self) -> bool:
        """Attempt automatic recovery from last stable state"""
        if not self.recovery_enabled or not self.last_stable_state:
            return False
        
        try:
            # Check if current state is problematic
            current_page = await self.browser.get_current_page()
            current_url = current_page.url
            
            # Common error indicators
            error_indicators = [
                "error", "404", "500", "timeout", "blocked", 
                "access denied", "unauthorized", "forbidden"
            ]
            
            page_title = (await current_page.title()).lower()
            is_error_page = any(indicator in current_url.lower() or indicator in page_title 
                              for indicator in error_indicators)
            
            if is_error_page:
                print("Error page detected, attempting recovery...")
                # Create a checkpoint from last stable state and restore it
                temp_checkpoint = SessionCheckpoint(
                    id="recovery_temp",
                    name="Recovery Checkpoint", 
                    timestamp=datetime.now(),
                    navigation_state=self.last_stable_state,
                    browser_context={},
                    workflow_context={}
                )
                
                self.checkpoints["recovery_temp"] = temp_checkpoint
                return await self.restore_checkpoint("recovery_temp")
            
            return False
            
        except Exception as e:
            print(f"Auto-recovery failed: {e}")
            return False
    
    def get_navigation_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get recent navigation history"""
        recent_history = self.navigation_history[-limit:] if limit > 0 else self.navigation_history
        
        return [{
            "url": state.url,
            "title": state.title,
            "timestamp": state.timestamp,
            "scroll_y": state.scroll_position.get('y', 0),
            "has_form_data": bool(state.form_data)
        } for state in recent_history]
    
    def clear_history(self, keep_checkpoints: bool = True):
        """Clear navigation history and optionally checkpoints"""
        self.navigation_history.clear()
        
        if not keep_checkpoints:
            self.checkpoints.clear()
            # Also remove checkpoint files
            for checkpoint_file in self.storage_dir.glob("*.json"):
                try:
                    checkpoint_file.unlink()
                except:
                    pass
