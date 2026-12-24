import io
import json


class Client:
    def __init__(self, app, token=None):
        self.app = app
        self.token = token

    def request(self, method, path, data=None, body=b"", query="", headers=None):
        if data is not None:
            body = json.dumps(data).encode()
        environ = {
            "REQUEST_METHOD": method,
            "PATH_INFO": path,
            "QUERY_STRING": query,
            "CONTENT_LENGTH": str(len(body)),
            "wsgi.input": io.BytesIO(body),
        }
        if self.token:
            environ["HTTP_AUTHORIZATION"] = f"Bearer {self.token}"
        environ.update(headers or {})
        captured = {}

        def start_response(status, response_headers):
            captured["status"] = int(status.split()[0])
            captured["headers"] = dict(response_headers)

        content = b"".join(self.app(environ, start_response))
        return captured["status"], captured["headers"], content
