"""Check the identity, HTTP status and readiness contract of a local release."""
import http.client
import json
import ssl


def reject_constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


def inspect_release(host, port, path, expected_release, context):
    connection = http.client.HTTPSConnection(host, port, timeout=5, context=context)
    status = None
    try:
        connection.request("GET", path)
        response = connection.getresponse()
        status = response.status
        if status != 200:
            return "http", status
        body = response.read()
        if response.headers.get_content_type() != "application/json":
            return "contract", status
        try:
            payload = json.loads(body.decode("utf-8"), parse_constant=reject_constant)
        except ValueError:
            return "contract", status
        if isinstance(payload, dict) and payload.get("state") == "ready" and payload.get("release") == expected_release:
            return "ready", status
        return "contract", status
    except ssl.SSLCertVerificationError:
        return "identity", status
    except http.client.IncompleteRead:
        return "incomplete", status
    except ConnectionRefusedError:
        return "refused", status
    finally:
        connection.close()
