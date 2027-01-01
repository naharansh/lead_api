# -*- coding: utf-8 -*-
from urllib.parse import parse_qs, urlparse

from odoo import api, fields, models

TRACKING_PARAM_FIELDS = (
    ('gclid', ('x_gclid', 'gclid')),
    ('gbraid', ('x_gbraid', 'gbraid')),
    ('wbraid', ('x_wbraid', 'wbraid')),
    ('fbc', ('x_fbc', 'fbc')),
    ('fbp', ('x_fbp', 'fbp')),
    ('fbclid', ('x_fbclid', 'fbclid')),
)


def extract_tracking_params_from_url(url):
    """Extract Google and Meta tracking query parameters from a URL string."""
    if not url or not isinstance(url, str):
        return {}

    parsed = urlparse(url.strip())
    query_str = parsed.query
    if not query_str and '?' in parsed.fragment:
        query_str = parsed.fragment.split('?', 1)[1]
    if not query_str:
        return {}

    query_map = {}
    for key, values in parse_qs(query_str, keep_blank_values=False).items():
        norm_key = (key or '').strip().lower()
        if not norm_key or not values:
            continue
        val = (values[0] or '').strip()
        if val and norm_key not in query_map:
            query_map[norm_key] = val

    extracted = {}
    for param_key, _field_candidates in TRACKING_PARAM_FIELDS:
        val = query_map.get('x_' + param_key) or query_map.get(param_key)
        if val:
            extracted[param_key] = val
    return extracted


class CrmLead(models.Model):
    _inherit = 'crm.lead'

    # NOTE: x_gclid, x_gbraid, x_wbraid, x_fbc, x_fbp are defined by the
    # google_audience module. Do NOT redefine them here to avoid conflicts.

    url = fields.Char(string='URL')
    x_tracking_platform = fields.Char(string='Tracking Platform')
    x_fbclid = fields.Char(string='FBCLID')
    x_meta_event_id = fields.Char(string='Meta Event ID')
    x_meta_event_name = fields.Char(string='Meta Event Name')
    x_meta_action_source = fields.Char(string='Meta Action Source')
    x_event_time = fields.Integer(string='Event Time (Unix)')
    x_gad_source = fields.Char(string='GAD Source')
    x_gad_campaignid = fields.Char(string='GAD Campaign ID')
    x_msclkid = fields.Char(string='MSCLKID')
    x_ttclid = fields.Char(string='TTCLID')
    x_event_source_url = fields.Char(string='Event Source URL')
    x_page_url = fields.Char(string='Page URL')
    x_page_title = fields.Char(string='Page Title')
    x_landing_page = fields.Char(string='Landing Page')
    x_landing_time = fields.Char(string='Landing Time')
    x_last_page = fields.Char(string='Last Page')
    x_current_page = fields.Char(string='Current Page')
    x_referrer = fields.Char(string='Referrer')
    x_client_ip = fields.Char(string='Client IP')
    x_client_user_agent = fields.Text(string='Client User Agent')
    x_lead_language = fields.Char(string='Lead Language')
    x_browser_timezone = fields.Char(string='Browser Timezone')
    x_utm_source = fields.Char(string='UTM Source (Raw)')
    x_utm_medium = fields.Char(string='UTM Medium (Raw)')
    x_utm_campaign = fields.Char(string='UTM Campaign (Raw)')
    x_utm_content = fields.Char(string='UTM Content (Raw)')
    x_utm_term = fields.Char(string='UTM Term (Raw)')

    def _resolve_tracking_field(self, candidates):
        for field_name in candidates:
            if field_name in self._fields:
                return field_name
        return None

    def _prepare_tracking_vals_from_url(self, url, existing_vals=None, check_record=False):
        extracted = extract_tracking_params_from_url(url)
        if not extracted:
            return {}

        existing_vals = existing_vals or {}
        updates = {}
        for param_key, candidates in TRACKING_PARAM_FIELDS:
            val = extracted.get(param_key)
            if not val:
                continue
            target_field = self._resolve_tracking_field(candidates)
            if not target_field:
                continue
            if existing_vals.get(target_field):
                continue
            if check_record and target_field not in existing_vals and self[target_field]:
                continue
            updates[target_field] = val
        return updates

    @api.onchange('url')
    def _onchange_url_tracking_params(self):
        if not self.url:
            return
        updates = self._prepare_tracking_vals_from_url(self.url, check_record=True)
        for field_name, val in updates.items():
            self[field_name] = val

    @api.model_create_multi
    def create(self, vals_list):
        enriched_list = []
        for vals in vals_list:
            if vals.get('url'):
                updates = self._prepare_tracking_vals_from_url(
                    vals['url'], existing_vals=vals
                )
                if updates:
                    vals = {**vals, **updates}
            enriched_list.append(vals)
        return super().create(enriched_list)

    def write(self, vals):
        if vals.get('url') and len(self) == 1:
            updates = self._prepare_tracking_vals_from_url(
                vals['url'], existing_vals=vals, check_record=True
            )
            if updates:
                vals = {**vals, **updates}
            return super().write(vals)

        res = super().write(vals)
        if vals.get('url') and len(self) > 1:
            for lead in self:
                updates = lead._prepare_tracking_vals_from_url(
                    vals['url'], existing_vals=vals, check_record=True
                )
                if updates:
                    super(CrmLead, lead).write(updates)
        return res
