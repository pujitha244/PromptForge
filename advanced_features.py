
import asyncio
import concurrent.futures
from typing import Dict, List, Any, Callable
import json
import logging
from dataclasses import dataclass, field
from enum import Enum

class NodeType(Enum):
    PROMPT = "prompt"
    CONDITION = "condition"
    MERGE = "merge"
    PARALLEL = "parallel"
    LOOP = "loop"
    WEBHOOK = "webhook"

@dataclass
class AdvancedWorkflowNode:
    id: str
    type: NodeType
    prompt: str = ""
    model: str = "gpt-3.5-turbo"
    temperature: float = 0.7
    max_tokens: int = 1000
    position: Dict[str, int] = field(default_factory=lambda: {"x": 0, "y": 0})
    connections: List[str] = field(default_factory=list)
    conditions: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # Advanced features
    retry_count: int = 3
    timeout: int = 30
    fallback_prompt: str = ""
    validation_rules: List[str] = field(default_factory=list)

class AdvancedWorkflowEngine:
    def __init__(self, openai_manager):
        self.openai_manager = openai_manager
        self.workflows = {}
        self.execution_logs = []
        self.hooks = {}
        
    def add_hook(self, hook_name: str, callback: Callable):
        """Add execution hooks for monitoring"""
        if hook_name not in self.hooks:
            self.hooks[hook_name] = []
        self.hooks[hook_name].append(callback)
    
    def execute_hook(self, hook_name: str, *args, **kwargs):
        """Execute registered hooks"""
        if hook_name in self.hooks:
            for callback in self.hooks[hook_name]:
                try:
                    callback(*args, **kwargs)
                except Exception as e:
                    logging.error(f"Hook {hook_name} failed: {e}")
    
    async def execute_workflow_async(self, workflow_id: str, input_data: str, 
                                   parallel_execution: bool = False) -> Dict:
        """Execute workflow with async support and parallel processing"""
        if workflow_id not in self.workflows:
            return {"error": "Workflow not found"}
        
        workflow = self.workflows[workflow_id]
        nodes = [AdvancedWorkflowNode(**node) for node in workflow['nodes']]
        
        self.execute_hook('workflow_start', workflow_id, input_data)
        
        if parallel_execution:
            return await self._execute_parallel(nodes, input_data)
        else:
            return await self._execute_sequential(nodes, input_data)
    
    async def _execute_sequential(self, nodes: List[AdvancedWorkflowNode], 
                                input_data: str) -> Dict:
        """Execute nodes sequentially"""
        results = {}
        current_input = input_data
        
        for node in nodes:
            try:
                self.execute_hook('node_start', node.id, current_input)
                
                result = await self._execute_node_with_retry(node, current_input)
                results[node.id] = result
                current_input = result['output']
                
                self.execute_hook('node_complete', node.id, result)
                
            except Exception as e:
                self.execute_hook('node_error', node.id, str(e))
                if node.fallback_prompt:
                    # Execute fallback
                    fallback_node = AdvancedWorkflowNode(
                        id=f"{node.id}_fallback",
                        type=NodeType.PROMPT,
                        prompt=node.fallback_prompt,
                        model=node.model
                    )
                    result = await self._execute_node_with_retry(fallback_node, current_input)
                    results[node.id] = result
                    current_input = result['output']
                else:
                    results[node.id] = {"error": str(e)}
                    break
        
        return results
    
    async def _execute_parallel(self, nodes: List[AdvancedWorkflowNode], 
                              input_data: str) -> Dict:
        """Execute compatible nodes in parallel"""
        results = {}
        
        # Group nodes by execution layers
        layers = self._create_execution_layers(nodes)
        
        for layer in layers:
            if len(layer) == 1:
                # Single node execution
                node = layer[0]
                result = await self._execute_node_with_retry(node, input_data)
                results[node.id] = result
                input_data = result['output']
            else:
                # Parallel execution
                tasks = []
                for node in layer:
                    task = self._execute_node_with_retry(node, input_data)
                    tasks.append(task)
                
                layer_results = await asyncio.gather(*tasks, return_exceptions=True)
                
                for node, result in zip(layer, layer_results):
                    if isinstance(result, Exception):
                        results[node.id] = {"error": str(result)}
                    else:
                        results[node.id] = result
                
                # Merge results for next layer
                input_data = self._merge_parallel_results(layer_results)
        
        return results
    
    def _create_execution_layers(self, nodes: List[AdvancedWorkflowNode]) -> List[List[AdvancedWorkflowNode]]:
        """Create execution layers for parallel processing"""
        layers = []
        remaining_nodes = nodes.copy()
        
        while remaining_nodes:
            current_layer = []
            nodes_to_remove = []
            
            for node in remaining_nodes:
                # Check if node dependencies are satisfied
                if self._can_execute_node(node, [n.id for layer in layers for n in layer]):
                    current_layer.append(node)
                    nodes_to_remove.append(node)
            
            for node in nodes_to_remove:
                remaining_nodes.remove(node)
            
            if current_layer:
                layers.append(current_layer)
            else:
                # Circular dependency or other issue
                layers.append(remaining_nodes)
                break
        
        return layers
    
    def _can_execute_node(self, node: AdvancedWorkflowNode, completed_nodes: List[str]) -> bool:
        """Check if a node can be executed based on dependencies"""
        # Simple dependency check - in real implementation, this would be more sophisticated
        return True
    
    def _merge_parallel_results(self, results: List[Dict]) -> str:
        """Merge results from parallel execution"""
        valid_results = [r for r in results if isinstance(r, dict) and 'output' in r]
        if valid_results:
            return " ".join([r['output'] for r in valid_results])
        return ""
    
    async def _execute_node_with_retry(self, node: AdvancedWorkflowNode, 
                                     input_data: str) -> Dict:
        """Execute a node with retry logic"""
        for attempt in range(node.retry_count):
            try:
                # Format prompt
                formatted_prompt = node.prompt.replace("{input}", input_data)
                
                # Add timeout
                result = await asyncio.wait_for(
                    self._execute_single_prompt(node, formatted_prompt),
                    timeout=node.timeout
                )
                
                # Validate result
                if self._validate_result(result, node.validation_rules):
                    return {
                        'input': input_data,
                        'prompt': formatted_prompt,
                        'output': result,
                        'attempts': attempt + 1
                    }
                else:
                    raise ValueError("Validation failed")
                    
            except Exception as e:
                if attempt == node.retry_count - 1:
                    raise e
                await asyncio.sleep(2 ** attempt)  # Exponential backoff
        
        raise Exception("Max retries exceeded")
    
    async def _execute_single_prompt(self, node: AdvancedWorkflowNode, prompt: str) -> str:
        """Execute a single prompt asynchronously"""
        # Wrap synchronous OpenAI call in async
        loop = asyncio.get_event_loop()
        with concurrent.futures.ThreadPoolExecutor() as executor:
            result = await loop.run_in_executor(
                executor,
                self.openai_manager.execute_prompt,
                prompt,
                node.model,
                node.temperature,
                node.max_tokens
            )
        return result
    
    def _validate_result(self, result: str, validation_rules: List[str]) -> bool:
        """Validate result against rules"""
        if not validation_rules:
            return True
        
        for rule in validation_rules:
            if rule == "not_empty" and not result.strip():
                return False
            elif rule == "max_length_500" and len(result) > 500:
                return False
            elif rule.startswith("contains:") and rule.split(":")[1] not in result:
                return False
        
        return True
