"""
DAG Orchestrator for the formula extraction pipeline
Each node is idempotent and cacheable
"""
import time
import hashlib
from pathlib import Path
from typing import Any, Dict, List, Optional, Callable
from datetime import datetime
import logging

from diskcache import Cache
from app.config import settings

logger = logging.getLogger(__name__)


class DAGNode:
    """Represents a node in the processing DAG"""
    
    def __init__(
        self,
        node_id: str,
        func: Callable,
        dependencies: List[str] = None,
        cacheable: bool = True,
        timeout: Optional[int] = None
    ):
        self.node_id = node_id
        self.func = func
        self.dependencies = dependencies or []
        self.cacheable = cacheable
        self.timeout = timeout
        
    def execute(self, context: Dict[str, Any]) -> Any:
        """Execute the node function"""
        start_time = time.time()
        
        try:
            result = self.func(context)
            elapsed = time.time() - start_time
            
            logger.info(f"Node {self.node_id} completed in {elapsed:.2f}s")
            return result
            
        except Exception as e:
            logger.error(f"Node {self.node_id} failed: {str(e)}")
            raise


class PipelineOrchestrator:
    """Orchestrates the DAG pipeline with caching"""
    
    def __init__(self):
        self.nodes: Dict[str, DAGNode] = {}
        self.cache = Cache(str(settings.cache_dir)) if settings.enable_cache else None
        
    def register_node(
        self,
        node_id: str,
        func: Callable,
        dependencies: List[str] = None,
        cacheable: bool = True,
        timeout: Optional[int] = None
    ):
        """Register a node in the DAG"""
        node = DAGNode(node_id, func, dependencies, cacheable, timeout)
        self.nodes[node_id] = node
        logger.info(f"Registered node: {node_id}")
        
    def _get_cache_key(self, node_id: str, context: Dict[str, Any]) -> str:
        """Generate cache key for a node"""
        # Create a stable hash of relevant context
        cache_data = {
            "node_id": node_id,
            "doc_id": context.get("doc_id"),
            "formula_name": context.get("formula_name"),
            "model_version": "2.0.0"
        }
        
        key_str = str(sorted(cache_data.items()))
        return hashlib.md5(key_str.encode()).hexdigest()
        
    def _check_cache(self, node_id: str, context: Dict[str, Any]) -> Optional[Any]:
        """Check if cached result exists"""
        if not self.cache or not self.nodes[node_id].cacheable:
            return None
            
        cache_key = self._get_cache_key(node_id, context)
        result = self.cache.get(cache_key)
        
        if result is not None:
            logger.info(f"Cache hit for node: {node_id}")
            
        return result
        
    def _store_cache(self, node_id: str, context: Dict[str, Any], result: Any):
        """Store result in cache"""
        if not self.cache or not self.nodes[node_id].cacheable:
            return
            
        cache_key = self._get_cache_key(node_id, context)
        self.cache.set(cache_key, result, expire=settings.cache_ttl)
        logger.info(f"Cached result for node: {node_id}")
        
    def execute_pipeline(self, start_node: str, context: Dict[str, Any]) -> Any:
        """Execute the pipeline starting from a specific node"""
        return self._execute_node(start_node, context, set())
        
    def _execute_node(
        self,
        node_id: str,
        context: Dict[str, Any],
        visited: set
    ) -> Any:
        """Recursively execute a node and its dependencies"""
        
        if node_id in visited:
            logger.warning(f"Cycle detected at node: {node_id}")
            return None
            
        visited.add(node_id)
        
        if node_id not in self.nodes:
            raise ValueError(f"Unknown node: {node_id}")
            
        node = self.nodes[node_id]
        
        # Check cache
        cached_result = self._check_cache(node_id, context)
        if cached_result is not None:
            return cached_result
        
        # Execute dependencies first
        for dep_id in node.dependencies:
            dep_result = self._execute_node(dep_id, context, visited.copy())
            context[f"{dep_id}_result"] = dep_result
        
        # Execute this node
        logger.info(f"Executing node: {node_id}")
        result = node.execute(context)
        
        # Cache result
        self._store_cache(node_id, context, result)
        
        return result
        
    def get_pipeline_status(self, doc_id: str) -> Dict[str, Any]:
        """Get status of pipeline for a document"""
        # Check which nodes have cached results
        status = {}
        
        for node_id in self.nodes:
            context = {"doc_id": doc_id}
            cached = self._check_cache(node_id, context) is not None
            status[node_id] = "cached" if cached else "pending"
            
        return status


# Global orchestrator instance
orchestrator = PipelineOrchestrator()




