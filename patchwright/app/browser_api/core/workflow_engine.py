"""
Advanced Workflow Engine for sophisticated web automation flows.
Handles complex multi-step operations, conditional logic, and error recovery.
"""
import asyncio
import json
import time
import traceback
from typing import Dict, List, Optional, Any, Callable, Union
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from browser_api.models.result_models import BrowserActionResult
from browser_api.core.dom_handler import DOMHandler

class WorkflowStepType(Enum):
    """Types of workflow steps"""
    NAVIGATE = "navigate"
    CLICK = "click"
    TYPE = "type"
    WAIT = "wait"
    CONDITION = "condition"
    LOOP = "loop"
    EXTRACT = "extract"
    VALIDATE = "validate"
    SCRIPT = "script"
    BRANCH = "branch"
    PARALLEL = "parallel"
    ERROR_HANDLER = "error_handler"

class WorkflowStatus(Enum):
    """Workflow execution status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"

@dataclass
class WorkflowStep:
    """Individual workflow step"""
    id: str
    type: WorkflowStepType
    name: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    conditions: List[Dict[str, Any]] = field(default_factory=list)
    retry_count: int = 3
    timeout: int = 30
    on_success: Optional[str] = None  # Next step ID
    on_failure: Optional[str] = None  # Error handler step ID
    skip_on_condition: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class WorkflowContext:
    """Workflow execution context"""
    variables: Dict[str, Any] = field(default_factory=dict)
    extracted_data: Dict[str, Any] = field(default_factory=dict)
    step_results: Dict[str, Any] = field(default_factory=dict)
    current_step: Optional[str] = None
    execution_log: List[Dict[str, Any]] = field(default_factory=list)
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None

@dataclass  
class Workflow:
    """Complete workflow definition"""
    id: str
    name: str
    description: str
    steps: List[WorkflowStep]
    variables: Dict[str, Any] = field(default_factory=dict)
    max_execution_time: int = 3600  # 1 hour default
    parallel_execution: bool = False
    error_recovery: bool = True
    notifications: Dict[str, Any] = field(default_factory=dict)

class WorkflowEngine:
    """Advanced workflow execution engine"""
    
    def __init__(self, browser_automation):
        self.browser = browser_automation
        self.running_workflows: Dict[str, Dict] = {}
        self.workflow_templates: Dict[str, Workflow] = {}
        self.logger = browser_automation.logger
        
        # Pre-defined workflow templates
        self._load_default_templates()
        
    def _load_default_templates(self):
        """Load common workflow templates"""
        
        # E-commerce checkout flow
        ecommerce_checkout = Workflow(
            id="ecommerce_checkout",
            name="E-commerce Checkout Flow", 
            description="Complete product purchase flow",
            steps=[
                WorkflowStep(
                    id="search_product",
                    type=WorkflowStepType.TYPE,
                    name="Search for product",
                    parameters={
                        "selector": "input[name='search'], input[type='search'], #search-box",
                        "text": "${product_name}",
                        "submit": True
                    }
                ),
                WorkflowStep(
                    id="select_product", 
                    type=WorkflowStepType.CLICK,
                    name="Select first product",
                    parameters={
                        "selector": ".product-item:first-child a, .search-result:first-child a"
                    },
                    conditions=[
                        {"type": "element_exists", "selector": ".product-item, .search-result"}
                    ]
                ),
                WorkflowStep(
                    id="add_to_cart",
                    type=WorkflowStepType.CLICK,
                    name="Add to cart",
                    parameters={
                        "selector": "button[data-action='add-to-cart'], .add-to-cart, button:contains('Add to Cart')"
                    }
                ),
                WorkflowStep(
                    id="go_to_cart",
                    type=WorkflowStepType.CLICK, 
                    name="Go to cart",
                    parameters={
                        "selector": ".cart-icon, .shopping-cart, a[href*='cart']"
                    }
                ),
                WorkflowStep(
                    id="checkout",
                    type=WorkflowStepType.CLICK,
                    name="Proceed to checkout",
                    parameters={
                        "selector": "button:contains('Checkout'), .checkout-btn, #proceed-to-checkout"
                    }
                ),
                WorkflowStep(
                    id="fill_shipping",
                    type=WorkflowStepType.SCRIPT,
                    name="Fill shipping information",
                    parameters={
                        "script": "fill_form_data",
                        "form_data": {
                            "firstName": "${first_name}",
                            "lastName": "${last_name}", 
                            "email": "${email}",
                            "address": "${address}",
                            "city": "${city}",
                            "zipCode": "${zip_code}"
                        }
                    }
                ),
                WorkflowStep(
                    id="select_payment",
                    type=WorkflowStepType.CONDITION,
                    name="Handle payment method",
                    parameters={
                        "conditions": [
                            {
                                "if": "payment_method == 'card'",
                                "then": "fill_card_details",
                                "else": "select_other_payment"
                            }
                        ]
                    }
                )
            ]
        )
        
        # Form automation template
        form_automation = Workflow(
            id="form_automation",
            name="Smart Form Filling",
            description="Intelligently fill any web form",
            steps=[
                WorkflowStep(
                    id="analyze_form",
                    type=WorkflowStepType.EXTRACT,
                    name="Analyze form structure", 
                    parameters={
                        "extract_type": "form_fields",
                        "selector": "form"
                    }
                ),
                WorkflowStep(
                    id="fill_form",
                    type=WorkflowStepType.SCRIPT,
                    name="Fill form intelligently",
                    parameters={
                        "script": "smart_form_fill",
                        "use_ai_matching": True
                    }
                ),
                WorkflowStep(
                    id="validate_form",
                    type=WorkflowStepType.VALIDATE,
                    name="Validate form data",
                    parameters={
                        "validation_rules": ["required_fields", "email_format", "phone_format"]
                    }
                ),
                WorkflowStep(
                    id="submit_form",
                    type=WorkflowStepType.CLICK,
                    name="Submit form",
                    parameters={
                        "selector": "input[type='submit'], button[type='submit'], .submit-btn"
                    }
                )
            ]
        )
        
        # Data extraction workflow
        data_extraction = Workflow(
            id="data_extraction", 
            name="Comprehensive Data Extraction",
            description="Extract structured data from pages",
            steps=[
                WorkflowStep(
                    id="scroll_and_load",
                    type=WorkflowStepType.SCRIPT,
                    name="Load all dynamic content",
                    parameters={
                        "script": "infinite_scroll",
                        "max_scrolls": 10
                    }
                ),
                WorkflowStep(
                    id="extract_structured_data",
                    type=WorkflowStepType.EXTRACT,
                    name="Extract structured data",
                    parameters={
                        "extract_type": "structured",
                        "schemas": ["${extraction_schema}"],
                        "ai_enhancement": True
                    }
                ),
                WorkflowStep(
                    id="validate_data",
                    type=WorkflowStepType.VALIDATE, 
                    name="Validate extracted data",
                    parameters={
                        "validation_schema": "${validation_schema}",
                        "required_fields": "${required_fields}"
                    }
                ),
                WorkflowStep(
                    id="export_data",
                    type=WorkflowStepType.SCRIPT,
                    name="Export data",
                    parameters={
                        "script": "export_data",
                        "format": "${export_format}",
                        "destination": "${export_destination}"
                    }
                )
            ]
        )
        
        self.workflow_templates = {
            "ecommerce_checkout": ecommerce_checkout,
            "form_automation": form_automation, 
            "data_extraction": data_extraction
        }
    
    async def execute_workflow(self, workflow: Union[str, Workflow], 
                             variables: Dict[str, Any] = None,
                             context: WorkflowContext = None) -> Dict[str, Any]:
        """Execute a complete workflow"""
        
        # Handle workflow parameter
        if isinstance(workflow, str):
            if workflow not in self.workflow_templates:
                raise ValueError(f"Workflow template '{workflow}' not found")
            workflow_obj = self.workflow_templates[workflow]
        else:
            workflow_obj = workflow
            
        # Initialize context
        if context is None:
            context = WorkflowContext()
        context.variables.update(variables or {})
        context.variables.update(workflow_obj.variables)
        context.start_time = datetime.now()
        
        # Register running workflow
        execution_id = f"{workflow_obj.id}_{int(time.time())}"
        self.running_workflows[execution_id] = {
            "workflow": workflow_obj,
            "context": context,
            "status": WorkflowStatus.RUNNING,
            "current_step": None
        }
        
        try:
            self.logger.info(f"Starting workflow execution: {workflow_obj.name}")
            
            # Execute workflow steps
            result = await self._execute_workflow_steps(workflow_obj, context)
            
            context.end_time = datetime.now()
            self.running_workflows[execution_id]["status"] = WorkflowStatus.COMPLETED
            
            return {
                "success": True,
                "execution_id": execution_id,
                "workflow_name": workflow_obj.name,
                "context": context,
                "execution_time": (context.end_time - context.start_time).total_seconds(),
                "steps_executed": len(context.step_results),
                "extracted_data": context.extracted_data,
                "final_result": result
            }
            
        except Exception as e:
            context.end_time = datetime.now() 
            self.running_workflows[execution_id]["status"] = WorkflowStatus.FAILED
            self.logger.error(f"Workflow execution failed: {str(e)}")
            
            return {
                "success": False,
                "execution_id": execution_id,
                "workflow_name": workflow_obj.name,
                "error": str(e),
                "context": context,
                "execution_time": (context.end_time - context.start_time).total_seconds()
            }
            
    async def _execute_workflow_steps(self, workflow: Workflow, 
                                    context: WorkflowContext) -> Any:
        """Execute workflow steps with proper flow control"""
        
        current_step_id = workflow.steps[0].id if workflow.steps else None
        final_result = None
        
        while current_step_id:
            step = self._get_step_by_id(workflow, current_step_id)
            if not step:
                break
                
            context.current_step = step.id
            self.logger.info(f"Executing step: {step.name}")
            
            try:
                # Check conditions
                if not await self._check_step_conditions(step, context):
                    self.logger.info(f"Step conditions not met, skipping: {step.name}")
                    current_step_id = step.on_success
                    continue
                
                # Execute step with retry logic
                step_result = await self._execute_step_with_retry(step, context)
                
                # Store result
                context.step_results[step.id] = step_result
                context.execution_log.append({
                    "step_id": step.id,
                    "step_name": step.name,
                    "timestamp": datetime.now(),
                    "success": True,
                    "result": step_result
                })
                
                # Determine next step
                if step_result and hasattr(step_result, 'success') and not step_result.success:
                    current_step_id = step.on_failure
                else:
                    current_step_id = step.on_success
                    final_result = step_result
                    
                # If no explicit next step, try to find next sequential step
                if not current_step_id:
                    current_step_idx = workflow.steps.index(step)
                    if current_step_idx + 1 < len(workflow.steps):
                        current_step_id = workflow.steps[current_step_idx + 1].id
                        
            except Exception as e:
                self.logger.error(f"Step execution failed: {step.name} - {str(e)}")
                context.execution_log.append({
                    "step_id": step.id,
                    "step_name": step.name, 
                    "timestamp": datetime.now(),
                    "success": False,
                    "error": str(e)
                })
                
                if workflow.error_recovery and step.on_failure:
                    current_step_id = step.on_failure
                else:
                    raise e
        
        return final_result
    
    async def _execute_step_with_retry(self, step: WorkflowStep, 
                                     context: WorkflowContext) -> Any:
        """Execute a single step with retry logic"""
        
        last_error = None
        for attempt in range(step.retry_count):
            try:
                # Execute based on step type
                result = await self._execute_single_step(step, context)
                return result
                
            except Exception as e:
                last_error = e
                self.logger.warning(f"Step attempt {attempt + 1} failed: {str(e)}")
                
                if attempt < step.retry_count - 1:
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
                    
        raise last_error
    
    async def _execute_single_step(self, step: WorkflowStep, 
                                 context: WorkflowContext) -> Any:
        """Execute a single workflow step"""
        
        # Substitute variables in parameters
        params = self._substitute_variables(step.parameters, context)
        
        if step.type == WorkflowStepType.NAVIGATE:
            page = await self.browser.get_current_page()
            await page.goto(params["url"])
            return await DOMHandler.get_updated_browser_state(page, "navigate")
            
        elif step.type == WorkflowStepType.CLICK:
            from browser_api.actions.interaction import InteractionActions
            return await InteractionActions.click(
                self.browser, 
                type("obj", (), {"selector": params["selector"]})()
            )
            
        elif step.type == WorkflowStepType.TYPE:
            from browser_api.actions.interaction import InteractionActions  
            return await InteractionActions.type_text(
                self.browser,
                type("obj", (), {
                    "selector": params["selector"],
                    "text": params["text"],
                    "submit": params.get("submit", False)
                })()
            )
            
        elif step.type == WorkflowStepType.WAIT:
            if "timeout" in params:
                await asyncio.sleep(params["timeout"])
            elif "element" in params:
                page = await self.browser.get_current_page()
                await page.wait_for_selector(params["element"], timeout=step.timeout * 1000)
            elif "condition" in params:
                await self._wait_for_condition(params["condition"], context, step.timeout)
            
        elif step.type == WorkflowStepType.EXTRACT:
            return await self._extract_data(params, context)
            
        elif step.type == WorkflowStepType.VALIDATE:
            return await self._validate_data(params, context)
            
        elif step.type == WorkflowStepType.SCRIPT:
            return await self._execute_custom_script(params, context)
            
        elif step.type == WorkflowStepType.CONDITION:
            return await self._handle_conditional_logic(params, context)
            
        elif step.type == WorkflowStepType.LOOP:
            return await self._execute_loop(params, context)
            
        return None
    
    async def _extract_data(self, params: Dict[str, Any], 
                          context: WorkflowContext) -> Dict[str, Any]:
        """Extract data from current page"""
        page = await self.browser.get_current_page()
        
        if params.get("extract_type") == "form_fields":
            # Extract form structure
            form_data = await page.evaluate("""
            () => {
                const forms = Array.from(document.querySelectorAll('form'));
                return forms.map(form => {
                    const inputs = Array.from(form.querySelectorAll('input, select, textarea'));
                    return {
                        action: form.action,
                        method: form.method,
                        fields: inputs.map(input => ({
                            name: input.name,
                            type: input.type,
                            id: input.id,
                            placeholder: input.placeholder,
                            required: input.required,
                            value: input.value
                        }))
                    };
                });
            }
            """)
            context.extracted_data["forms"] = form_data
            
        elif params.get("extract_type") == "structured":
            # Extract structured data using CSS selectors or schemas
            schemas = params.get("schemas", [])
            extracted = {}
            
            for schema_name, schema in schemas.items():
                if isinstance(schema, dict):
                    schema_data = {}
                    for field_name, selector in schema.items():
                        try:
                            elements = await page.query_selector_all(selector)
                            if elements:
                                values = []
                                for element in elements:
                                    text = await element.inner_text()
                                    values.append(text.strip())
                                schema_data[field_name] = values if len(values) > 1 else values[0] if values else None
                        except:
                            schema_data[field_name] = None
                    extracted[schema_name] = schema_data
                    
            context.extracted_data["structured"] = extracted
            
        return context.extracted_data
    
    async def _validate_data(self, params: Dict[str, Any], 
                           context: WorkflowContext) -> Dict[str, Any]:
        """Validate extracted or form data"""
        validation_results = {"valid": True, "errors": []}
        
        rules = params.get("validation_rules", [])
        data_to_validate = context.extracted_data
        
        for rule in rules:
            if rule == "required_fields":
                required = params.get("required_fields", [])
                for field in required:
                    if field not in data_to_validate or not data_to_validate[field]:
                        validation_results["valid"] = False
                        validation_results["errors"].append(f"Required field missing: {field}")
                        
            elif rule == "email_format":
                import re
                email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
                for key, value in data_to_validate.items():
                    if "email" in key.lower() and value:
                        if not re.match(email_pattern, str(value)):
                            validation_results["valid"] = False
                            validation_results["errors"].append(f"Invalid email format: {value}")
        
        return validation_results
    
    async def _execute_custom_script(self, params: Dict[str, Any], 
                                   context: WorkflowContext) -> Any:
        """Execute custom automation scripts"""
        script_name = params.get("script")
        
        if script_name == "smart_form_fill":
            return await self._smart_form_fill(params, context)
        elif script_name == "infinite_scroll":
            return await self._infinite_scroll(params, context)
        elif script_name == "export_data":
            return await self._export_data(params, context)
        elif script_name == "fill_form_data":
            return await self._fill_form_data(params, context)
            
        return None
    
    async def _smart_form_fill(self, params: Dict[str, Any], 
                             context: WorkflowContext) -> Any:
        """Intelligently fill forms using AI field matching"""
        page = await self.browser.get_current_page()
        
        # Get form fields  
        form_fields = await page.evaluate("""
        () => {
            const inputs = Array.from(document.querySelectorAll('input, select, textarea'));
            return inputs.map(input => ({
                selector: input.tagName.toLowerCase() + 
                         (input.id ? '#' + input.id : '') + 
                         (input.name ? '[name="' + input.name + '"]' : '') +
                         (input.className ? '.' + input.className.split(' ').join('.') : ''),
                name: input.name,
                type: input.type,
                id: input.id,
                placeholder: input.placeholder,
                label: input.labels && input.labels[0] ? input.labels[0].innerText : '',
                ariaLabel: input.getAttribute('aria-label')
            }));
        }
        """)
        
        # Smart field matching
        form_data = params.get("form_data", {})
        
        for field_key, field_value in form_data.items():
            best_match = self._find_best_field_match(field_key, form_fields)
            if best_match:
                try:
                    await page.fill(best_match["selector"], str(field_value))
                except:
                    await page.type(best_match["selector"], str(field_value))
                    
        return {"filled_fields": len(form_data)}
    
    def _find_best_field_match(self, field_key: str, form_fields: List[Dict]) -> Optional[Dict]:
        """Find the best matching form field using fuzzy matching"""
        import difflib
        
        field_key_lower = field_key.lower()
        best_score = 0
        best_match = None
        
        for field in form_fields:
            # Check various field attributes
            attributes_to_check = [
                field.get("name", ""),
                field.get("id", ""),
                field.get("placeholder", ""),
                field.get("label", ""),
                field.get("ariaLabel", "")
            ]
            
            for attr in attributes_to_check:
                if attr:
                    score = difflib.SequenceMatcher(None, field_key_lower, attr.lower()).ratio()
                    if score > best_score:
                        best_score = score
                        best_match = field
                        
        return best_match if best_score > 0.6 else None
    
    async def _infinite_scroll(self, params: Dict[str, Any], 
                             context: WorkflowContext) -> Dict[str, Any]:
        """Perform infinite scrolling to load dynamic content"""
        page = await self.browser.get_current_page()
        max_scrolls = params.get("max_scrolls", 10)
        
        scroll_count = 0
        previous_height = 0
        
        while scroll_count < max_scrolls:
            current_height = await page.evaluate("document.body.scrollHeight")
            
            if current_height == previous_height:
                break
                
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await asyncio.sleep(2)  # Wait for content to load
            
            previous_height = current_height  
            scroll_count += 1
            
        return {"scrolls_performed": scroll_count, "final_height": current_height}
    
    def _substitute_variables(self, params: Dict[str, Any], 
                            context: WorkflowContext) -> Dict[str, Any]:
        """Substitute variables in parameters using ${variable} syntax"""
        import re
        
        def replace_vars(obj):
            if isinstance(obj, str):
                # Find all ${variable} patterns
                pattern = r'\$\{([^}]+)\}'
                def replacer(match):
                    var_name = match.group(1)
                    return str(context.variables.get(var_name, match.group(0)))
                return re.sub(pattern, replacer, obj)
            elif isinstance(obj, dict):
                return {k: replace_vars(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [replace_vars(item) for item in obj]
            return obj
            
        return replace_vars(params)
    
    def _get_step_by_id(self, workflow: Workflow, step_id: str) -> Optional[WorkflowStep]:
        """Get workflow step by ID"""
        return next((step for step in workflow.steps if step.id == step_id), None)
    
    async def _check_step_conditions(self, step: WorkflowStep, 
                                   context: WorkflowContext) -> bool:
        """Check if step conditions are met"""
        for condition in step.conditions:
            if not await self._evaluate_condition(condition, context):
                return False
        return True
        
    async def _evaluate_condition(self, condition: Dict[str, Any], 
                                context: WorkflowContext) -> bool:
        """Evaluate a single condition"""
        condition_type = condition.get("type")
        
        if condition_type == "element_exists":
            page = await self.browser.get_current_page()
            selector = condition.get("selector")
            try:
                element = await page.query_selector(selector)
                return element is not None
            except:
                return False
                
        elif condition_type == "variable_equals":
            var_name = condition.get("variable")
            expected_value = condition.get("value")
            return context.variables.get(var_name) == expected_value
            
        return True
    
    def get_workflow_status(self, execution_id: str) -> Dict[str, Any]:
        """Get status of a running workflow"""
        if execution_id not in self.running_workflows:
            return {"error": "Workflow not found"}
            
        workflow_info = self.running_workflows[execution_id]
        return {
            "execution_id": execution_id,
            "workflow_name": workflow_info["workflow"].name,
            "status": workflow_info["status"].value,
            "current_step": workflow_info["context"].current_step,
            "steps_completed": len(workflow_info["context"].step_results),
            "execution_time": (datetime.now() - workflow_info["context"].start_time).total_seconds() if workflow_info["context"].start_time else 0
        }
    
    def cancel_workflow(self, execution_id: str) -> bool:
        """Cancel a running workflow"""
        if execution_id in self.running_workflows:
            self.running_workflows[execution_id]["status"] = WorkflowStatus.CANCELLED
            return True
        return False
