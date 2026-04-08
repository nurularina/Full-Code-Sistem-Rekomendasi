from groq import Groq
import os

class GroqClient:

    def __init__(self):
        self.client = Groq(
            api_key=os.getenv("GROQ_API_KEY")
        )

    def generate(self, prompt):

        response = self.client.chat.completions.create(
            messages=[
                {"role": "user", "content": prompt[:2000]}
            ],
            model="llama-3.1-8b-instant",
            max_tokens=500
        )

        return response.choices[0].message.content