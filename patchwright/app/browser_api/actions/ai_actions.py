"""
AI-Enhanced Actions - API endpoints for intelligent element detection and smart interactions
"""
from typing import Dict, Optional
from fastapi import APIRouter, Body
from pydantic import BaseModel, Field

from browser_api.core.browser_automation import BrowserAutomation
from browser_api.core.ai_element_detector import AIElementDetector
from browser_api.models.result_models import BrowserActionResult

# Pydantic models for API
class SmartClickAction(BaseModel):
    description: str = Field(..., description="Natural language description of element to click")
    context: Optional[str] = Field(None, description="Additional context about the page/form")
    confidence_threshold: float = Field(default=0.7, description="Minimum confidence for element match")

class SmartFillAction(BaseModel):
    form_data: Dict[str, str] = Field(..., description="Form fields to fill (semantic names)")
    submit_after: bool = Field(default=False, description="Whether to submit form after filling")
    confidence_threshold: float = Field(default=0.7, description="Minimum confidence for element match")

class SemanticSearchAction(BaseModel):
    query: str = Field(..., description="Semantic search query for elements")
    element_type: Optional[str] = Field(None, description="Type of element to find")
    limit: int = Field(default=10, description="Maximum number of results")

class ContextAnalysisAction(BaseModel):
    analyze_forms: bool = Field(default=True, description="Analyze forms on page")
    analyze_buttons: bool = Field(default=True, description="Analyze interactive buttons")
    analyze_links: bool = Field(default=True, description="Analyze navigation links")
    analyze_inputs: bool = Field(default=True, description="Analyze input fields")

# Router for AI-enhanced endpoints
router = APIRouter(prefix="/automation/ai", tags=["ai_enhanced"])

@router.post("/smart-click", summary="Smart Click Element")
async def smart_click_element(action: SmartClickAction = Body(...)):
    """Click an element using natural language description"""
    try:
        browser_automation = BrowserAutomation()
        ai_detector = AIElementDetector()
        
        page = await browser_automation.get_current_page()
        
        # Get page elements and analyze them
        elements = await ai_detector.get_page_elements(page)
        
        # Find best matching element
        matches = await ai_detector.find_element_by_description(
            elements=elements,
            description=action.description,
            context=action.context
        )
        
        if not matches or matches[0].confidence < action.confidence_threshold:
            return BrowserActionResult(
                success=False,
                message=f"No element found matching '{action.description}' with sufficient confidence",
                content={"matches": [m.__dict__ for m in matches[:3]]}
            )
        
        best_match = matches[0]
        
        # Perform the click
        await page.click(best_match.selector)
        
        # Get updated state
        dom_state, screenshot, elements_str, metadata = await browser_automation.get_updated_browser_state("smart_click")
        
        return browser_automation.build_action_result(
            success=True,
            message=f"Successfully clicked element: {best_match.selector}",
            dom_state=dom_state,
            screenshot_base64=screenshot,
            elements=elements_str,
            metadata={
                **metadata,
                "match_confidence": best_match.confidence,
                "match_reasons": best_match.match_reasons,
                "selector_used": best_match.selector
            }
        )
        
    except Exception as e:
        return BrowserActionResult(
            success=False,
            message="Smart click failed",
            error=str(e)
        )

@router.post("/smart-fill-form", summary="Smart Fill Form")
async def smart_fill_form(action: SmartFillAction = Body(...)):
    """Fill form fields using semantic field names"""
    try:
        browser_automation = BrowserAutomation()
        ai_detector = AIElementDetector()
        
        page = await browser_automation.get_current_page()
        
        # Analyze form fields
        form_analysis = await ai_detector.analyze_form_fields(page)
        
        filled_fields = {}
        failed_fields = {}
        
        # Fill each field
        for semantic_name, value in action.form_data.items():
            matches = await ai_detector.find_input_by_semantic_name(
                form_analysis=form_analysis,
                semantic_name=semantic_name
            )
            
            if matches and matches[0].confidence >= action.confidence_threshold:
                best_match = matches[0]
                try:
                    await page.fill(best_match.selector, value)
                    filled_fields[semantic_name] = {
                        "selector": best_match.selector,
                        "confidence": best_match.confidence
                    }
                except Exception as e:
                    failed_fields[semantic_name] = str(e)
            else:
                failed_fields[semantic_name] = "No matching field found"
        
        # Submit form if requested
        if action.submit_after and filled_fields:
            submit_button = await ai_detector.find_submit_button(form_analysis)
            if submit_button:
                await page.click(submit_button.selector)
        
        # Get updated state
        dom_state, screenshot, elements_str, metadata = await browser_automation.get_updated_browser_state("smart_fill_form")
        
        return browser_automation.build_action_result(
            success=len(filled_fields) > 0,
            message=f"Filled {len(filled_fields)}/{len(action.form_data)} fields",
            dom_state=dom_state,
            screenshot_base64=screenshot,
            elements=elements_str,
            metadata={
                **metadata,
                "filled_fields": filled_fields,
                "failed_fields": failed_fields,
                "submitted": action.submit_after and len(filled_fields) > 0
            }
        )
        
    except Exception as e:
        return BrowserActionResult(
            success=False,
            message="Smart form fill failed",
            error=str(e)
        )

@router.post("/semantic-search", summary="Semantic Element Search")
async def semantic_element_search(action: SemanticSearchAction = Body(...)):
    """Search for elements using semantic queries"""
    try:
        browser_automation = BrowserAutomation()
        ai_detector = AIElementDetector()
        
        page = await browser_automation.get_current_page()
        
        # Get page elements
        elements = await ai_detector.get_page_elements(page)
        
        # Perform semantic search
        matches = await ai_detector.semantic_search(
            elements=elements,
            query=action.query,
            element_type=action.element_type,
            limit=action.limit
        )
        
        # Format results
        results = []
        for match in matches:
            results.append({
                "selector": match.selector,
                "confidence": match.confidence,
                "match_reasons": match.match_reasons,
                "element_info": match.element_info,
                "semantic_context": match.semantic_context
            })
        
        return BrowserActionResult(
            success=len(results) > 0,
            message=f"Found {len(results)} matching elements",
            content={
                "query": action.query,
                "matches": results,
                "total_elements_analyzed": len(elements)
            }
        )
        
    except Exception as e:
        return BrowserActionResult(
            success=False,
            message="Semantic search failed",
            error=str(e)
        )

@router.post("/analyze-context", summary="Analyze Page Context")
async def analyze_page_context(action: ContextAnalysisAction = Body(...)):
    """Analyze the current page for interactive elements and context"""
    try:
        browser_automation = BrowserAutomation()
        ai_detector = AIElementDetector()
        
        page = await browser_automation.get_current_page()
        
        analysis = {}
        
        if action.analyze_forms:
            analysis["forms"] = await ai_detector.analyze_form_fields(page)
        
        if action.analyze_buttons:
            analysis["buttons"] = await ai_detector.analyze_buttons(page)
        
        if action.analyze_links:
            analysis["links"] = await ai_detector.analyze_links(page)
        
        if action.analyze_inputs:
            analysis["inputs"] = await ai_detector.analyze_input_fields(page)
        
        # Get page semantic context
        analysis["page_context"] = await ai_detector.analyze_page_semantics(page)
        
        return BrowserActionResult(
            success=True,
            message="Page context analyzed successfully",
            content=analysis
        )
        
    except Exception as e:
        return BrowserActionResult(
            success=False,
            message="Context analysis failed",
            error=str(e)
        )

@router.post("/suggest-actions", summary="Suggest Smart Actions")
async def suggest_smart_actions(action: ContextAnalysisAction = Body(...)):
    """Suggest possible actions based on current page context"""
    try:
        browser_automation = BrowserAutomation()
        ai_detector = AIElementDetector()
        
        page = await browser_automation.get_current_page()
        
        # Analyze page
        analysis = await ai_detector.analyze_page_semantics(page)
        
        # Generate action suggestions
        suggestions = await ai_detector.suggest_actions(analysis)
        
        return BrowserActionResult(
            success=True,
            message="Action suggestions generated",
            content={
                "suggestions": suggestions,
                "page_context": analysis
            }
        )
        
    except Exception as e:
        return BrowserActionResult(
            success=False,
            message="Action suggestion failed",
            error=str(e)
        )
