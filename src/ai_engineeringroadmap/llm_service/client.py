# this client file contains all the class , and types and methods expected of an llm conversation 
from collections.abc import Sequence
from typing import Literal , TypedDict , Protocol , Self
from dataclasses import dataclass
from pydantic import SecretStr
import os

Role = Literal["system", "user", "assistant"]

# this defines th erschema of how the calls to the llm needs to be
class MessageDict(TypedDict):
    role : Role
    content:str


@dataclass(frozen=True , slots=True)
class ChatMessage():
    content : str
    role : Role

    def to_dict(self) -> MessageDict:
        return MessageDict(role=self.role, content=self.content)


# defining a protocol for llm client integration

class LLMClient(Protocol):
    def complete(self , messages: Sequence[ChatMessage]) -> str: ...

class EchoClient():
    def complete(self , messages:Sequence[ChatMessage]) -> str:
        n = len(messages)
        for i in range(n-1 , -1 , -1):
            curr_message = messages[i]
            if curr_message.role == "user":
                return curr_message.content[::-1]
            
        raise ValueError("no user message")


class HttpLLMClient():

    def __init__(self , base_url:str , api_key:SecretStr , timeout_s : float = 30.0):
        self.base_url = base_url
        self.api_key = api_key
        self.timeout_s = timeout_s


    @classmethod
    def from_env(cls) -> Self:
        """
        this is a methos that allows for the creation of this object of this class form the env file 
        """
        return cls(
            base_url = os.getenv("LLM_BASE_URL" , "http://localhost"),
            api_key=SecretStr(os.getenv("LLM_API_KEY", "test_llmapikey")),
            timeout_s = float(os.getenv("TIME_OUT_SECONDS", "30"))
        )

    # adding the complete method ot make this protocol coimplient 
    def complete(self , messages:Sequence[ChatMessage]) -> str:
        raise NotImplementedError("this method needs to be implemented still ")

    def __repr__(self):
        return (
            f"{type(self).__name__}("
            f"base_url={self.base_url!r}, "
            f"api_key='***', "
            f"timeout_s={self.timeout_s!r})"
        )



def answer(llmClient:LLMClient , question:str , system_prompt:str = "u are a helpfull assistant") -> str:
    """
    this is the function that makes use od the protocol  ,. and is compatible 
    with llm client and anyother client in the future 
    """

    # build the system message , and the user message 
    system_msg = ChatMessage(role="system" , content=system_prompt)
    user_msg = ChatMessage(role="user" , content=question)
    messages = [system_msg , user_msg]
    return llmClient.complete(messages)