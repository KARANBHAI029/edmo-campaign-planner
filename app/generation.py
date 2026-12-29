"""Optional network generator. Offline templates are the default."""
import json
import os
import urllib.request
from .domain import TemplateGenerator

class LLMGenerator:
    def generate(self, brief, channels, revision=0):
        key = os.environ.get("LLM_API_KEY")
        if not key:
            raise ValueError("LLM_API_KEY is required for the LLM provider.")
        base = TemplateGenerator().generate(brief, channels, revision)
        prompt = ("Rewrite only the content values in this JSON for a fictional university event. "
                  "Return a JSON object with an assets array of the same length and order. "
                  "Preserve all keys, kinds, channels, consent boolean and fields array. "
                  "Google headlines max 30 and descriptions max 90 characters. "
                  "Never promise admission or outcomes. JSON: " + json.dumps(base))
        payload = json.dumps({"model": os.getenv("LLM_MODEL", "gpt-4o-mini"),
                              "messages": [{"role": "user", "content": prompt}],
                              "response_format": {"type": "json_object"}}).encode()
        req = urllib.request.Request(os.getenv("LLM_URL", "https://api.openai.com/v1/chat/completions"),
             data=payload, headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=35) as response:
                result = json.load(response)
            generated = json.loads(result["choices"][0]["message"]["content"])["assets"]
            if len(generated) != len(base):
                raise ValueError("Unexpected asset count.")
            for original, replacement in zip(base, generated):
                if original["kind"] != replacement["kind"] or original["channel"] != replacement["channel"]:
                    raise ValueError("Unexpected asset identity.")
                original["content"] = replacement["content"]
            return base
        except (OSError, KeyError, TypeError, ValueError) as exc:
            raise ValueError("The LLM provider could not generate valid assets. Try the template provider.") from exc

def generator():
    return LLMGenerator() if os.getenv("GENERATOR", "template") == "llm" else TemplateGenerator()
