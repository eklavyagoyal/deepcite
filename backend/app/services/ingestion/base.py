from abc import ABC, abstractmethod

from app.services.ingestion.models import NormalizedDocument


class BaseSourceParser(ABC):
    @abstractmethod
    def parse(self, location: str) -> NormalizedDocument:
        raise NotImplementedError

