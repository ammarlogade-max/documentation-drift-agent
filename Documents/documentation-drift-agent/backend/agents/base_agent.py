from abc import ABC, abstractmethod
from typing import Dict, Any
import json
import logging

logger = logging.getLogger(__name__)

class BaseAgent(ABC):
    """Base class for all agents"""
    
    def __init__(self, name: str, model: str = "gpt-4o"):
        self.name = name
        self.model = model
    
    @abstractmethod
    async def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Execute agent logic. Must be implemented by subclasses."""
        pass
    
    def log(self, level: str, message: str):
        """Log agent activity"""
        log_message = f"[{self.name}] {message}"
        if level == "info":
            logger.info(log_message)
        elif level == "warning":
            logger.warning(log_message)
        elif level == "error":
            logger.error(log_message)
