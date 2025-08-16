"""
Enhanced Element Detector with AI Classification and Security
Advanced element recognition with permission-aware interactions
"""
import logging
from typing import Dict, List, Any
import re
from playwright.async_api import Page, ElementHandle

logger = logging.getLogger(__name__)

class EnhancedElementDetector:
    """Advanced element detection with AI classification and security checks"""
    
    def __init__(self, permission_manager=None):
        self.permission_manager = permission_manager
        
        # Multi-strategy detection categories
        self.element_categories = {
            'form_inputs': [
                'input[type="text"]', 'input[type="email"]', 'input[type="password"]',
                'input[type="number"]', 'input[type="tel"]', 'input[type="url"]',
                'input[type="search"]', 'textarea', 'select'
            ],
            'file_inputs': [
                'input[type="file"]', '[accept*="file"]', '.file-upload',
                '.dropzone', '[data-file-upload]', '.upload-area', '[data-drop]',
                '.drop-zone', '.file-drop', '[ondrop]', '[data-upload]'
            ],
            'buttons': [
                'button', 'input[type="button"]', 'input[type="submit"]',
                '[role="button"]', '.btn', '.button', '[onclick]'
            ],
            'clickable_elements': [
                'a', 'button', '[onclick]', '[role="button"]',
                '[tabindex="0"]', '.clickable', '[data-action]', '[data-click]',
                '.click', '[role="tab"]', '[role="menuitem"]'
            ],
            'interactive': [
                'input', 'select', 'textarea', 'button', 'a',
                '[contenteditable="true"]', '[tabindex]', '[role="button"]',
                '[role="link"]', '[role="textbox"]', '[role="combobox"]',
                '[role="checkbox"]', '[role="radio"]', '[role="slider"]'
            ],
            'security_sensitive': [
                'input[type="password"]', 'input[name*="password"]',
                'input[name*="credit"]', 'input[name*="card"]',
                'input[name*="ssn"]', 'input[name*="social"]',
                '[data-sensitive]', '.sensitive-field'
            ],
            'drag_drop_zones': [
                '[ondrop]', '[ondragover]', '.dropzone', '.drop-zone',
                '.file-drop', '[data-drop]', '[data-dropzone]',
                '.drag-drop', '[draggable="true"]'
            ],
            'hidden_inputs': [
                'input[type="hidden"]', 'input[style*="display:none"]',
                'input[style*="visibility:hidden"]', '.hidden', '[hidden]'
            ]
        }
        
        # Advanced detection strategies
        self.detection_strategies = {
            'standard_tags': ['input', 'button', 'select', 'textarea', 'a'],
            'click_handlers': ['onclick', 'onmousedown', 'onmouseup', 'ontouchstart'],
            'aria_roles': ['button', 'link', 'textbox', 'combobox', 'checkbox', 'radio', 'tab', 'menuitem'],
            'form_elements': ['input', 'select', 'textarea', 'button', 'fieldset', 'legend', 'label'],
            'interactive_attributes': ['tabindex', 'contenteditable', 'draggable', 'onclick'],
            'css_indicators': ['.btn', '.button', '.clickable', '.interactive', '.upload', '.dropzone']
        }
        
        # AI-like classification patterns
        self.ai_patterns = {
            'form_completion': {
                'keywords': ['name', 'email', 'phone', 'address', 'company', 'title'],
                'patterns': [r'first.*name', r'last.*name', r'email.*address', r'phone.*number']
            },
            'navigation': {
                'keywords': ['next', 'continue', 'submit', 'save', 'proceed', 'confirm'],
                'patterns': [r'next.*step', r'continue.*to', r'submit.*form', r'save.*changes']
            },
            'file_operations': {
                'keywords': ['upload', 'attach', 'browse', 'select', 'file', 'document'],
                'patterns': [r'upload.*file', r'attach.*document', r'browse.*files']
            }
        }
    
    async def classify_element(self, element: ElementHandle) -> Dict[str, Any]:
        """AI-powered element classification with security assessment"""
        try:
            # Get element attributes and properties
            tag_name = await element.evaluate('el => el.tagName.toLowerCase()')
            attributes = await element.evaluate('''el => {
                const attrs = {};
                for (let attr of el.attributes) {
                    attrs[attr.name] = attr.value;
                }
                return attrs;
            }''')
            
            text_content = await element.text_content() or ""
            inner_text = await element.inner_text() if hasattr(element, 'inner_text') else ""
            
            # Basic classification
            element_type = await self._determine_element_type(tag_name, attributes)
            
            # AI-like intent classification
            intent = await self._classify_intent(tag_name, attributes, text_content, inner_text)
            
            # Security assessment
            security_risk = await self._assess_security_risk(tag_name, attributes, text_content)
            
            # Generate comprehensive selectors
            selectors = await self._generate_smart_selectors(element, tag_name, attributes)
            
            return {
                "tag_name": tag_name,
                "element_type": element_type,
                "intent": intent,
                "security_risk": security_risk,
                "selectors": selectors,
                "attributes": attributes,
                "text_content": text_content[:200],  # Limit for performance
                "confidence_score": await self._calculate_confidence(element_type, intent, security_risk),
                "interaction_recommendations": await self._get_interaction_recommendations(element_type, security_risk)
            }
            
        except Exception as e:
            logger.error(f"❌ Element classification failed: {str(e)}")
            return {
                "error": str(e),
                "element_type": "unknown",
                "security_risk": "high"  # Default to high risk on error
            }
    
    async def _determine_element_type(self, tag_name: str, attributes: Dict[str, str]) -> str:
        """Determine element type using intelligent matching"""
        # Direct tag matching
        if tag_name in ['button', 'input', 'select', 'textarea', 'a']:
            if tag_name == 'input':
                input_type = attributes.get('type', 'text')
                return f"input_{input_type}"
            return tag_name
        
        # Role-based detection
        role = attributes.get('role', '').lower()
        if role in ['button', 'link', 'textbox', 'combobox', 'checkbox', 'radio']:
            return f"role_{role}"
        
        # Class-based detection
        class_name = attributes.get('class', '').lower()
        for element_type, patterns in {
            'button': ['btn', 'button', 'submit', 'click'],
            'input': ['input', 'field', 'textbox', 'form-control'],
            'link': ['link', 'anchor', 'nav-item'],
            'upload': ['upload', 'file', 'dropzone', 'attach']
        }.items():
            if any(pattern in class_name for pattern in patterns):
                return element_type
        
        # Event-based detection
        if any(attr.startswith('on') for attr in attributes.keys()):
            return "interactive_element"
        
        return "generic_element"
    
    async def _classify_intent(self, tag_name: str, attributes: Dict[str, str], 
                             text_content: str, inner_text: str) -> str:
        """AI-like intent classification based on context clues"""
        all_text = f"{text_content} {inner_text} {' '.join(attributes.values())}".lower()
        
        # Score different intents
        intent_scores = {}
        
        for intent, config in self.ai_patterns.items():
            score = 0
            
            # Keyword matching
            for keyword in config['keywords']:
                if keyword in all_text:
                    score += 2
            
            # Pattern matching
            for pattern in config['patterns']:
                if re.search(pattern, all_text):
                    score += 3
            
            intent_scores[intent] = score
        
        # Special intent detection
        if 'password' in all_text:
            intent_scores['authentication'] = 10
        if any(word in all_text for word in ['delete', 'remove', 'cancel']):
            intent_scores['destructive_action'] = 8
        if any(word in all_text for word in ['purchase', 'buy', 'payment']):
            intent_scores['financial_transaction'] = 9
        
        # Return highest scoring intent
        if intent_scores:
            return max(intent_scores.items(), key=lambda x: x[1])[0]
        
        return "unknown_intent"
    
    async def _assess_security_risk(self, tag_name: str, attributes: Dict[str, str], 
                                  text_content: str) -> str:
        """Assess security risk level of element interaction"""
        risk_indicators = {
            'high': [
                'password', 'credit', 'card', 'ssn', 'social', 'bank',
                'delete', 'remove', 'destroy', 'permanent', 'irreversible'
            ],
            'medium': [
                'email', 'phone', 'address', 'personal', 'private',
                'submit', 'save', 'update', 'modify', 'change'
            ],
            'low': [
                'name', 'title', 'description', 'comment', 'note',
                'search', 'filter', 'sort', 'view', 'read'
            ]
        }
        
        all_text = f"{text_content} {' '.join(attributes.values())}".lower()
        
        # Check for high-risk indicators
        if any(indicator in all_text for indicator in risk_indicators['high']):
            return "high"
        
        # Check input types that might be sensitive
        input_type = attributes.get('type', '').lower()
        if input_type in ['password', 'hidden']:
            return "high"
        
        # Check for medium-risk indicators
        if any(indicator in all_text for indicator in risk_indicators['medium']):
            return "medium"
        
        # Check for low-risk indicators
        if any(indicator in all_text for indicator in risk_indicators['low']):
            return "low"
        
        # Default risk assessment based on element type
        if tag_name in ['button', 'input', 'select']:
            return "medium"
        
        return "low"
    
    async def _generate_smart_selectors(self, element: ElementHandle, tag_name: str, 
                                      attributes: Dict[str, str]) -> List[str]:
        """Generate multiple smart selectors for robust element targeting with advanced fallbacks"""
        selectors = []
        
        # Priority 1: ID selector (most reliable)
        if 'id' in attributes and attributes['id'].strip():
            selectors.append(f"#{attributes['id']}")
        
        # Priority 2: Name selector (highly reliable for forms)
        if 'name' in attributes and attributes['name'].strip():
            selectors.append(f"[name='{attributes['name']}']")
            selectors.append(f"{tag_name}[name='{attributes['name']}']")
        
        # Priority 3: Data attribute selectors (very reliable)
        for attr, value in attributes.items():
            if attr.startswith('data-') and value.strip():
                selectors.append(f"[{attr}='{value}']")
                selectors.append(f"{tag_name}[{attr}='{value}']")
        
        # Priority 4: Type and role combinations (reliable)
        if 'type' in attributes and attributes['type'].strip():
            selectors.append(f"{tag_name}[type='{attributes['type']}']")
            if 'name' in attributes:
                selectors.append(f"{tag_name}[type='{attributes['type']}'][name='{attributes['name']}']")
        
        if 'role' in attributes and attributes['role'].strip():
            selectors.append(f"[role='{attributes['role']}']")
            selectors.append(f"{tag_name}[role='{attributes['role']}']")
        
        # Priority 5: Class-based selectors (with smart filtering)
        if 'class' in attributes and attributes['class'].strip():
            classes = attributes['class'].split()
            # Filter out likely dynamic classes
            stable_classes = []
            for cls in classes:
                # Avoid classes with long numbers, hash-like classes, or very short classes
                if (not re.match(r'.*\d{4,}.*', cls) and 
                    not re.match(r'.*[a-f0-9]{8,}.*', cls) and 
                    len(cls) > 2):
                    stable_classes.append(cls)
            
            if stable_classes:
                # Single class selectors
                selectors.append(f".{stable_classes[0]}")
                selectors.append(f"{tag_name}.{stable_classes[0]}")
                
                # Multiple class selectors for specificity
                if len(stable_classes) > 1:
                    selectors.append(f".{stable_classes[0]}.{stable_classes[1]}")
        
        # Priority 6: Attribute-based selectors
        important_attrs = ['placeholder', 'title', 'alt', 'value', 'href']
        for attr in important_attrs:
            if attr in attributes and attributes[attr].strip():
                value = attributes[attr][:50]  # Limit length
                selectors.append(f"[{attr}='{value}']")
                selectors.append(f"{tag_name}[{attr}='{value}']")
        
        # Priority 7: Text-based selectors (use with caution)
        try:
            text_content = await element.text_content()
            if text_content and len(text_content.strip()) > 0 and len(text_content.strip()) < 50:
                clean_text = text_content.strip()
                # Escape special characters for selector
                escaped_text = clean_text.replace("'", "\\'").replace('"', '\\"')
                selectors.append(f':text("{escaped_text}")')
                selectors.append(f'{tag_name}:text("{escaped_text}")')
        except Exception:
            pass
        
        # Priority 8: Position-based selectors (fallback)
        try:
            # Get parent information for context
            parent_tag = await element.evaluate('el => el.parentElement ? el.parentElement.tagName.toLowerCase() : null')
            if parent_tag:
                selectors.append(f"{parent_tag} > {tag_name}")
                
                # Try to get sibling position
                sibling_index = await element.evaluate('''el => {
                    let index = 0;
                    let sibling = el.previousElementSibling;
                    while (sibling) {
                        if (sibling.tagName === el.tagName) index++;
                        sibling = sibling.previousElementSibling;
                    }
                    return index;
                }''')
                
                if sibling_index >= 0:
                    selectors.append(f"{parent_tag} > {tag_name}:nth-of-type({sibling_index + 1})")
        except Exception:
            pass
        
        # Priority 9: CSS selector combinations (advanced)
        if 'type' in attributes and 'class' in attributes:
            classes = attributes['class'].split()
            if classes:
                selectors.append(f"{tag_name}[type='{attributes['type']}'].{classes[0]}")
        
        # Priority 10: XPath-style selectors (last resort)
        selectors.append(f"//{tag_name}")
        if 'id' in attributes:
            selectors.append(f"//{tag_name}[@id='{attributes['id']}']")
        if 'name' in attributes:
            selectors.append(f"//{tag_name}[@name='{attributes['name']}']")
        
        # Remove duplicates while preserving order
        unique_selectors = []
        seen = set()
        for selector in selectors:
            if selector not in seen:
                unique_selectors.append(selector)
                seen.add(selector)
        
        return unique_selectors
    
    async def _calculate_confidence(self, element_type: str, intent: str, security_risk: str) -> float:
        """Calculate confidence score for element classification"""
        base_confidence = 0.5
        
        # Element type confidence
        if element_type != "unknown" and element_type != "generic_element":
            base_confidence += 0.2
        
        # Intent confidence
        if intent != "unknown_intent":
            base_confidence += 0.2
        
        # Security risk assessment confidence
        if security_risk in ["high", "low"]:  # Clear risk assessment
            base_confidence += 0.1
        
        return min(base_confidence, 1.0)
    
    async def _get_interaction_recommendations(self, element_type: str, security_risk: str) -> List[str]:
        """Get AI-powered interaction recommendations"""
        recommendations = []
        
        # Security-based recommendations
        if security_risk == "high":
            recommendations.append("⚠️ High security risk - require user confirmation")
            recommendations.append("🔒 Consider additional validation before interaction")
        
        # Element type-based recommendations
        if "input" in element_type:
            recommendations.append("📝 Validate input format before submission")
            if "password" in element_type:
                recommendations.append("🔐 Use secure input methods")
        
        if "button" in element_type or "submit" in element_type:
            recommendations.append("✅ Wait for page load after interaction")
            recommendations.append("📊 Monitor for success/error indicators")
        
        if "file" in element_type or "upload" in element_type:
            recommendations.append("📁 Validate file permissions before upload")
            recommendations.append("🔍 Check file type and size restrictions")
        
        return recommendations
    
    async def find_elements_by_intent(self, page: Page, intent: str) -> List[Dict[str, Any]]:
        """Find elements based on AI-classified intent"""
        try:
            # Get all potentially interactive elements
            elements = await page.query_selector_all(
                "input, button, select, textarea, a, [role='button'], [onclick], [tabindex]"
            )
            
            matching_elements = []
            
            for element in elements:
                classification = await self.classify_element(element)
                
                if classification.get("intent") == intent:
                    # Get element position for additional context
                    try:
                        bounding_box = await element.bounding_box()
                        classification["position"] = bounding_box
                    except Exception:
                        classification["position"] = None
                    
                    matching_elements.append(classification)
            
            # Sort by confidence score
            matching_elements.sort(key=lambda x: x.get("confidence_score", 0), reverse=True)
            
            return matching_elements
            
        except Exception as e:
            logger.error(f"❌ Intent-based element search failed: {str(e)}")
            return []
    
    async def get_page_interaction_map(self, page: Page) -> Dict[str, Any]:
        """Generate comprehensive interaction map for the page"""
        try:
            # Get all interactive elements
            elements = await page.query_selector_all(
                "input, button, select, textarea, a, [role='button'], [onclick], [tabindex], [contenteditable]"
            )
            
            interaction_map = {
                "total_elements": len(elements),
                "elements_by_type": {},
                "elements_by_intent": {},
                "security_analysis": {
                    "high_risk_count": 0,
                    "medium_risk_count": 0,
                    "low_risk_count": 0
                },
                "recommendations": []
            }
            
            for element in elements:
                classification = await self.classify_element(element)
                
                # Count by type
                element_type = classification.get("element_type", "unknown")
                interaction_map["elements_by_type"][element_type] = \
                    interaction_map["elements_by_type"].get(element_type, 0) + 1
                
                # Count by intent
                intent = classification.get("intent", "unknown")
                interaction_map["elements_by_intent"][intent] = \
                    interaction_map["elements_by_intent"].get(intent, 0) + 1
                
                # Security analysis
                security_risk = classification.get("security_risk", "low")
                interaction_map["security_analysis"][f"{security_risk}_risk_count"] += 1
            
            # Generate page-level recommendations
            if interaction_map["security_analysis"]["high_risk_count"] > 0:
                interaction_map["recommendations"].append(
                    "⚠️ Page contains high-security-risk elements - use caution"
                )
            
            if interaction_map["elements_by_intent"].get("file_operations", 0) > 0:
                interaction_map["recommendations"].append(
                    "📁 Page has file upload capabilities - check permissions"
                )
            
            return interaction_map
            
        except Exception as e:
            logger.error(f"❌ Page interaction mapping failed: {str(e)}")
            return {"error": str(e)}
    
    async def multi_strategy_element_detection(self, page: Page, target_purpose: str = None) -> Dict[str, Any]:
        """Advanced multi-strategy element detection with purpose classification"""
        try:
            detection_results = {
                "total_elements_found": 0,
                "strategies_used": [],
                "elements_by_strategy": {},
                "elements_by_purpose": {},
                "smart_selectors": {},
                "confidence_scores": {},
                "recommended_interactions": {}
            }
            
            # Strategy 1: Standard HTML tags
            standard_elements = await self._detect_by_standard_tags(page)
            detection_results["elements_by_strategy"]["standard_tags"] = standard_elements
            detection_results["strategies_used"].append("standard_tags")
            
            # Strategy 2: Click handlers detection
            click_elements = await self._detect_by_click_handlers(page)
            detection_results["elements_by_strategy"]["click_handlers"] = click_elements
            detection_results["strategies_used"].append("click_handlers")
            
            # Strategy 3: ARIA roles detection
            aria_elements = await self._detect_by_aria_roles(page)
            detection_results["elements_by_strategy"]["aria_roles"] = aria_elements
            detection_results["strategies_used"].append("aria_roles")
            
            # Strategy 4: Form elements detection
            form_elements = await self._detect_by_form_elements(page)
            detection_results["elements_by_strategy"]["form_elements"] = form_elements
            detection_results["strategies_used"].append("form_elements")
            
            # Combine and deduplicate results
            all_elements = await self._combine_detection_results(
                standard_elements, click_elements, aria_elements, form_elements
            )
            
            # Classify element purposes
            for element_data in all_elements:
                purpose = await self._classify_element_purpose(element_data)
                if purpose not in detection_results["elements_by_purpose"]:
                    detection_results["elements_by_purpose"][purpose] = []
                detection_results["elements_by_purpose"][purpose].append(element_data)
            
            detection_results["total_elements_found"] = len(all_elements)
            
            # Filter by target purpose if specified
            if target_purpose and target_purpose in detection_results["elements_by_purpose"]:
                filtered_elements = detection_results["elements_by_purpose"][target_purpose]
                detection_results["filtered_results"] = filtered_elements
                detection_results["target_purpose_matches"] = len(filtered_elements)
            
            return detection_results
            
        except Exception as e:
            logger.error(f"❌ Multi-strategy detection failed: {str(e)}")
            return {"error": str(e)}
    
    async def _detect_by_standard_tags(self, page: Page) -> List[Dict[str, Any]]:
        """Detect elements using standard HTML tags"""
        elements = []
        for tag in self.detection_strategies['standard_tags']:
            try:
                found_elements = await page.query_selector_all(tag)
                for element in found_elements:
                    element_data = await self._extract_element_data(element, "standard_tags")
                    elements.append(element_data)
            except Exception:
                continue
        return elements
    
    async def _detect_by_click_handlers(self, page: Page) -> List[Dict[str, Any]]:
        """Detect elements with click handlers"""
        elements = []
        for handler in self.detection_strategies['click_handlers']:
            try:
                selector = f"[{handler}]"
                found_elements = await page.query_selector_all(selector)
                for element in found_elements:
                    element_data = await self._extract_element_data(element, "click_handlers")
                    elements.append(element_data)
            except Exception:
                continue
        return elements
    
    async def _detect_by_aria_roles(self, page: Page) -> List[Dict[str, Any]]:
        """Detect elements using ARIA roles"""
        elements = []
        for role in self.detection_strategies['aria_roles']:
            try:
                selector = f'[role="{role}"]'
                found_elements = await page.query_selector_all(selector)
                for element in found_elements:
                    element_data = await self._extract_element_data(element, "aria_roles")
                    elements.append(element_data)
            except Exception:
                continue
        return elements
    
    async def _detect_by_form_elements(self, page: Page) -> List[Dict[str, Any]]:
        """Detect form elements comprehensively"""
        elements = []
        for tag in self.detection_strategies['form_elements']:
            try:
                found_elements = await page.query_selector_all(tag)
                for element in found_elements:
                    element_data = await self._extract_element_data(element, "form_elements")
                    elements.append(element_data)
            except Exception:
                continue
        return elements
    
    async def _extract_element_data(self, element: ElementHandle, detection_strategy: str) -> Dict[str, Any]:
        """Extract comprehensive element data"""
        try:
            tag_name = await element.evaluate('el => el.tagName.toLowerCase()')
            attributes = await element.evaluate('''el => {
                const attrs = {};
                for (let attr of el.attributes) {
                    attrs[attr.name] = attr.value;
                }
                return attrs;
            }''')
            
            # Get element positioning
            bounding_box = await element.bounding_box()
            
            # Get text content
            text_content = await element.text_content() or ""
            inner_text = await element.inner_text() if hasattr(element, 'inner_text') else ""
            
            # Generate smart selectors
            smart_selectors = await self._generate_smart_selectors(element, tag_name, attributes)
            
            return {
                "element": element,
                "tag_name": tag_name,
                "attributes": attributes,
                "text_content": text_content[:100],  # Limit for performance
                "inner_text": inner_text[:100],
                "bounding_box": bounding_box,
                "detection_strategy": detection_strategy,
                "smart_selectors": smart_selectors,
                "element_id": f"{tag_name}_{hash(str(attributes))}"  # Unique identifier
            }
        except Exception as e:
            return {"error": str(e), "detection_strategy": detection_strategy}
    
    async def _combine_detection_results(self, *result_lists) -> List[Dict[str, Any]]:
        """Combine and deduplicate detection results"""
        combined = {}
        
        for result_list in result_lists:
            for element_data in result_list:
                if "error" not in element_data:
                    element_id = element_data.get("element_id")
                    if element_id not in combined:
                        combined[element_id] = element_data
                    else:
                        # Merge detection strategies
                        existing = combined[element_id]
                        if "detection_strategies" not in existing:
                            existing["detection_strategies"] = [existing["detection_strategy"]]
                        existing["detection_strategies"].append(element_data["detection_strategy"])
        
        return list(combined.values())
    
    async def _classify_element_purpose(self, element_data: Dict[str, Any]) -> str:
        """Classify element purpose with enhanced logic"""
        tag_name = element_data.get("tag_name", "")
        attributes = element_data.get("attributes", {})
        text_content = element_data.get("text_content", "").lower()
        
        # File upload detection
        if (tag_name == "input" and attributes.get("type") == "file") or \
           any(keyword in text_content for keyword in ["upload", "attach", "browse"]):
            return "file_upload"
        
        # Form input detection
        if tag_name in ["input", "textarea", "select"]:
            return "form_input"
        
        # Button/action detection
        if tag_name == "button" or attributes.get("role") == "button" or \
           any(keyword in text_content for keyword in ["submit", "save", "continue", "next"]):
            return "action_button"
        
        # Navigation detection
        if tag_name == "a" or any(keyword in text_content for keyword in ["link", "navigate", "go to"]):
            return "navigation"
        
        # Interactive content
        if attributes.get("contenteditable") == "true":
            return "editable_content"
        
        # Drag and drop
        if any(attr in attributes for attr in ["ondrop", "ondragover"]) or \
           any(keyword in text_content for keyword in ["drop", "drag"]):
            return "drag_drop"
        
        return "generic_interactive"
