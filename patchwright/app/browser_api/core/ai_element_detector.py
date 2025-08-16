"""
AI-Enhanced Element Detection for sophisticated web automation.
Uses machine learning approaches to identify elements by semantic meaning.
"""
import re
import json
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from difflib import SequenceMatcher

@dataclass
class ElementMatch:
    """Represents a matched element with confidence score"""
    selector: str
    element_info: Dict[str, Any]
    confidence: float
    match_reasons: List[str]
    semantic_context: Dict[str, Any]

class AIElementDetector:
    """AI-enhanced element detection using semantic analysis"""
    
    def __init__(self):
        self.semantic_patterns = self._load_semantic_patterns()
        self.interaction_patterns = self._load_interaction_patterns()
        
    def _load_semantic_patterns(self) -> Dict[str, Dict]:
        """Load semantic patterns for different UI elements"""
        return {
            "login_button": {
                "keywords": ["login", "sign in", "log in", "signin", "submit", "enter", "access"],
                "contexts": ["form", "authentication", "user"],
                "attributes": ["type", "value", "aria-label", "title"],
                "selectors": ["input[type='submit']", "button", "[role='button']"]
            },
            "search_button": {
                "keywords": ["search", "find", "go", "submit", "magnify", "🔍"],
                "contexts": ["search", "query", "filter"],
                "attributes": ["type", "value", "aria-label", "title"],
                "selectors": ["input[type='submit']", "button", "[role='button']"]
            },
            "search_input": {
                "keywords": ["search", "query", "find", "term", "keyword"],
                "contexts": ["search", "input", "textbox"],
                "attributes": ["placeholder", "name", "id", "aria-label"],
                "selectors": ["input[type='search']", "input[type='text']", "[role='searchbox']"]
            },
            "email_input": {
                "keywords": ["email", "e-mail", "mail", "username", "user"],
                "contexts": ["login", "contact", "form"],
                "attributes": ["type", "name", "id", "placeholder"],
                "selectors": ["input[type='email']", "input[name*='email']", "input[id*='email']"]
            },
            "password_input": {
                "keywords": ["password", "passwd", "pass", "pwd"],
                "contexts": ["login", "security", "authentication"],
                "attributes": ["type", "name", "id", "placeholder"],
                "selectors": ["input[type='password']", "input[name*='password']"]
            },
            "submit_button": {
                "keywords": ["submit", "send", "save", "continue", "next", "proceed"],
                "contexts": ["form", "action", "completion"],
                "attributes": ["type", "value", "aria-label", "title"],
                "selectors": ["input[type='submit']", "button[type='submit']", "button"]
            },
            "close_button": {
                "keywords": ["close", "x", "×", "✕", "dismiss", "cancel"],
                "contexts": ["modal", "popup", "dialog"],
                "attributes": ["aria-label", "title", "class"],
                "selectors": ["button", "[role='button']", ".close", ".modal-close"]
            },
            "navigation_link": {
                "keywords": ["home", "about", "contact", "products", "services", "menu"],
                "contexts": ["navigation", "menu", "header"],
                "attributes": ["href", "aria-label", "title"],
                "selectors": ["a", "[role='link']", "nav a"]
            },
            "add_to_cart": {
                "keywords": ["add to cart", "buy now", "purchase", "add", "cart", "🛒"],
                "contexts": ["shopping", "ecommerce", "product"],
                "attributes": ["data-action", "class", "aria-label"],
                "selectors": ["button", "[role='button']", ".add-to-cart"]
            },
            "checkbox": {
                "keywords": ["check", "select", "agree", "accept", "terms"],
                "contexts": ["form", "selection", "agreement"],
                "attributes": ["type", "name", "value"],
                "selectors": ["input[type='checkbox']", "[role='checkbox']"]
            },
            "dropdown": {
                "keywords": ["select", "choose", "option", "dropdown", "menu"],
                "contexts": ["form", "selection", "filter"],
                "attributes": ["name", "id", "aria-label"],
                "selectors": ["select", "[role='combobox']", "[role='listbox']"]
            }
        }
    
    def _load_interaction_patterns(self) -> Dict[str, Dict]:
        """Load interaction patterns for complex actions"""
        return {
            "form_submission": {
                "sequence": ["fill_fields", "validate", "submit"],
                "required_elements": ["input", "submit_button"],
                "validation_rules": ["required_fields", "format_validation"]
            },
            "login_flow": {
                "sequence": ["username_input", "password_input", "login_button"],
                "required_elements": ["email_input", "password_input", "submit_button"],
                "alternatives": [
                    ["username_input", "password_input", "login_button"],
                    ["social_login_button"],
                    ["sso_button"]
                ]
            },
            "shopping_cart": {
                "sequence": ["product_selection", "add_to_cart", "view_cart", "checkout"],
                "required_elements": ["add_to_cart", "cart_link"],
                "validation_rules": ["product_availability", "quantity_limits"]
            },
            "search_flow": {
                "sequence": ["search_input", "search_button", "filter_results"],
                "required_elements": ["search_input"],
                "alternatives": [
                    ["search_input", "search_button"],
                    ["search_input_with_autocomplete"]
                ]
            }
        }
    
    async def find_element_by_intent(self, page, intent: str, 
                                   context: Dict[str, Any] = None) -> List[ElementMatch]:
        """Find elements by semantic intent rather than exact selectors"""
        
        # Get all interactive elements from page
        elements = await self._get_page_elements(page)
        
        # Score elements based on intent
        matches = []
        for element in elements:
            confidence, reasons = self._calculate_semantic_confidence(
                element, intent, context or {}
            )
            
            if confidence > 0.3:  # Minimum confidence threshold
                match = ElementMatch(
                    selector=element["selector"],
                    element_info=element,
                    confidence=confidence,
                    match_reasons=reasons,
                    semantic_context=self._extract_semantic_context(element)
                )
                matches.append(match)
        
        # Sort by confidence and return best matches
        matches.sort(key=lambda x: x.confidence, reverse=True)
        return matches
    
    async def _get_page_elements(self, page) -> List[Dict[str, Any]]:
        """Extract comprehensive element information from page"""
        
        elements_script = """
        () => {
            function getElementSelector(element) {
                // Generate CSS selector for element
                if (element.id) {
                    return '#' + element.id;
                }
                
                let selector = element.tagName.toLowerCase();
                
                if (element.className) {
                    selector += '.' + element.className.split(' ').join('.');
                }
                
                // Add attribute selectors for uniqueness
                ['name', 'type', 'value', 'href'].forEach(attr => {
                    if (element.getAttribute(attr)) {
                        selector += `[${attr}="${element.getAttribute(attr)}"]`;
                    }
                });
                
                return selector;
            }
            
            function getElementContext(element) {
                // Get surrounding context for semantic analysis
                const parent = element.parentElement;
                const siblings = parent ? Array.from(parent.children) : [];
                const labels = document.querySelectorAll(`label[for="${element.id}"]`);
                
                return {
                    parentTag: parent ? parent.tagName.toLowerCase() : null,
                    parentClass: parent ? parent.className : null,
                    siblingTags: siblings.map(s => s.tagName.toLowerCase()),
                    labels: Array.from(labels).map(l => l.innerText),
                    nearbyText: element.previousSibling ? 
                        element.previousSibling.textContent : '',
                    position: {
                        x: element.offsetLeft,
                        y: element.offsetTop,
                        width: element.offsetWidth,
                        height: element.offsetHeight
                    }
                };
            }
            
            // Find all potentially interactive elements
            const selectors = [
                'input', 'button', 'select', 'textarea', 'a',
                '[role="button"]', '[role="link"]', '[role="checkbox"]',
                '[role="radio"]', '[role="textbox"]', '[role="searchbox"]',
                '[tabindex]:not([tabindex="-1"])', '[onclick]',
                '.btn', '.button', '.link', '.clickable'
            ];
            
            const allElements = new Set();
            selectors.forEach(selector => {
                document.querySelectorAll(selector).forEach(el => allElements.add(el));
            });
            
            return Array.from(allElements)
                .filter(el => {
                    const rect = el.getBoundingClientRect();
                    const style = window.getComputedStyle(el);
                    return style.display !== 'none' && 
                           style.visibility !== 'hidden' && 
                           rect.width > 0 && rect.height > 0;
                })
                .map(el => ({
                    selector: getElementSelector(el),
                    tagName: el.tagName.toLowerCase(),
                    type: el.type || null,
                    id: el.id || null,
                    name: el.name || null,
                    className: el.className || null,
                    innerText: el.innerText || el.textContent || '',
                    value: el.value || null,
                    placeholder: el.placeholder || null,
                    title: el.title || null,
                    ariaLabel: el.getAttribute('aria-label') || null,
                    href: el.href || null,
                    alt: el.alt || null,
                    role: el.getAttribute('role') || null,
                    dataAttributes: (() => {
                        const data = {};
                        Array.from(el.attributes).forEach(attr => {
                            if (attr.name.startsWith('data-')) {
                                data[attr.name] = attr.value;
                            }
                        });
                        return data;
                    })(),
                    context: getElementContext(el),
                    isVisible: true,
                    rect: el.getBoundingClientRect()
                }));
        }
        """
        
        try:
            return await page.evaluate(elements_script)
        except Exception as e:
            print(f"Error extracting elements: {e}")
            return []
    
    def _calculate_semantic_confidence(self, element: Dict[str, Any], 
                                     intent: str, context: Dict[str, Any]) -> Tuple[float, List[str]]:
        """Calculate confidence score for element matching intent"""
        
        confidence = 0.0
        reasons = []
        
        # Get semantic pattern for intent
        pattern = self.semantic_patterns.get(intent.lower(), {})
        if not pattern:
            # Try fuzzy matching for unknown intents
            pattern = self._find_similar_pattern(intent)
        
        if not pattern:
            return 0.0, ["No matching pattern found"]
        
        # Text content matching
        text_content = ' '.join([
            element.get('innerText', ''),
            element.get('value', '') or '',
            element.get('placeholder', '') or '',
            element.get('title', '') or '',
            element.get('ariaLabel', '') or ''
        ]).lower()
        
        keyword_matches = []
        for keyword in pattern.get('keywords', []):
            if keyword.lower() in text_content:
                confidence += 0.3
                keyword_matches.append(keyword)
                reasons.append(f"Keyword match: '{keyword}'")
        
        # Attribute matching
        attribute_score = 0.0
        for attr in pattern.get('attributes', []):
            if element.get(attr):
                attribute_score += 0.1
                reasons.append(f"Has {attr} attribute")
        
        confidence += min(attribute_score, 0.4)  # Cap attribute score
        
        # Selector pattern matching
        for selector_pattern in pattern.get('selectors', []):
            if self._matches_selector_pattern(element, selector_pattern):
                confidence += 0.2
                reasons.append(f"Matches selector pattern: {selector_pattern}")
                break
        
        # Context matching
        context_score = self._calculate_context_score(element, pattern, context)
        confidence += context_score
        if context_score > 0:
            reasons.append(f"Context match score: {context_score:.2f}")
        
        # Element type bonus
        if intent.endswith('_input') and element.get('tagName') == 'input':
            confidence += 0.1
            reasons.append("Element type matches intent")
        elif intent.endswith('_button') and element.get('tagName') in ['button', 'input']:
            confidence += 0.1
            reasons.append("Element type matches intent")
        
        # Position and visibility scoring
        if element.get('isVisible'):
            confidence += 0.1
            reasons.append("Element is visible")
        
        # Penalize elements that are likely decorative
        if self._is_likely_decorative(element):
            confidence *= 0.5
            reasons.append("Reduced confidence: likely decorative element")
        
        return min(confidence, 1.0), reasons
    
    def _find_similar_pattern(self, intent: str) -> Dict[str, Any]:
        """Find similar semantic pattern using fuzzy matching"""
        best_match = None
        best_score = 0.0
        
        for pattern_name, pattern in self.semantic_patterns.items():
            score = SequenceMatcher(None, intent.lower(), pattern_name).ratio()
            if score > best_score and score > 0.6:  # 60% similarity threshold
                best_score = score
                best_match = pattern
        
        return best_match or {}
    
    def _matches_selector_pattern(self, element: Dict[str, Any], pattern: str) -> bool:
        """Check if element matches CSS selector pattern"""
        try:
            # Simple pattern matching - could be enhanced with actual CSS parsing
            if pattern.startswith('input[type='):
                type_match = re.search(r"input\[type='?([^'\]]+)'?\]", pattern)
                if type_match:
                    return element.get('type') == type_match.group(1)
            
            elif pattern.startswith('input[') and 'name' in pattern:
                name_match = re.search(r"input\[name\*='?([^'\]]+)'?\]", pattern)
                if name_match:
                    element_name = element.get('name', '')
                    return name_match.group(1).lower() in element_name.lower()
            
            elif pattern in ['button', 'input', 'select', 'textarea', 'a']:
                return element.get('tagName') == pattern
            
            elif pattern.startswith('.'):
                class_name = pattern[1:]
                element_classes = element.get('className', '')
                return class_name in element_classes
            
            elif pattern.startswith('[role='):
                role_match = re.search(r"\[role='?([^'\]]+)'?\]", pattern)
                if role_match:
                    return element.get('role') == role_match.group(1)
        
        except Exception:
            pass
        
        return False
    
    def _calculate_context_score(self, element: Dict[str, Any], 
                               pattern: Dict[str, Any], user_context: Dict[str, Any]) -> float:
        """Calculate score based on contextual information"""
        score = 0.0
        
        # Check if element is in expected context
        contexts = pattern.get('contexts', [])
        element_context = element.get('context', {})
        
        # Parent context
        parent_tag = element_context.get('parentTag', '')
        if 'form' in contexts and parent_tag == 'form':
            score += 0.15
        elif 'navigation' in contexts and parent_tag in ['nav', 'header']:
            score += 0.15
        
        # Sibling context
        sibling_tags = element_context.get('siblingTags', [])
        if 'form' in contexts and any(tag in ['input', 'button'] for tag in sibling_tags):
            score += 0.1
        
        # Label context
        labels = element_context.get('labels', [])
        for label_text in labels:
            for keyword in pattern.get('keywords', []):
                if keyword.lower() in label_text.lower():
                    score += 0.2
                    break
        
        # User-provided context
        if user_context:
            context_keywords = ' '.join(str(v) for v in user_context.values()).lower()
            for context_type in contexts:
                if context_type in context_keywords:
                    score += 0.1
        
        return min(score, 0.5)  # Cap context score
    
    def _is_likely_decorative(self, element: Dict[str, Any]) -> bool:
        """Determine if element is likely decorative rather than functional"""
        
        # Check for decorative indicators
        decorative_classes = [
            'icon', 'decoration', 'separator', 'divider', 'spacer',
            'background', 'overlay', 'border', 'shadow'
        ]
        
        element_classes = element.get('className', '').lower()
        if any(dec_class in element_classes for dec_class in decorative_classes):
            return True
        
        # Very small elements are likely decorative
        rect = element.get('rect', {})
        if rect.get('width', 0) < 20 or rect.get('height', 0) < 20:
            return True
        
        # Elements with only symbols/icons
        inner_text = element.get('innerText', '').strip()
        if len(inner_text) == 1 and inner_text in '×✕▲▼◀▶⋮':
            return False  # These are functional close/navigation buttons
        
        return False
    
    def _extract_semantic_context(self, element: Dict[str, Any]) -> Dict[str, Any]:
        """Extract semantic context information from element"""
        return {
            "element_type": self._classify_element_type(element),
            "interaction_type": self._predict_interaction_type(element),
            "importance_score": self._calculate_importance_score(element),
            "accessibility_features": self._extract_accessibility_features(element)
        }
    
    def _classify_element_type(self, element: Dict[str, Any]) -> str:
        """Classify element into semantic categories"""
        tag_name = element.get('tagName', '')
        element_type = element.get('type', '')
        role = element.get('role', '')
        
        if tag_name == 'input':
            if element_type in ['text', 'email', 'password', 'search']:
                return 'text_input'
            elif element_type in ['submit', 'button']:
                return 'action_button'
            elif element_type in ['checkbox', 'radio']:
                return 'selection_control'
        elif tag_name == 'button' or role == 'button':
            return 'action_button'
        elif tag_name == 'a' or role == 'link':
            return 'navigation_link'
        elif tag_name == 'select' or role in ['combobox', 'listbox']:
            return 'selection_list'
        
        return 'unknown'
    
    def _predict_interaction_type(self, element: Dict[str, Any]) -> str:
        """Predict the type of interaction this element supports"""
        element_type = self._classify_element_type(element)
        
        interaction_map = {
            'text_input': 'type',
            'action_button': 'click',
            'navigation_link': 'click',
            'selection_control': 'toggle',
            'selection_list': 'select'
        }
        
        return interaction_map.get(element_type, 'click')
    
    def _calculate_importance_score(self, element: Dict[str, Any]) -> float:
        """Calculate importance score for element prioritization"""
        score = 0.5  # Base score
        
        # Primary action elements get higher scores
        if element.get('type') in ['submit', 'button'] or element.get('tagName') == 'button':
            score += 0.3
        
        # Elements with clear labels/text get higher scores  
        if element.get('innerText') or element.get('ariaLabel') or element.get('title'):
            score += 0.2
        
        # Required form fields get higher scores
        if element.get('required'):
            score += 0.2
        
        # Visible and properly sized elements get bonus
        rect = element.get('rect', {})
        if rect.get('width', 0) > 50 and rect.get('height', 0) > 20:
            score += 0.1
        
        return min(score, 1.0)
    
    def _extract_accessibility_features(self, element: Dict[str, Any]) -> Dict[str, Any]:
        """Extract accessibility-related features"""
        return {
            "has_aria_label": bool(element.get('ariaLabel')),
            "has_title": bool(element.get('title')),
            "has_alt_text": bool(element.get('alt')),
            "role": element.get('role'),
            "is_focusable": element.get('tagName') in ['input', 'button', 'a', 'select', 'textarea'] or 
                           element.get('role') in ['button', 'link', 'textbox'],
            "label_association": len(element.get('context', {}).get('labels', [])) > 0
        }
    
    async def find_interactive_flow(self, page, flow_name: str) -> Dict[str, List[ElementMatch]]:
        """Find elements for a complete interactive flow (e.g., login, checkout)"""
        
        if flow_name not in self.interaction_patterns:
            return {}
        
        pattern = self.interaction_patterns[flow_name]
        flow_elements = {}
        
        # Find elements for each step in the flow
        for step in pattern["sequence"]:
            matches = await self.find_element_by_intent(page, step)
            flow_elements[step] = matches
        
        # Validate that we have required elements
        required_elements = pattern.get("required_elements", [])
        missing_elements = []
        
        for required in required_elements:
            if required not in flow_elements or not flow_elements[required]:
                missing_elements.append(required)
        
        if missing_elements:
            flow_elements["_validation"] = {
                "complete": False,
                "missing_elements": missing_elements
            }
        else:
            flow_elements["_validation"] = {"complete": True}
        
        return flow_elements
    
    def get_best_match(self, matches: List[ElementMatch], 
                      filters: Dict[str, Any] = None) -> Optional[ElementMatch]:
        """Get the best matching element with optional filters"""
        
        if not matches:
            return None
        
        filtered_matches = matches
        
        if filters:
            # Apply filters
            min_confidence = filters.get("min_confidence", 0.0)
            filtered_matches = [m for m in matches if m.confidence >= min_confidence]
            
            # Filter by element properties
            if "element_type" in filters:
                element_type = filters["element_type"]
                filtered_matches = [
                    m for m in filtered_matches 
                    if m.semantic_context.get("element_type") == element_type
                ]
            
            # Filter by visibility
            if filters.get("visible_only", True):
                filtered_matches = [
                    m for m in filtered_matches 
                    if m.element_info.get("isVisible", True)
                ]
        
        return filtered_matches[0] if filtered_matches else None
