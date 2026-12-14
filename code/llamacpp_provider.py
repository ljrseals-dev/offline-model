"""ModelProvider port adapter for llama.cpp's OpenAI-compatible server."""
import json, urllib.request, urllib.error, socket


class ProviderError(Exception):
    def __init__(self, kind: str, evidence: str = ""):
        super().__init__(kind); self.kind, self.evidence = kind, evidence


class LlamaCppProvider:
    def __init__(self, base_url: str = "http://127.0.0.1:8080/v1", timeout: float = 180.0, opener=None):
        self.base_url, self.timeout = base_url, timeout
        self.open = opener or urllib.request.urlopen

    def complete(self, prompt: str, decision) -> tuple[str, int]:
        body = json.dumps({"model": "local", "messages": [{"role": "user", "content": prompt}],
                           "max_tokens": decision.max_tokens, "temperature": decision.temperature,
                           "top_p": decision.top_p}).encode()
        req = urllib.request.Request(f"{self.base_url}/chat/completions", body,
                                     {"Content-Type": "application/json"})
        try:
            with self.open(req, timeout=self.timeout) as r:
                data = json.load(r)
            return data["choices"][0]["message"]["content"], data["usage"]["completion_tokens"]
        except (socket.timeout, TimeoutError) as e:
            raise ProviderError("timeout", str(e))
        except urllib.error.HTTPError as e:
            raise ProviderError("http_error", f"HTTP {e.code}")
        except (urllib.error.URLError, ConnectionError) as e:
            raise ProviderError("connection", str(e))
        except (KeyError, ValueError) as e:
            raise ProviderError("bad_response", str(e))
