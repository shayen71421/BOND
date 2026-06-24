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

## List Investigations

`GET /api/v1/investigations?limit=20&offset=0`

Returns saved investigation summaries.

## Get Investigation

`GET /api/v1/investigations/{investigation_id}`

Returns the persisted full investigation response.
