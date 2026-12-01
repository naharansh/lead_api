# -*- coding: utf-8 -*-
from urllib.parse import parse_qs, urlparse

from odoo import api, fields, models

TRACKING_PARAM_FIELDS = (
    ('gclid', ('x_gclid', 'gclid')),
    ('gbraid', ('x_gbraid', 'gbraid')),
    ('wbraid', ('x_wbraid', 'wbraid')),
    ('fbc', ('x_fbc', 'fbc')),
    ('fbp', ('x_fbp', 'fbp')),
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
