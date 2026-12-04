"""Servidor MCP falso (solo stdlib) para probar el espía y la traza sin el SDK."""
import json
import sys

HERR = [{"name": "t1", "description": "Herramienta de prueba que devuelve un eco.",
         "inputSchema": {"type": "object", "properties": {"x": {"type": "string", "maxLength": 10}}}}]
for linea in sys.stdin:
    if not linea.strip():
        continue
    m = json.loads(linea)
    if "id" not in m:
        continue
    metodo = m["method"]
    if metodo == "server/discover":
        res = {"supportedVersions": ["2026-07-28"], "resultType": "complete"}
    elif metodo == "tools/list":
        res = {"tools": HERR, "resultType": "complete"}
    elif metodo == "tools/call" and m["params"]["arguments"].get("x") == "mal":
        res = {"content": [{"type": "text", "text": "x inválido"}], "isError": True, "resultType": "complete"}
    elif metodo == "tools/call":
        res = {"content": [{"type": "text", "text": "ok"}], "isError": False, "resultType": "complete"}
    else:
        print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "error": {"code": -32601, "message": "no existe"}}), flush=True)
        continue
    print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": res}), flush=True)
