from html import escape
from odoo import http
from odoo.http import request
import html
import json
import logging

from ..models.models import TRACKING_PARAM_FIELDS, extract_tracking_params_from_url

_logger = logging.getLogger(__name__)

URL_PARAMETER_MAX_LENGTH = 500
URL_PARAMETER_MAX_COUNT = 50

TRACKING_DATA_FIELDS = (
    ('platform', ('x_tracking_platform',)),
    ('event_id', ('x_meta_event_id',)),
    ('event_name', ('x_meta_event_name',)),
    ('action_source', ('x_meta_action_source',)),
    ('event_time', ('x_event_time',)),
    ('fbp', ('x_fbp', 'fbp')),
    ('fbc', ('x_fbc', 'fbc')),
    ('fbclid', ('x_fbclid', 'fbclid')),
    ('gclid', ('x_gclid', 'gclid')),
    ('gbraid', ('x_gbraid', 'gbraid')),
    ('wbraid', ('x_wbraid', 'wbraid')),
    ('gad_source', ('x_gad_source',)),
    ('gad_campaignid', ('x_gad_campaignid',)),
    ('msclkid', ('x_msclkid',)),
    ('ttclid', ('x_ttclid',)),
    ('utm_source', ('x_utm_source',)),
    ('utm_medium', ('x_utm_medium',)),
    ('utm_campaign', ('x_utm_campaign',)),
    ('utm_content', ('x_utm_content',)),
    ('utm_term', ('x_utm_term',)),
    ('landing_page', ('x_landing_page',)),
    ('landing_time', ('x_landing_time',)),
    ('last_page', ('x_last_page',)),
    ('current_page', ('x_current_page',)),
    ('page_url', ('x_page_url',)),
    ('page_title', ('x_page_title',)),
    ('referrer', ('x_referrer',)),
    ('client_ip', ('x_client_ip',)),
    ('user_agent', ('x_client_user_agent',)),
    ('language', ('x_lead_language',)),
    ('timezone', ('x_browser_timezone',)),
)


def _clean_tracking_value(value, integer=False):
    if isinstance(value, str):
        value = value.strip()
    if integer and value not in (None, '', False):
        try:
            return int(value)
        except (TypeError, ValueError):
            return False
    return value if value not in (None, '', False) else False


def _tracking_value(tracking, path, fallback_keys=()):
    current = tracking
    for key in path:
        if not isinstance(current, dict):
            return False
        current = current.get(key)
        if current is None:
            return False
    if isinstance(current, dict):
        return False
    return current if current not in (None, '', False) else False


class LeadsAPI(http.Controller):

    def _check_auth_token(self):
        auth_header = request.httprequest.headers.get('Authorization')
        if not auth_header:
            return False
        if not auth_header.startswith("Bearer "):
            return False
        token = auth_header.replace("Bearer ", "").strip()
        stored_token = request.env[
            'ir.config_parameter'
        ].sudo().get_param('api.auth_token')
        return token == stored_token

    def _get_default_salesperson(self):
        param_user = request.env[
            'ir.config_parameter'
        ].sudo().get_param('api.default_salesperson_id')
        if param_user and str(param_user).isdigit():
            user = request.env['res.users'].sudo().browse(int(param_user)).exists()
            if user:
                return user
        group_user = request.env.ref('base.group_user', raise_if_not_found=False)
        domain = [('active', '=', True), ('share', '=', False)]
        if group_user:
            users_model = request.env['res.users'].sudo()
            group_field = (
                'group_ids' if 'group_ids' in users_model._fields
                else 'groups_id' if 'groups_id' in users_model._fields
                else None
            )
            if group_field:
                domain.append((group_field, 'in', group_user.ids))
        return request.env['res.users'].sudo().search(domain, limit=1, order='id')

    def _get_url_parameters(self):
        params = []
        positions = {}
        for key, value in request.httprequest.args.items(multi=True):
            key = (key or '').strip()
            value = (value or '').strip()
            if not key or not value:
                continue
            value = value[:URL_PARAMETER_MAX_LENGTH]
            if key in positions:
                index = positions[key]
                params[index] = (key, '%s, %s' % (params[index][1], value))
            elif len(params) < URL_PARAMETER_MAX_COUNT:
                positions[key] = len(params)
                params.append((key, value))
        return params

    def _build_description(self, base_description, url_params):
        description = base_description or ''
        if not isinstance(description, str):
            description = str(description)
        description = description.strip()

        if not url_params:
            return description or False

        lines = ['<b>URL Parameters</b>']
        lines.extend(
            '%s: %s' % (key, escape(value)) for key, value in url_params
        )
        params_block = '<br/>\n'.join(lines)

        if description:
            return '%s<br/><br/>%s' % (description, params_block)
        return params_block

    def _resolve_sales_team(self, data):
        team_name = data.get('team_name') or data.get('sales_team')
        team_id = data.get('team_id')

        team_model = request.env['crm.team'].sudo()

        if team_name:
            team = team_model.search([('name', '=', str(team_name).strip())], limit=1)
            if team:
                return team
            _logger.info("Sales team '%s' not found. Leaving team blank/null.", team_name)
            return team_model.browse()

        if team_id not in (None, ''):
            try:
                team = team_model.browse(int(team_id)).exists()
                if team:
                    return team
                _logger.info("Sales team ID %s not found. Leaving team blank/null.", team_id)
            except (ValueError, TypeError):
                _logger.warning("Invalid team_id '%s'. Leaving team blank/null.", team_id)
            return team_model.browse()

        return team_model.browse()

    def _get_client_ip(self):
        headers = request.httprequest.headers
        for header in ('CF-Connecting-IP', 'X-Forwarded-For', 'X-Real-IP'):
            raw = headers.get(header)
            if raw:
                ip = raw.split(',')[0].strip()
                if ip:
                    return ip
        return _clean_tracking_value(request.httprequest.remote_addr)

    def _cors_headers(self, response):
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Methods'] = 'POST, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Authorization, Content-Type'
        return response

    def _json_response(self, data, status=200):
        response = request.make_json_response(data, status=status)
        return self._cors_headers(response)

    @http.route(
        '/api/create_lead',
        type='http',
        auth='public',
        methods=['POST', 'OPTIONS'],
        csrf=False,
    )
    def create_lead(self):
        if request.httprequest.method == 'OPTIONS':
            return self._cors_headers(request.make_json_response({'status': 200}, status=200))
        if not self._check_auth_token():
            return self._json_response(
                {'status': 401, 'message': 'Unauthorized'}, status=401
            )

        try:
            data = request.httprequest.get_json(force=True, silent=True)
            if not data:
                return self._json_response(
                    {'status': 400, 'message': 'Invalid JSON body'}, status=400
                )

            if not data.get('name'):
                return self._json_response(
                    {'status': 400, 'message': 'Lead name is required'}, status=400
                )

            if not data.get('email_from'):
                return self._json_response(
                    {'status': 400, 'message': 'Email is required'}, status=400
                )

            if data.get('tags'):
                tag_names = data['tags'] if isinstance(data['tags'], list) else [data['tags']]
            else:
                tag_names = ['yuvmedia']

            url_params = self._get_url_parameters()

            tag_ids = []
            for name in tag_names:
                tag = request.env['crm.tag'].sudo().search([('name', '=', name)], limit=1)
                if not tag:
                    tag = request.env['crm.tag'].sudo().create({'name': name})
                tag_ids.append(tag.id)

            tracking_data = data.get('tracking')
            if not isinstance(tracking_data, dict):
                tracking_data = {}

            def _tracking_group(group):
                value = tracking_data.get(group)
                return value if isinstance(value, dict) else {}

            meta_data = _tracking_group('meta')
            google_data = _tracking_group('google')
            utm_data = _tracking_group('utm')
            other_ads_data = _tracking_group('other_ads')
            landing_data = _tracking_group('landing')
            browser_data = _tracking_group('browser')

            source_name = (
                data.get('source') or
                _tracking_value(utm_data, ('source',)) or
                tracking_data.get('utm_source') or
                'Search engine'
            )
            source = request.env['utm.source'].sudo().search([('name', '=', source_name)], limit=1)
            if not source:
                source = request.env['utm.source'].sudo().create({'name': source_name})

            medium_name = (
                data.get('medium') or
                _tracking_value(utm_data, ('medium',)) or
                tracking_data.get('utm_medium') or
                'Website'
            )
            medium = request.env['utm.medium'].sudo().search([('name', '=', medium_name)], limit=1)
            if not medium:
                medium = request.env['utm.medium'].sudo().create({'name': medium_name})

            campaign_name = (
                data.get('campaign') or
                _tracking_value(utm_data, ('campaign',)) or
                tracking_data.get('utm_campaign') or
                'Welcome Flow'
            )
            _logger.info("Campaign name from request: %s", campaign_name)
            campaign = request.env['utm.campaign'].sudo().search([('name', '=', campaign_name)], limit=1)
            if not campaign:
                _logger.info("Creating new campaign: %s", campaign_name)
                campaign = request.env['utm.campaign'].sudo().create({'name': campaign_name})
            _logger.info("Campaign found/created: %s (id=%s)", campaign.name, campaign.id)

            team = self._resolve_sales_team(data)

            user_description = data.get('description')
            if user_description:
                formatted_user_desc = html.escape(str(user_description)).replace('\n', '<br/>')
                lead_description = f'<p>{formatted_user_desc}</p>'
            else:
                lead_description = False

            url_val = (
                data.get('url') or data.get('URL') or
                _tracking_value(landing_data, ('current_page',)) or
                _tracking_value(landing_data, ('last_page',)) or
                _tracking_value(landing_data, ('landing_page',)) or
                _tracking_value(tracking_data, ('event_source_url',)) or
                tracking_data.get('page_url') or
                False
            )
            url_tracking_params = extract_tracking_params_from_url(url_val)

            def _get_value(primary_source, query_key, *tracking_paths):
                value = (
                    request.httprequest.args.get('x_' + query_key) or
                    request.httprequest.args.get(query_key) or
                    _clean_tracking_value(primary_source.get('x_' + query_key)) or
                    _clean_tracking_value(primary_source.get(query_key)) or
                    url_tracking_params.get(query_key) or
                    False
                )
                if value:
                    return value
                for path in tracking_paths:
                    value = _tracking_value(*path)
                    if value:
                        return _clean_tracking_value(value)
                return False

            def _get_tracking(param_key, default=False):
                return _get_value(
                    data, param_key,
                    (tracking_data, ('x_' + param_key,)),
                    (tracking_data, (param_key,)),
                    (meta_data, (param_key,)),
                    (google_data, (param_key,)),
                ) or _clean_tracking_value(default)

            crm_fields = request.env['crm.lead']._fields

            lead_vals = {
                'type': 'lead',
                'name': data.get('name'),
                'contact_name': data.get('contact_name'),
                'email_from': data.get('email_from'),
                'phone': data.get('phone'),
                'website': data.get('website'),
                'description': lead_description,
                'tag_ids': [(6, 0, tag_ids)],
                'source_id': source.id,
                'medium_id': medium.id,
                'campaign_id': campaign.id,
                'referred': data.get('referred') or False,
            }
            if 'url' in crm_fields:
                lead_vals['url'] = url_val

            # Legacy URL/query-param extraction for click IDs
            for param_key, field_candidates in TRACKING_PARAM_FIELDS:
                val = _get_tracking(param_key)
                if not val:
                    continue
                for field_name in field_candidates:
                    if field_name in crm_fields:
                        lead_vals[field_name] = val
                        break

            # Structured payload: flatten nested tracking groups into lead fields
            field_paths = (
                ('platform', ((tracking_data, ('platform',)),)),
                ('event_id', ((tracking_data, ('event_id',)),)),
                ('event_name', ((tracking_data, ('event_name',)),)),
                ('action_source', ((tracking_data, ('action_source',)),)),
                ('event_time', ((tracking_data, ('event_time',)),)),
                ('fbp', ((meta_data, ('fbp',)), (tracking_data, ('fbp',)))),
                ('fbc', ((meta_data, ('fbc',)), (tracking_data, ('fbc',)))),
                ('fbclid', ((meta_data, ('fbclid',)), (tracking_data, ('fbclid',)))),
                ('gclid', ((google_data, ('gclid',)), (tracking_data, ('gclid',)))),
                ('gbraid', ((google_data, ('gbraid',)), (tracking_data, ('gbraid',)))),
                ('wbraid', ((google_data, ('wbraid',)), (tracking_data, ('wbraid',)))),
                ('gad_source', ((google_data, ('gad_source',)),)),
                ('gad_campaignid', ((google_data, ('gad_campaignid',)),)),
                ('msclkid', ((other_ads_data, ('msclkid',)),)),
                ('ttclid', ((other_ads_data, ('ttclid',)),)),
                ('utm_source', ((utm_data, ('source',)), (tracking_data, ('utm_source',)))),
                ('utm_medium', ((utm_data, ('medium',)), (tracking_data, ('utm_medium',)))),
                ('utm_campaign', ((utm_data, ('campaign',)), (tracking_data, ('utm_campaign',)))),
                ('utm_content', ((utm_data, ('content',)), (tracking_data, ('utm_content',)))),
                ('utm_term', ((utm_data, ('term',)), (tracking_data, ('utm_term',)))),
                ('landing_page', ((landing_data, ('landing_page',)),)),
                ('landing_time', ((landing_data, ('landing_time',)),)),
                ('last_page', ((landing_data, ('last_page',)),)),
                ('current_page', ((landing_data, ('current_page',)),)),
                ('page_url', ((landing_data, ('page_url',)), (tracking_data, ('page_url',)))),
                ('page_title', ((landing_data, ('page_title',)), (tracking_data, ('page_title',)))),
                ('referrer', ((landing_data, ('referrer',)), (tracking_data, ('referrer',)))),
                ('client_ip', (
                    (browser_data, ('client_ip',)),
                    (browser_data, ('ip',)),
                    (tracking_data, ('client_ip',)),
                    (tracking_data, ('x_client_ip',)),
                    (data, ('client_ip',)),
                    (data, ('x_client_ip',)),
                )),
                ('user_agent', ((browser_data, ('user_agent',)), (tracking_data, ('client_user_agent',)), (tracking_data, ('user_agent',)))),
                ('language', ((browser_data, ('language',)), (tracking_data, ('language',)))),
                ('timezone', ((browser_data, ('timezone',)),)),
            )
            for param_key, paths in field_paths:
                for path in paths:
                    val = _tracking_value(*path)
                    if val:
                        val = _clean_tracking_value(val, integer=(param_key == 'event_time'))
                        break
                else:
                    val = False
                if not val:
                    continue
                for field_name, field_candidates in TRACKING_DATA_FIELDS:
                    if field_name != param_key:
                        continue
                    for candidate in field_candidates:
                        if candidate in crm_fields:
                            lead_vals[candidate] = val
                            break
                    break

            if 'x_client_ip' in crm_fields and not lead_vals.get('x_client_ip'):
                client_ip = self._get_client_ip()
                if client_ip:
                    lead_vals['x_client_ip'] = client_ip

            lead_vals['team_id'] = team.id if team else False
            lead = request.env['crm.lead'].sudo().create(lead_vals)

            def _read_tracking_response(field_candidates):
                for field_name in field_candidates:
                    if field_name in crm_fields:
                        return getattr(lead, field_name, None) or None
                return None

            def _field(key):
                for field_name, field_candidates in TRACKING_DATA_FIELDS:
                    if field_name == key:
                        return _read_tracking_response(field_candidates)
                return None

            response_data = {
                'lead_id': lead.id,
                'campaign_id': campaign.id,
                'referred': data.get('referred') or False,
                'campaign_name': campaign.name,
                'team_id': team.id if team else None,
                'team_name': team.name if team else None,
                'url': lead.url if 'url' in crm_fields and lead.url else None,
                'x_gclid': _read_tracking_response(('x_gclid', 'gclid')),
                'x_gbraid': _read_tracking_response(('x_gbraid', 'gbraid')),
                'x_wbraid': _read_tracking_response(('x_wbraid', 'wbraid')),
                'x_fbc': _read_tracking_response(('x_fbc', 'fbc')),
                'x_fbp': _read_tracking_response(('x_fbp', 'fbp')),
                'tracking': {
                    'platform': _field('platform'),
                    'event_id': _field('event_id'),
                    'event_name': _field('event_name'),
                    'action_source': _field('action_source'),
                    'event_time': _field('event_time'),
                    'meta': {
                        'fbp': _field('fbp'),
                        'fbc': _field('fbc'),
                        'fbclid': _field('fbclid'),
                    },
                    'google': {
                        'gclid': _field('gclid'),
                        'gbraid': _field('gbraid'),
                        'wbraid': _field('wbraid'),
                        'gad_source': _field('gad_source'),
                        'gad_campaignid': _field('gad_campaignid'),
                    },
                    'utm': {
                        'source': _field('utm_source'),
                        'medium': _field('utm_medium'),
                        'campaign': _field('utm_campaign'),
                        'content': _field('utm_content'),
                        'term': _field('utm_term'),
                    },
                    'other_ads': {
                        'msclkid': _field('msclkid'),
                        'ttclid': _field('ttclid'),
                    },
                    'landing': {
                        'landing_page': _field('landing_page'),
                        'landing_time': _field('landing_time'),
                        'last_page': _field('last_page'),
                        'current_page': _field('current_page'),
                        'referrer': _field('referrer'),
                        'page_title': _field('page_title'),
                    },
                    'browser': {
                        'client_ip': _field('client_ip'),
                        'user_agent': _field('user_agent'),
                        'language': _field('language'),
                        'timezone': _field('timezone'),
                    },
                },
            }

            return self._json_response({
                'status': 200,
                'message': 'Lead created successfully',
                'data': response_data
            })

        except ValueError as e:
            return self._json_response({'status': 400, 'message': str(e)}, status=400)

        except Exception as e:
            _logger.exception("Error creating lead")
            return self._json_response({
                'status': 500,
                'message': 'Error creating lead',
                'error': str(e)
            }, status=500)
