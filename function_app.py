import json

import azure.functions as func

from climate import summarize


app = func.FunctionApp()


@app.route(route="climate-summary", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
def climate_summary(request: func.HttpRequest) -> func.HttpResponse:
    status, result = summarize(request.params.get("city"))
    return func.HttpResponse(json.dumps(result), status_code=status, mimetype="application/json")
