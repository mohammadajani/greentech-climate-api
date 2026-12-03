# GreenTech Analytics climate API

The same Python processing module runs behind AWS Lambda and Azure Functions. It returns a live OpenWeatherMap city temperature alongside annual country-level temperature and CO₂ summaries for India.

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

The supplied `history.csv` was derived from `climate_change_dataset.csv` in the provided Kaggle archive. It uses `Country`, `Year`, `Avg Temperature (°C)`, and `CO2 Emissions (Tons/Capita)`. The source contains 70 India records across 23 years from 2000 through 2023, with no India record for 2010. For each year, take the arithmetic mean of the temperature rows and the CO₂ rows and record the source row count. To summarize across years, the API gives each available year equal weight. The source has country and year fields, so the API reports its country-level metrics alongside the live city reading. Add the original Kaggle URL and license when you have them.

## Deploy

- **AWS** — Zip `climate.py`, `lambda_function.py`, and `history.csv` at the archive root. Create a Python Lambda with handler `lambda_function.lambda_handler`, configure the weather key in `OPENWEATHER_API_KEY`, and set a timeout greater than the five-second upstream timeout. Connect an API Gateway HTTP API route `GET /climate-summary` with Lambda proxy payload format 2.0. Configure its JWT authorizer with your OAuth provider's issuer, audience, and an access scope. Attach it to the GET route. [Lambda proxy format](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-develop-integrations-lambda.html) · [JWT authorizer](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html)
- **Azure** — Publish a Python Functions app containing `function_app.py`, `climate.py`, `history.csv`, `host.json`, and `requirements.txt`. Configure `OPENWEATHER_API_KEY` in app settings. The HTTP trigger delegates authentication to the hosting layer. Enable Authentication, require authentication, set unauthenticated requests to return 401, and configure the token issuer and allowed audience. Enable HTTPS Only. [Python Functions guide](https://learn.microsoft.com/en-us/azure/azure-functions/functions-reference-python) · [App Service authentication](https://learn.microsoft.com/en-us/azure/app-service/overview-authentication-authorization)
- Before collecting evidence, verify that each endpoint rejects an anonymous request and accepts an authorized OAuth access token for that deployment.

## API reference

`GET /climate-summary?city=Delhi%2CIN` accepts a supported location and requires an OAuth bearer access token at the platform edge. The application sends its separate weather API key to OpenWeatherMap over HTTPS. [OpenWeatherMap Current Weather API](https://openweathermap.org/current)

Success returns JSON with the city, observation timestamp in UTC, live temperature in Celsius, historical country code and granularity, mean annual temperature in Celsius, mean annual CO₂ in tons per capita, the earliest and latest historical years, and counts of represented years and original records. Application errors return an `error` field. A 400 indicates missing or invalid input, 404 a country outside the packaged dataset, 502 an upstream error, and 503 unavailable configuration or historical data. Authentication failures come from the provider gateway.

## Compare the deployments

Set `CLIMATE_ACCESS_TOKEN` for the chosen endpoint and run:

```text
python benchmark.py "https://YOUR-ENDPOINT/climate-summary" "Delhi,IN" --requests 20 --workers 1
python benchmark.py "https://YOUR-ENDPOINT/climate-summary" "Delhi,IN" --requests 20 --workers 5
```

Repeat with the other deployment from the same machine. Keep region, runtime, data, and observation window as comparable as possible. Record runtime, plan, region, memory, time window, and any weather API throttling. The script reports median and p95 for successful requests and counts failures separately. Collect provider-side invocation and scaling metrics because client timings alone cannot establish elasticity.

| Provider | Requests | Client workers | Median (ms) | p95 (ms) | Failures | Scaling evidence |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| AWS | 20 | 1 | Pending | Pending | Pending | Pending |
| AWS | 20 | 5 | Pending | Pending | Pending | Pending |
| Azure | 20 | 1 | Pending | Pending | Pending | Pending |
| Azure | 20 | 5 | Pending | Pending | Pending | Pending |

For the report, diagram the client, two HTTPS/OAuth entry points, both functions, the shared CSV design, and the OpenWeatherMap API. Explain the five NIST characteristics using examples from the deployment. Capture each live invocation and scaling chart. Compare estimated cost for the same request volume and runtime assumptions, and document the effort required to deploy each platform. Add both endpoint URLs and the GitHub URL after publication. Keep tokens, weather keys, and other credentials out of the repository and screenshots.
