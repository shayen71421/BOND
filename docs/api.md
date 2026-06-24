# API Documentation

FastAPI publishes OpenAPI documentation at:

- `/docs`
- `/openapi.json`

## Health

`GET /health`

## Username Investigation

`POST /api/v1/investigations/username`

Request:

```json
{
  "username": "john_doe"
}
```

Response includes:

- `entities`
- `evidence`
- `relationships`
- `timeline`
- `graph`
- `reasoning`
- `report`
