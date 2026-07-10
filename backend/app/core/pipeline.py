from app.rag.generator import Generator
from app.classifier.model import Classifier

class TicketProcessingPipeline():
    def __init__(self):
        self.__classifier = Classifier()
        self.__generator = Generator()

    async def run_pipeline(self, query: str, use_category_filter: bool = True) -> str:
        response, _ = await self.run_pipeline_eval(query, use_category_filter)
        return response

    async def run_pipeline_eval(self, query: str, use_category_filter: bool = True) -> tuple[str, str | None]:
        if use_category_filter:
            text_cat = await self.__classifier.classify(query)
        else:
            text_cat = None
        response = await self.__generator.generate(query, text_cat, use_category_filter)

        return response, text_cat