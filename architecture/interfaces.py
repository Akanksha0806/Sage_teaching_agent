from abc import ABC, abstractmethod
from typing import Any, Dict


class AgentInterface(ABC):

    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @abstractmethod
    def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        pass

    def validate_input(self, input_data: Dict[str, Any]) -> bool:
        return isinstance(input_data, dict)