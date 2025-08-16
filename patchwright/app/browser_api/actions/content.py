"""
Content extraction and PDF generation actions for browser automation.
This module provides functionality for extracting content and generating PDFs.
"""
import traceback
import asyncio
from typing import Dict, Any

from fastapi import Body
from browser_api.models.action_models import NoParamsAction, ExtractContentAction
from browser_api.core.dom_handler import DOMHandler
from browser_api.utils.pdf_utils import PDFUtils
from browser_api.utils.screenshot_utils import ScreenshotUtils

class ContentActions:
    """Content extraction and PDF generation browser actions"""
    
    @staticmethod
    async def extract_content(browser_instance, action: ExtractContentAction = Body(...)):
        """Extract content from the current page"""
        try:
            page = await browser_instance.get_current_page()
            
            try:
                # Get all text content from the page
                content = await page.evaluate("""
                () => {
                    return document.body.innerText;
                }
                """)
                
                success = True
                message = "Extracted content from page"
                if action.goal:
                    message += f" (Goal: {action.goal})"
                error = ""
            except Exception as extract_error:
                print(f"Error extracting content: {extract_error}")
                traceback.print_exc()
                success = False
                message = "Failed to extract content from page"
                error = str(extract_error)
                content = ""
            
            # Get updated state after action
            dom_state, screenshot, elements, metadata = await DOMHandler.get_updated_browser_state(page, "extract_content")
            
            # Add OCR text if screenshot is available
            ocr_text = None
            if screenshot:
                try:
                    ocr_text = ScreenshotUtils.extract_text_from_image(screenshot)
                except Exception as ocr_error:
                    print(f"Error extracting OCR text: {ocr_error}")
            
            result = browser_instance.build_action_result(
                success,
                message,
                dom_state,
                screenshot,
                elements,
                metadata,
                error=error,
                content=content
            )
            
            # Add OCR text if available
            if ocr_text:
                result.ocr_text = ocr_text
                
            return result
        except Exception as e:
            print(f"Unexpected error in extract_content: {e}")
            traceback.print_exc()
            return browser_instance.build_action_result(
                False,
                str(e),
                None,
                "",
                "",
                {},
                error=str(e)
            )
    
    @staticmethod
    async def save_pdf(browser_instance, pdf_options: Dict[str, Any] = Body(None)):
        """Save the current page as a PDF"""
        try:
            page = await browser_instance.get_current_page()
            
            try:
                # Generate PDF
                pdf_content = await PDFUtils.generate_pdf(page, pdf_options)
                
                success = pdf_content != ""
                message = "Saved page as PDF" if success else "Failed to save page as PDF"
                error = "" if success else "PDF generation failed"
            except Exception as pdf_error:
                print(f"Error saving PDF: {pdf_error}")
                traceback.print_exc()
                success = False
                message = "Failed to save page as PDF"
                error = str(pdf_error)
                pdf_content = ""
            
            # Get updated state after action
            dom_state, screenshot, elements, metadata = await DOMHandler.get_updated_browser_state(page, "save_pdf")
            
            return browser_instance.build_action_result(
                success,
                message,
                dom_state,
                screenshot,
                elements,
                metadata,
                error=error,
                content=pdf_content
            )
        except Exception as e:
            print(f"Unexpected error in save_pdf: {e}")
            traceback.print_exc()
            return browser_instance.build_action_result(
                False,
                str(e),
                None,
                "",
                "",
                {},
                error=str(e)
            )
    
    @staticmethod
    async def generate_pdf(browser_instance, pdf_options: Dict[str, Any] = Body(None)):
        """Generate a PDF of the current page and return as base64 encoded string"""
        # This is essentially the same as save_pdf, but kept for backwards compatibility
        return await ContentActions.save_pdf(browser_instance, pdf_options)
    
    @staticmethod
    async def take_screenshot(browser_instance, action: NoParamsAction = Body(...)):
        """Take a screenshot of the current page"""
        try:
            page = await browser_instance.get_current_page()
            
            try:
                # Take a screenshot of the full page
                screenshot_bytes = await page.screenshot(full_page=True)
                
                # Convert to base64 for JSON response
                import base64
                screenshot_base64 = base64.b64encode(screenshot_bytes).decode('utf-8')
                
                success = True
                message = "Screenshot taken successfully"
                error = ""
            except Exception as screenshot_error:
                print(f"Error taking screenshot: {screenshot_error}")
                traceback.print_exc()
                success = False
                message = "Failed to take screenshot"
                error = str(screenshot_error)
                screenshot_base64 = ""
            
            # Get updated state after action
            dom_state, screenshot, elements, metadata = await DOMHandler.get_updated_browser_state(page, "take_screenshot")
            
            return browser_instance.build_action_result(
                success,
                message,
                dom_state,
                screenshot_base64,  # Use the new screenshot we just took
                elements,
                metadata,
                error=error,
                content=screenshot_base64
            )
        except Exception as e:
            print(f"Unexpected error in take_screenshot: {e}")
            traceback.print_exc()
            return browser_instance.build_action_result(
                False,
                str(e),
                None,
                "",
                "",
                {},
                error=str(e)
            )

    @staticmethod
    async def get_page_content(browser_instance, action: NoParamsAction = Body(...)):
        """Get comprehensive page content in multiple formats (HTML, text, markdown, structured data, etc.)"""
        try:
            page = await browser_instance.get_current_page()
            
            # Get various content formats
            content_data = {}
            
            try:
                # Get raw HTML
                html_content = await page.content()
                content_data["html"] = html_content
                
                # Get text content
                text_content = await page.evaluate("() => document.body.innerText")
                content_data["text"] = text_content
                
                # Get page title and URL
                content_data["title"] = await page.title()
                content_data["url"] = page.url
                
                # Get meta data
                meta_data = await page.evaluate("""
                () => {
                    const metas = Array.from(document.getElementsByTagName('meta'));
                    const metaData = {};
                    metas.forEach(meta => {
                        const name = meta.getAttribute('name') || meta.getAttribute('property') || meta.getAttribute('http-equiv');
                        const content = meta.getAttribute('content');
                        if (name && content) {
                            metaData[name] = content;
                        }
                    });
                    return metaData;
                }
                """)
                content_data["metadata"] = meta_data
                
                # Get structured data (JSON-LD, microdata)
                structured_data = await page.evaluate("""
                () => {
                    const scripts = Array.from(document.querySelectorAll('script[type="application/ld+json"]'));
                    return scripts.map(script => {
                        try {
                            return JSON.parse(script.textContent);
                        } catch (e) {
                            return null;
                        }
                    }).filter(data => data !== null);
                }
                """)
                content_data["structured_data"] = structured_data
                
                success = True
                message = "Retrieved comprehensive page content"
                error = ""
                
            except Exception as content_error:
                print(f"Error getting page content: {content_error}")
                success = False
                message = "Failed to get page content"
                error = str(content_error)
                content_data = {}
            
            # Get updated state
            dom_state, screenshot, elements, metadata = await DOMHandler.get_updated_browser_state(page, "get_page_content")
            
            return browser_instance.build_action_result(
                success,
                message,
                dom_state,
                screenshot,
                elements,
                metadata,
                error=error,
                content=content_data
            )
            
        except Exception as e:
            print(f"Unexpected error in get_page_content: {e}")
            return browser_instance.build_action_result(
                False,
                str(e),
                None,
                "",
                "",
                {},
                error=str(e)
            )

    @staticmethod
    async def get_page_html(browser_instance, action: NoParamsAction = Body(...)):
        """Get raw HTML content of the current page"""
        try:
            page = await browser_instance.get_current_page()
            
            try:
                html_content = await page.content()
                success = True
                message = "Retrieved page HTML"
                error = ""
            except Exception as html_error:
                print(f"Error getting page HTML: {html_error}")
                success = False
                message = "Failed to get page HTML"
                error = str(html_error)
                html_content = ""
            
            # Get updated state
            dom_state, screenshot, elements, metadata = await DOMHandler.get_updated_browser_state(page, "get_page_html")
            
            return browser_instance.build_action_result(
                success,
                message,
                dom_state,
                screenshot,
                elements,
                metadata,
                error=error,
                content=html_content
            )
            
        except Exception as e:
            print(f"Unexpected error in get_page_html: {e}")
            return browser_instance.build_action_result(
                False,
                str(e),
                None,
                "",
                "",
                {},
                error=str(e)
            )

    @staticmethod
    async def extract_structured_data(browser_instance, action: NoParamsAction = Body(...)):
        """Extract structured data (JSON-LD, microdata, meta tags) from the current page"""
        try:
            page = await browser_instance.get_current_page()
            
            try:
                structured_data = await page.evaluate("""
                () => {
                    const data = {
                        jsonLD: [],
                        microdata: [],
                        openGraph: {},
                        twitter: {},
                        schema: []
                    };
                    
                    // Extract JSON-LD
                    const jsonLDScripts = document.querySelectorAll('script[type="application/ld+json"]');
                    jsonLDScripts.forEach(script => {
                        try {
                            data.jsonLD.push(JSON.parse(script.textContent));
                        } catch (e) {}
                    });
                    
                    // Extract Open Graph data
                    const ogMetas = document.querySelectorAll('meta[property^="og:"]');
                    ogMetas.forEach(meta => {
                        const property = meta.getAttribute('property');
                        const content = meta.getAttribute('content');
                        if (property && content) {
                            data.openGraph[property] = content;
                        }
                    });
                    
                    // Extract Twitter Card data
                    const twitterMetas = document.querySelectorAll('meta[name^="twitter:"]');
                    twitterMetas.forEach(meta => {
                        const name = meta.getAttribute('name');
                        const content = meta.getAttribute('content');
                        if (name && content) {
                            data.twitter[name] = content;
                        }
                    });
                    
                    // Extract microdata
                    const microdataElements = document.querySelectorAll('[itemtype]');
                    microdataElements.forEach(element => {
                        const itemData = {
                            type: element.getAttribute('itemtype'),
                            properties: {}
                        };
                        
                        const propElements = element.querySelectorAll('[itemprop]');
                        propElements.forEach(prop => {
                            const propName = prop.getAttribute('itemprop');
                            const propValue = prop.getAttribute('content') || prop.textContent;
                            if (propName && propValue) {
                                itemData.properties[propName] = propValue;
                            }
                        });
                        
                        data.microdata.push(itemData);
                    });
                    
                    return data;
                }
                """)
                
                success = True
                message = "Extracted structured data from page"
                error = ""
                
            except Exception as data_error:
                print(f"Error extracting structured data: {data_error}")
                success = False
                message = "Failed to extract structured data"
                error = str(data_error)
                structured_data = {}
            
            # Get updated state
            dom_state, screenshot, elements, metadata = await DOMHandler.get_updated_browser_state(page, "extract_structured_data")
            
            return browser_instance.build_action_result(
                success,
                message,
                dom_state,
                screenshot,
                elements,
                metadata,
                error=error,
                content=structured_data
            )
            
        except Exception as e:
            print(f"Unexpected error in extract_structured_data: {e}")
            return browser_instance.build_action_result(
                False,
                str(e),
                None,
                "",
                "",
                {},
                error=str(e)
            )
