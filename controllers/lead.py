from odoo import http
from odoo.http import request
import json
import logging

_logger = logging.getLogger(__name__)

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

            lead_vals = {
                'type': 'lead',
                'name': data.get('name'),
                'contact_name': data.get('contact_name'),
                'email_from': data.get('email_from'),
                'phone': data.get('phone'),
                'website': data.get('website'),
                'description': data.get('description'),
                'tag_ids': [(6, 0, tag_ids)],
                'source_id': source.id,
                'medium_id': medium.id,
                'campaign_id': campaign.id,
                'referred': data.get('referred') or False,
            }
            lead = request.env['crm.lead'].sudo().create(lead_vals)

            return self._json_response({
                'status': 200,
                'message': 'Lead created successfully',
                'data': {
                    'lead_id': lead.id,
                'campaign_id': campaign.id,
                'referred': data.get('referred') or False,
                    'campaign_name': campaign.name,
                }
            })

        except Exception as e:
            return self._json_response({
                'status': 500,
                'message': 'Error creating lead',
                'error': str(e)
            }, status=500)