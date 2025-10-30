from openai import OpenAI
from config import settings

# access token
access_token = ""

# openai client
client = OpenAI(api_key=settings.OPENAI_API_KEY)

response = client.responses.create(
    model="gpt-4o",
    tools=[
        {
            "type": "mcp",
            "server_label": "mcp",
            "server_url": "",
            "required_approval": "never",
            "headers": {
                "Authorization": f"Bearer {access_token}"
            }
        }
    ],
    input="hello!"
)

