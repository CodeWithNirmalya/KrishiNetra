import json; from app.main import app
json.dump(app.openapi(), open("../openapi/openapi.json", "w"), indent=2); print("openapi/openapi.json written")
