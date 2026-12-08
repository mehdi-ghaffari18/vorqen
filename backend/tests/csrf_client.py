from flask.testing import FlaskClient


class CsrfTestClient(FlaskClient):
    def open(self, *args, **kwargs):
        method = kwargs.get("method", "GET")
        if method not in ("GET", "HEAD", "OPTIONS"):
            token = self.get("/api/auth/csrf").get_json()["csrf_token"]
            headers = dict(kwargs.get("headers") or {})
            headers.setdefault("X-CSRF-Token", token)
            kwargs["headers"] = headers
        return super().open(*args, **kwargs)
