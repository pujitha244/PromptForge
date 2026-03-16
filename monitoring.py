
import time
import psutil
import json
from typing import Dict, List
from dataclasses import dataclass, asdict
from datetime import datetime
import logging
from config import Config

@dataclass
class ExecutionMetrics:
    workflow_id: str
    node_id: str
    execution_time: float
    memory_usage: float
    cpu_usage: float
    input_tokens: int
    output_tokens: int
    model_used: str
    timestamp: datetime
    success: bool
    error_message: str = ""

class PerformanceMonitor:
    def __init__(self):
        self.metrics: List[ExecutionMetrics] = []
        self.active_executions: Dict[str, float] = {}
        
    def start_execution(self, workflow_id: str, node_id: str):
        """Start monitoring an execution"""
        key = f"{workflow_id}:{node_id}"
        self.active_executions[key] = time.time()
    
    def end_execution(self, workflow_id: str, node_id: str, success: bool = True,
                     error_message: str = "", model_used: str = None,
                     input_tokens: int = 0, output_tokens: int = 0):
        # Use provided model or fall back to Config default
        model_to_use = model_used or Config.OPENAI_DEFAULT_MODEL
        """End monitoring and record metrics"""
        key = f"{workflow_id}:{node_id}"
        
        if key in self.active_executions:
            execution_time = time.time() - self.active_executions[key]
            del self.active_executions[key]
            
            # Get system metrics
            process = psutil.Process()
            memory_usage = process.memory_info().rss / 1024 / 1024  # MB
            cpu_usage = process.cpu_percent()
            
            metric = ExecutionMetrics(
                workflow_id=workflow_id,
                node_id=node_id,
                execution_time=execution_time,
                memory_usage=memory_usage,
                cpu_usage=cpu_usage,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                model_used=model_to_use,
                timestamp=datetime.now(),
                success=success,
                error_message=error_message
            )
            
            self.metrics.append(metric)
            
            # Log performance
            if not success:
                logging.error(f"Execution failed: {workflow_id}:{node_id} - {error_message}")
            else:
                logging.info(f"Execution completed: {workflow_id}:{node_id} in {execution_time:.2f}s")
    
    def get_metrics_summary(self, workflow_id: str = None) -> Dict:
        """Get performance metrics summary"""
        filtered_metrics = self.metrics
        if workflow_id:
            filtered_metrics = [m for m in self.metrics if m.workflow_id == workflow_id]
        
        if not filtered_metrics:
            return {}
        
        execution_times = [m.execution_time for m in filtered_metrics]
        memory_usage = [m.memory_usage for m in filtered_metrics]
        success_rate = sum(1 for m in filtered_metrics if m.success) / len(filtered_metrics)
        
        return {
            'total_executions': len(filtered_metrics),
            'success_rate': success_rate,
            'avg_execution_time': sum(execution_times) / len(execution_times),
            'max_execution_time': max(execution_times),
            'min_execution_time': min(execution_times),
            'avg_memory_usage': sum(memory_usage) / len(memory_usage),
            'total_input_tokens': sum(m.input_tokens for m in filtered_metrics),
            'total_output_tokens': sum(m.output_tokens for m in filtered_metrics),
            'model_distribution': self._get_model_distribution(filtered_metrics)
        }
    
    def _get_model_distribution(self, metrics: List[ExecutionMetrics]) -> Dict[str, int]:
        """Get distribution of models used"""
        distribution = {}
        for metric in metrics:
            distribution[metric.model_used] = distribution.get(metric.model_used, 0) + 1
        return distribution
    
    def export_metrics(self, filename: str = None):
        """Export metrics to JSON file"""
        # Use provided filename or generate one in Config.LOGS_DIR
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{Config.LOGS_DIR}/metrics_{timestamp}.json"
        
        # Ensure directory exists
        import os
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        
        with open(filename, 'w') as f:
            json.dump([asdict(m) for m in self.metrics], f, default=str, indent=2)
