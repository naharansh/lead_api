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
| `description` | string | No | `null` | Lead description/notes. URL query parameters are appended automatically (see below) |
| `tags` | array/string | No | `["yuvmedia"]` | Tags for the lead |
| `source` | string | No | `"Search engine"` | UTM source |
| `medium` | string | No | `"Website"` | UTM medium |
| `campaign` | string | No | `"Welcome Flow"` | UTM campaign |
| `referred` | string | No | `null` | Referred by person name |
| `team_name` | string | No | `null` | Sales Team name (alias: `sales_team`). Left blank/null if it does not exist |
| `team_id` | integer | No | `null` | Sales Team ID. Only used when `team_name` is not provided. Left blank/null if it does not exist |

If neither `team_name` nor `team_id` is provided, or if the specified team is not found, the Sales Team remains unset (`null`/blank).

`team_name` takes precedence over `team_id`.

## URL Query Parameters

**All** query-string parameters sent on the request URL are captured and appended to the lead's `description`/notes field, not just UTM parameters. They do not change the `source`, `medium`, or `campaign` fields; keep sending those in the JSON body.

Common examples include:

| Parameter | Description |
|---|---|
| `utm_source` | Traffic source (for example `google`) |
| `utm_medium` | Traffic medium (for example `cpc`) |
| `utm_campaign` | Campaign name |
| `utm_term` | Paid keyword |
| `utm_content` | Ad or content variant |
| `gclid` | Google Ads click ID |
| `fbclid` | Meta/Facebook click ID |
| `campaignid` | Google Ads campaign ID |

Any other parameter name is stored too. Parameters are kept in the order they appear in the URL, repeated keys are joined with commas, and empty values are ignored. Each value is trimmed, limited to 500 characters, and HTML-escaped; at most 50 parameters are stored. When no URL parameters are sent, `description` is left exactly as provided in the JSON body.

The parameters are appended to the description in this format:

```
<original description>

URL Parameters
utm_source: google
utm_medium: cpc
gclid: CjwKCAiAquDXBhApEiwAoyNqBNMs
```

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

## Example Request with URL Parameters

**POST** `/api/create_lead?utm_source=google&utm_medium=cpc&campaignid=12345&gclid=abc123`

```json
{
  "name": "John Doe - Spring Sale",
  "email_from": "john@example.com",
  "description": "Interested in web development services."
}
```

The resulting lead `description` is:

```html
Interested in web development services.<br/><br/>
<b>URL Parameters</b><br/>
utm_source: google<br/>
utm_medium: cpc<br/>
campaignid: 12345<br/>
gclid: abc123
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
curl -X POST "http://localhost:8069/api/create_lead?utm_source=google&utm_medium=cpc&utm_campaign=spring_sale&gclid=abc123" \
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
