"""HTTP adapters for search engines; credentials are read from environment variables."""
import json
import os
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def make_search(config):
    kind = config["type"]
    base = config["url"].rstrip("/")
    parsed = urlsplit(base)
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("Use an HTTP(S) base URL without credentials, query or fragment")
    index = quote(config.get("index", ""), safe="")
    size = int(config.get("size", 10))
    timeout = float(config.get("timeout", 10))
    if size < 1 or timeout <= 0:
        raise ValueError("size and timeout must be positive")
    env = config.get("api_key_env")
    key = os.environ.get(env) if env else None
    if env and not key:
        raise ValueError("Missing environment variable: " + env)
    headers = {"Accept":"application/json","Content-Type":"application/json"}
    opener = build_opener(NoRedirect())
    def search(query):
        if kind == "typesense":
            url = base + "/collections/" + index + "/documents/search?" + urlencode({"q":query,"query_by":config["query_by"],"per_page":size})
            body = None
            if key:
                headers["X-TYPESENSE-API-KEY"] = key
        elif kind == "elasticsearch":
            url = base + "/" + index + "/_search"
            body = {"size":size,"query":{"multi_match":{"query":query,"fields":config.get("fields",["title","description"])}}}
            if key:
                headers["Authorization"] = "ApiKey " + key
        elif kind == "meilisearch":
            url = base + "/indexes/" + index + "/search"
            body = {"q":query,"limit":size}
            if key:
                headers["Authorization"] = "Bearer " + key
        elif kind == "json":
            url = base
            body = {"query":query,"k":size}
            if key:
                headers["Authorization"] = "Bearer " + key
        else:
            raise ValueError("Unsupported adapter: " + kind)
        req = Request(url, data=json.dumps(body).encode() if body is not None else None, headers=headers)
        with opener.open(req, timeout=timeout) as response:
            data = json.loads(response.read(10_000_001))
        if kind == "typesense":
            ids = [hit["document"]["id"] for hit in data["hits"]]
        elif kind == "elasticsearch":
            ids = [hit["_id"] for hit in data["hits"]["hits"]]
        elif kind == "meilisearch":
            ids = [hit[config.get("id_field","id")] for hit in data["hits"]]
        else:
            ids = data["ids"]
        if not isinstance(ids,list) or any(not isinstance(i,(str,int)) for i in ids):
            raise ValueError("Expected a list of document IDs")
        return [str(i) for i in ids]
    if kind not in ("typesense","elasticsearch","meilisearch","json"):
        raise ValueError("Unsupported adapter: " + kind)
    return search
