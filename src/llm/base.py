from abc import ABC, abstractmethod
from typing import Any, AsyncIterator, Dict, Optional


class LLMProvider(ABC):
    """
    Interfaz común para todos los proveedores LLM.

    Regla fundamental: la UI y el orquestador dependen de esta interfaz,
    nunca de implementaciones concretas.
    """

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Genera una respuesta completa."""
        pass

    async def stream(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> AsyncIterator[str]:
        """
        Streaming de tokens.
        Si el proveedor no soporta streaming, retorna la respuesta completa
        como un único chunk.
        """
        response = await self.generate(prompt, context, options)
        yield response
