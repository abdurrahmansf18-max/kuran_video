from fastapi import APIRouter, HTTPException
from g4f.client import Client
from pydantic import BaseModel

router = APIRouter()


class ChatRequest(BaseModel):
    system_prompt: str
    user_message: str


@router.post("/chat")
def chat_completion(request: ChatRequest):
    try:
        client = Client()
        response = client.chat.completions.create(
            model="gpt-4o",  # g4f routes to an available free provider supporting this
            messages=[
                {"role": "system", "content": request.system_prompt},
                {"role": "user", "content": request.user_message},
            ],
        )

        return {"result": response.choices[0].message.content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
