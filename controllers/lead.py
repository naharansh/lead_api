from html import escape
from odoo import http
from odoo.http import request
import html
import json
import logging

_logger = logging.getLogger(__name__)

URL_PARAMETER_MAX_LENGTH = 500
URL_PARAMETER_MAX_COUNT = 50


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

            source_name = data.get('source') or 'Search engine'
            source = request.env['utm.source'].sudo().search([('name', '=', source_name)], limit=1)
            if not source:
                source = request.env['utm.source'].sudo().create({'name': source_name})

            medium_name = data.get('medium') or 'Website'
            medium = request.env['utm.medium'].sudo().search([('name', '=', medium_name)], limit=1)
            if not medium:
                medium = request.env['utm.medium'].sudo().create({'name': medium_name})

            campaign_name = data.get('campaign') or 'Welcome Flow'
            _logger.info("Campaign name from request: %s", campaign_name)
            campaign = request.env['utm.campaign'].sudo().search([('name', '=', campaign_name)], limit=1)
            if not campaign:
                _logger.info("Creating new campaign: %s", campaign_name)
                campaign = request.env['utm.campaign'].sudo().create({'name': campaign_name})
            _logger.info("Campaign found/created: %s (id=%s)", campaign.name, campaign.id)

            team = self._resolve_sales_team(data)

            # Ignore known marketing URL parameters (they are not used in lead creation)
            # No need to modify request.httprequest.args as it is immutable.

            # Build description: include only user-provided description
            user_description = data.get('description')
            if user_description:
                formatted_user_desc = html.escape(str(user_description)).replace('\n', '<br/>')
                lead_description = f'<p>{formatted_user_desc}</p>'
            else:
                lead_description = False
            url_val = data.get('url') or data.get('URL') or False

            # Extract gclid, gbraid and wbraid from URL parameters (or JSON fallback)
            gclid_val = (
                request.httprequest.args.get('x_gclid') or
                request.httprequest.args.get('gclid') or
                data.get('x_gclid') or
                data.get('gclid') or
                False
            )
            if gclid_val and isinstance(gclid_val, str):
                gclid_val = gclid_val.strip()

            gbraid_val = (
                request.httprequest.args.get('x_gbraid') or
                request.httprequest.args.get('gbraid') or
                data.get('x_gbraid') or
                data.get('gbraid') or
                False
            )
            if gbraid_val and isinstance(gbraid_val, str):
                gbraid_val = gbraid_val.strip()

            wbraid_val = (
                request.httprequest.args.get('x_wbraid') or
                request.httprequest.args.get('wbraid') or
                data.get('x_wbraid') or
                data.get('wbraid') or
                False
            )
            if wbraid_val and isinstance(wbraid_val, str):
                wbraid_val = wbraid_val.strip()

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

            if gclid_val:
                if 'x_gclid' in crm_fields:
                    lead_vals['x_gclid'] = gclid_val
                elif 'gclid' in crm_fields:
                    lead_vals['gclid'] = gclid_val

            if gbraid_val:
                if 'x_gbraid' in crm_fields:
                    lead_vals['x_gbraid'] = gbraid_val
                elif 'gbraid' in crm_fields:
                    lead_vals['gbraid'] = gbraid_val

            if wbraid_val:
                if 'x_wbraid' in crm_fields:
                    lead_vals['x_wbraid'] = wbraid_val
                elif 'wbraid' in crm_fields:
                    lead_vals['wbraid'] = wbraid_val

            lead_vals['team_id'] = team.id if team else False
            lead = request.env['crm.lead'].sudo().create(lead_vals)

            response_data = {
                'lead_id': lead.id,
                'campaign_id': campaign.id,
                'referred': data.get('referred') or False,
                'campaign_name': campaign.name,
                'team_id': team.id if team else None,
                'team_name': team.name if team else None,
                'url': lead.url if 'url' in crm_fields and lead.url else None,
                'x_gclid': (getattr(lead, 'x_gclid', None) if 'x_gclid' in crm_fields else getattr(lead, 'gclid', None)),
                'x_gbraid': (getattr(lead, 'x_gbraid', None) if 'x_gbraid' in crm_fields else getattr(lead, 'gbraid', None)),
                'x_wbraid': (getattr(lead, 'x_wbraid', None) if 'x_wbraid' in crm_fields else getattr(lead, 'wbraid', None)),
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