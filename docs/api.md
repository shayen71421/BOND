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

## Domain Investigation

`POST /api/v1/investigations/domain`

Request:

```json
{
  "domain": "example.com"
}
```

Collects public DNS address records and RDAP domain metadata.

## Email Investigation

`POST /api/v1/investigations/email`

Request:

```json
{
  "email": "analyst@example.com"
}
```

Extracts the address domain and collects the same public domain intelligence.

## IP Investigation

`POST /api/v1/investigations/ip`

Request:

```json
{
  "ip": "8.8.8.8"
}
```

Collects public reverse DNS and RDAP IP metadata.

## List Investigations

`GET /api/v1/investigations?limit=20&offset=0`

Returns saved investigation summaries.

## Get Investigation

`GET /api/v1/investigations/{investigation_id}`

Returns the persisted full investigation response.
