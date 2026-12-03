# GreenTech Analytics climate API

The same Python processing module runs behind AWS Lambda and Azure Functions. It returns a live OpenWeatherMap city temperature alongside annual country-level temperature and CO₂ summaries for India.

## Live deployments

| Platform | Region | HTTPS endpoint |
| --- | --- | --- |
| AWS Lambda and API Gateway HTTP API | Sydney (`ap-southeast-2`) | [AWS climate API](https://uu6b3dwhd9.execute-api.ap-southeast-2.amazonaws.com/climate-summary) |
| Azure Functions Flex Consumption | East Asia | [Azure climate API](https://greentech-climate-mohammad-g2fydma5hxf4gcgn.eastasia-01.azurewebsites.net/climate-summary) |

Both endpoints require an access token from the project's Microsoft Entra tenant. Anonymous requests return HTTP 401. To reproduce the OAuth test on these deployments, use an account in that tenant authorized to sign in to the desktop Test Client. Obtain the application and tenant IDs from the project owner.

## Architecture

```mermaid
flowchart LR
    Client[Client]
    Gateway[AWS API Gateway JWT authorizer]
    Auth[Azure App Service Authentication]
    Lambda[AWS Lambda]
    Function[Azure Functions]
    AWSData[(Historical CSV copy)]
    AzureData[(Historical CSV copy)]
    Weather[OpenWeatherMap API]
    Client -->|HTTPS and OAuth access token| Gateway
    Client -->|HTTPS and OAuth access token| Auth
    Gateway --> Lambda
    Auth --> Function
    Lambda --> AWSData
    Function --> AzureData
    Lambda -->|HTTPS| Weather
    Function -->|HTTPS| Weather
```

## Prepare the historical data

The supplied `history.csv` was derived from `climate_change_dataset.csv` in the supplied Kaggle `archive.zip`. It uses `Country`, `Year`, `Avg Temperature (°C)`, and `CO2 Emissions (Tons/Capita)`. The source contains 70 India records across 23 years from 2000 through 2023, with no India record for 2010. The preparation script averages temperature and CO₂ within each year and records the source row count. The API gives each represented year equal weight when calculating the overall summary and returns the annual country-level data alongside the live city reading.

To regenerate the historical subset from the supplied archive:

```powershell
python .\prepare_history.py path\to\archive.zip --output history.csv
```

The archive contains the CSV only. The original Kaggle listing and license could not be verified from it. Confirm redistribution terms before making the derived CSV publicly available.

## Deploy

- **AWS** — Zip `climate.py`, `lambda_function.py`, and `history.csv` at the archive root. Create a Python Lambda with handler `lambda_function.lambda_handler`, configure the weather key in `OPENWEATHER_API_KEY`, and set a timeout greater than the five-second upstream timeout. Connect an API Gateway HTTP API route `GET /climate-summary` with Lambda proxy payload format 2.0. Configure its JWT authorizer with your OAuth provider's issuer, audience, and an access scope. Attach it to the GET route. [Lambda proxy format](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-develop-integrations-lambda.html) · [JWT authorizer](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html)
- **Azure** — Publish a Python Functions app containing `function_app.py`, `climate.py`, `history.csv`, `host.json`, and `requirements.txt`. Configure `OPENWEATHER_API_KEY` in app settings. The HTTP trigger delegates authentication to the hosting layer. Enable Authentication, require authentication, set unauthenticated requests to return 401, and configure the token issuer and allowed audience. Enable HTTPS Only. [Python Functions guide](https://learn.microsoft.com/en-us/azure/azure-functions/functions-reference-python) · [App Service authentication](https://learn.microsoft.com/en-us/azure/app-service/overview-authentication-authorization)
- **Entra ID** — Register a single-tenant API, expose the delegated `climate.read` scope under `api://<API-APP-ID>`, and set `api.requestedAccessTokenVersion` to 2. Register a separate mobile/desktop Test Client with `http://localhost` as its redirect and add delegated `climate.read` permission. Configure both hosting layers with the tenant's v2 issuer and the API app ID as audience. Require the scope on the AWS route. On Azure, allow the Test Client as a specific client application and require authentication with HTTP 401 for anonymous requests.

## API reference

`GET /climate-summary?city=Nagpur%2CIN` accepts a city and two-letter country code. The packaged historical data covers India. Pass the Entra access token in the HTTP `Authorization: Bearer <token>` header. The application sends its separate weather API key to the OpenWeatherMap `GET /data/2.5/weather` endpoint over HTTPS, using metric units. [OpenWeatherMap Current Weather API](https://openweathermap.org/current)

Success returns JSON with the city, observation timestamp in UTC, live temperature in Celsius, historical country code and granularity, mean annual temperature in Celsius, mean annual CO₂ in tons per capita, the earliest and latest historical years, and counts of represented years and original records. Application errors return an `error` field. A 400 indicates missing or invalid input, 404 a country outside the packaged dataset, 502 an upstream error, and 503 unavailable configuration or historical data. Authentication failures come from the provider gateway.

## Compare the deployments

Install the desktop sign-in library and use the same PC and location for the four runs:

```powershell
python -m pip install msal
python .\test-climate-oauth.py
python .\compare-climate.py
```

The OAuth test expects 401 without a token and 200 with a valid token on each endpoint. The comparison uses 20 requests per provider per round from the same Windows client, with one worker and then five. It reports median and p95 for successful responses. The measurements include network and OpenWeatherMap latency.

| Provider | Requests | Client workers | Median (ms) | p95 (ms) | Failures |
| --- | ---: | ---: | ---: | ---: | ---: |
| AWS Sydney | 20 | 1 | 1513.59 | 1781.37 | 0 |
| Azure East Asia | 20 | 1 | 734.28 | 4374.96 | 0 |
| AWS Sydney | 20 | 5 | 1440.09 | 2252.36 | 0 |
| Azure East Asia | 20 | 5 | 558.53 | 742.83 | 0 |

The [measured CSV](evidence/performance.csv) covers 3 December 2026, 10:26:02–10:28:22 UTC. Client-side concurrency demonstrates request handling at the tested load. Provider metrics are needed to establish instance scale-out.
