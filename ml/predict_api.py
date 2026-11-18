"""Local HTTP starter. Never fabricates model predictions."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from ml.contract import validate


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, body):
        encoded = json.dumps(body, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def error(self, status, code, message):
        self.respond(status, {"error": {"code": code, "message": message}})

    def do_GET(self):
        if self.path == "/health":
            self.respond(200, {"status": "scaffold", "model_ready": False})
        else:
            self.error(404, "NOT_FOUND", "Unknown endpoint")

    def do_POST(self):
        if self.path != "/predict":
            return self.error(404, "NOT_FOUND", "Unknown endpoint")
        if self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
            return self.error(415, "UNSUPPORTED_MEDIA_TYPE", "Use application/json")
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self.error(400, "INVALID_JSON", "Invalid Content-Length")
        if length < 0 or length > 16384:
            return self.error(413, "PAYLOAD_TOO_LARGE", "Maximum payload is 16 KiB")
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeError):
            return self.error(400, "INVALID_JSON", "Malformed JSON")
        try:
            validate(payload)
        except ValueError as exc:
            return self.error(422, "INVALID_INPUT", str(exc))
        self.error(503, "MODEL_NOT_READY", "No trained model is integrated.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    server = HTTPServer(("127.0.0.1", args.port), Handler)
    print("Local scaffold listening on", server.server_address, flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
