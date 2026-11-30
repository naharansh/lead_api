# Lead API Documentation

## Endpoint

**POST** `/api/create_lead`

## Authentication

Requires a Bearer token in the `Authorization` header:

```
Authorization: Bearer <your_api_token>
```

## Request Body (JSON)

**POST** `/api/create_lead` accepts a JSON body. Only the fields marked **Required** below are mandatory — `name` and `email_from`. Every other field is **Optional**; when omitted, the API uses the default value shown in the table or leaves the field empty.

### Required Fields (must be provided)

| Parameter | Type | Required | Description |
|---|---|---|---|
| `name` | string | **Yes** | Lead/opportunity name. Returns `400 Lead name is required` when missing/empty. |
| `email_from` | string | **Yes** | Contact email address. Returns `400 Email is required` when missing/empty. |

### Optional Fields (may be omitted; defaults applied)

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `contact_name` | string | No | `null` | Contact person name |
| `phone` | string | No | `null` | Phone number |
| `website` | string | No | `null` | Website URL |
| `description` | string | No | `null` | Lead description/notes. URL query parameters are appended automatically (see below) |
| `tags` | array/string | No | `["yuvmedia"]` | Tags for the lead. A single string is accepted (treated as a single tag); missing/empty tags fall back to `["yuvmedia"]` |
| `source` | string | No | `"Search engine"` | UTM source. Searched by name; created automatically if not found |
| `medium` | string | No | `"Website"` | UTM medium. Searched by name; created automatically if not found |
| `campaign` | string | No | `"Welcome Flow"` | UTM campaign. Searched by name; created automatically if not found |
| `referred` | string | No | `null` | Referred by person name |
| `url` | string | No | `null` | Landing/source or Google Ads callback URL (e.g. `https://testerp.yuvmedia.com/api/create_lead?gad_source=1&...&gclid=...`). Also accepts `URL`. Stored only when the CRM lead model has a `url` field |
| `team_name` | string | No | `null` | Sales Team name (alias: `sales_team`). Left blank/null if it does not exist |
| `team_id` | integer | No | `null` | Sales Team ID. Only used when `team_name` is not provided. Left blank/null if it does not exist |
| `x_gclid` / `gclid` | string | No | `null` | Google Ads click ID. May be passed in the JSON body or as a URL query parameter |
| `x_gbraid` / `gbraid` | string | No | `null` | Google Ads `gbraid` ID. May be passed in the JSON body or as a URL query parameter |
| `x_wbraid` / `wbraid` | string | No | `null` | Google Ads `wbraid` ID. May be passed in the JSON body or as a URL query parameter |

### Required vs Optional at a glance

- **Required (2):** `name`, `email_from`
- **Optional (15):** `contact_name`, `phone`, `website`, `description`, `tags`, `source`, `medium`, `campaign`, `referred`, `url`, `team_name`, `team_id`, `x_gclid` / `gclid`, `x_gbraid` / `gbraid`, `x_wbraid` / `wbraid`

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
| `gbraid` | Google Ads `gbraid` ID |
| `wbraid` | Google Ads `wbraid` ID |
| `gad_source` | Google Ads source identifier (for example `1`) |
| `gad_campaignid` | Google Ads campaign ID |
| `fbclid` | Meta/Facebook click ID |
| `campaignid` | Google Ads campaign ID |

Any other parameter name is stored too. Parameters are kept in the order they appear in the URL, repeated keys are joined with commas, and empty values are ignored. Each value is trimmed, limited to 500 characters, and HTML-escaped; at most 50 parameters are stored. When no URL parameters are sent, `description` is left exactly as provided in the JSON body.

Note: `gclid`, `gbraid` and `wbraid` (or their `x_`-prefixed variants) are handled specially. When present on the actual request URL they are appended to `description` like any other parameter **and** stored on the lead's dedicated click-ID fields; when present in the JSON body they are stored on the click-ID fields only. Either way they are returned in the response (`null` when not provided).

The parameters are appended to the description in this format:

```
<original description>

URL Parameters
utm_source: google
utm_medium: cpc
gclid: CjwKCAiAquDXBhApEiwAoyNqBNMs
```

## Example Request

The following is the full payload with all supported fields. `name` and `email_from` are **required**; every other field is **optional**.

```json
{
    "name": "Ansh nahar - Website Inquisry",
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
    "url": "https://testerp.yuvmedia.com/api/create_lead?gad_source=1&gad_campaignid=22969871276&gbraid=0AAAAAqw8bzppoMMRLRHXaD-QmXMqk92bc&gclid=Cj0KCQiAzeXXBhCGARIsADO5-zH76pyqYQXoEM7yozAf0Z8EnosZgJHhXNGemehfXQ_1eEtEde7g_v0aAooKEALw_wcB"
}
```

### Field-by-field breakdown of the payload above

| # | Field | Value | Required / Optional |
|---|---|---|---|
| 1 | `name` | `Ansh nahar - Website Inquisry` | **Required** |
| 2 | `email_from` | `john@example.com` | **Required** |
| 3 | `contact_name` | `John Doe` | Optional |
| 4 | `phone` | `+1234567890` | Optional |
| 5 | `website` | `https://example.com` | Optional |
| 6 | `description` | `Interested in web development services.` | Optional |
| 7 | `tags` | `["website", "inquiry"]` | Optional (default `["yuvmedia"]`) |
| 8 | `source` | `Google Ads` | Optional (default `"Search engine"`) |
| 9 | `medium` | `Website` | Optional (default `"Website"`) |
| 10 | `campaign` | `Welcome Flow` | Optional (default `"Welcome Flow"`) |
| 11 | `referred` | `Jane Smith` | Optional (default `null`) |
| 12 | `url` | Google Ads callback URL (source/landing page of the click) | Optional (default `null`) |

Optional fields may be omitted entirely. The Sales Team fields `team_name` / `team_id` (see "Request Body") are also optional and may be added to the same payload.

## Example Minimal Request

Only the two **required** fields (`name`, `email_from`) need to be sent:

```json
{
  "name": "Ansh nahar - Website Inquisry",
  "email_from": "john@example.com"
}
```

All optional fields will take their defaults (`tags` → `["yuvmedia"]`, `source` → `"Search engine"`, `medium` → `"Website"`, `campaign` → `"Welcome Flow"`, `referred` → `null`).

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
    "team_name": "Yuvmedia Sales",
    "url": "https://testerp.yuvmedia.com/api/create_lead?gad_source=1&gad_campaignid=22969871276&gbraid=0AAAAAqw8bzppoMMRLRHXaD-QmXMqk92bc&gclid=Cj0KCQiAzeXXBhCGARIsADO5-zH76pyqYQXoEM7yozAf0Z8EnosZgJHhXNGemehfXQ_1eEtEde7g_v0aAooKEALw_wcB",
    "x_gclid": "Cj0KCQiAzeXXBhCGARIsADO5-zH76pyqYQXoEM7yozAf0Z8EnosZgJHhXNGemehfXQ_1eEtEde7g_v0aAooKEALw_wcB",
    "x_gbraid": "0AAAAAqw8bzppoMMRLRHXaD-QmXMqk92bc",
    "x_wbraid": null
  }
}
```

- `team_id` / `team_name` are `null` when no Sales Team was supplied or found.
- `url` is `null` when the `url` field was not passed (or the CRM lead model has no `url` field).
- `x_gclid` / `x_gbraid` / `x_wbraid` (falling back to `gclid` / `gbraid` / `wbraid` on unmapped models) are populated from the URL query parameters or the JSON body, and are `null` when not provided.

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
    "name": "Ansh nahar - Website Inquisry",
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
    "url": "https://testerp.yuvmedia.com/api/create_lead?gad_source=1&gad_campaignid=22969871276&gbraid=0AAAAAqw8bzppoMMRLRHXaD-QmXMqk92bc&gclid=Cj0KCQiAzeXXBhCGARIsADO5-zH76pyqYQXoEM7yozAf0Z8EnosZgJHhXNGemehfXQ_1eEtEde7g_v0aAooKEALw_wcB"
  }'
```
