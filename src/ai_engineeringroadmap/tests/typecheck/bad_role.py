from ai_engineeringroadmap.llm_service.client import ChatMessage

msg = ChatMessage(role="robot", content="hi")   # "robot" is not a valid Role → mypy must reject this