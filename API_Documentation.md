# Lead API Documentation

## Endpoint

**POST** `/api/create_lead`

## Authentication

Requires a Bearer token in the `Authorization` header:

```
Authorization: Bearer <your_api_token>
```

## Request Body (JSON)

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `name` | string | **Yes** | — | Lead/opportunity name |
| `email_from` | string | **Yes** | — | Contact email address |
| `contact_name` | string | No | `null` | Contact person name |
| `phone` | string | No | `null` | Phone number |
| `website` | string | No | `null` | Website URL |
| `description` | string | No | `null` | Lead description/notes |
| `tags` | array/string | No | `["yuvmedia"]` | Tags for the lead |
| `source` | string | No | `"Search engine"` | UTM source |
| `medium` | string | No | `"Website"` | UTM medium |
| `campaign` | string | No | `"Welcome Flow"` | UTM campaign |
| `referred` | string | No | `null` | Referred by person name |
| `team_name` | string | No | `null` | Sales Team name (alias: `sales_team`). Left blank/null if it does not exist |
| `team_id` | integer | No | `null` | Sales Team ID. Only used when `team_name` is not provided. Left blank/null if it does not exist |

If neither `team_name` nor `team_id` is provided, or if the specified team is not found, the Sales Team remains unset (`null`/blank).

`team_name` takes precedence over `team_id`.

## Example Request

```json
{
  "name": "John Doe - Website Inquiry",
  "email_from": "john@example.com",
  "contact_name": "John Doe",
  "phone": "+1234567890",
  "website": "https://example.com",
  "description": "Interested in web development services.",
  "tags": ["website", "inquiry"],
  "source": "Google Ads",
  "medium": "Website",
  "campaign": "Welcome Flow",
  "referred": "Jane Smith",
  "team_name": "Yuvmedia Sales"
}
```

## Example Minimal Request

```json
{
  "name": "John Doe - Website Inquiry",
  "email_from": "john@example.com"
}
```

## Responses

### 200 - Success

```json
{
  "status": 200,
  "message": "Lead created successfully",
  "data": {
    "lead_id": 123,
    "campaign_id": 1,
    "referred": "Jane Smith",
    "campaign_name": "Welcome Flow",
    "team_id": 5,
    "team_name": "Yuvmedia Sales"
  }
}
```

`team_id` / `team_name` are only present when a Sales Team was supplied.

### 400 - Bad Request

```json
{
  "status": 400,
  "message": "Lead name is required"
}
```

### 401 - Unauthorized

```json
{
  "status": 401,
  "message": "Unauthorized"
}
```

### 500 - Server Error

```json
{
  "status": 500,
  "message": "Error creating lead",
  "error": "Error details"
}
```

## Example cURL

```bash
curl -X POST http://localhost:8069/api/create_lead \
  -H "Authorization: Bearer YOUR_API_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "John Doe - Website Inquiry",
    "email_from": "john@example.com",
    "contact_name": "John Doe",
    "phone": "+1234567890",
    "website": "https://example.com",
    "description": "Interested in web development services.",
    "tags": ["website", "inquiry"],
    "source": "Google Ads",
    "medium": "Website",
    "campaign": "Welcome Flow",
    "referred": "Jane Smith",
    "team_name": "Yuvmedia Sales"
  }'
```
