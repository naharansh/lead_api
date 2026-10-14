import base64
from odoo import http
from odoo.http import Response
from odoo.tools import html2plaintext
import json

CORS_ORIGIN = '*'
CORS_METHODS = 'GET, POST, PUT, DELETE, OPTIONS'
CORS_HEADERS = 'Authorization, Content-Type'


TOKEN = "39ce6e3d7bbadf2a2f153ae9c69f15d6482fc29ebff336dd72245cc5eaf4b47"


def _cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = CORS_ORIGIN
    response.headers['Access-Control-Allow-Methods'] = CORS_METHODS
    response.headers['Access-Control-Allow-Headers'] = CORS_HEADERS
    return response


def _validate_token(request):
    auth_header = request.httprequest.headers.get('Authorization', '')
    if not auth_header.startswith('Bearer '):
        return False
    token = auth_header[7:]
    if not token:
        return False
    expected = request.env['ir.config_parameter'].sudo().get_param('career_api.auth_token') or TOKEN
    return token == expected


def _normalize_resume_data(resume_data):
    if isinstance(resume_data, bytes):
        return base64.b64encode(resume_data).decode()
    if isinstance(resume_data, str):
        try:
            base64.b64decode(resume_data, validate=True)
            return resume_data
        except Exception:
            return base64.b64encode(resume_data.encode()).decode()
    return resume_data


def _get_published_domain(job_model):
    if 'is_published' in job_model._fields:
        return [('is_published', '=', True)]
    return []


def _is_job_published(job):
    if 'is_published' in job._fields:
        return bool(job.is_published)
    return True


class CareerApi(http.Controller):

    @http.route('/api/applications', type='http', auth='public', methods=['POST', 'OPTIONS'], csrf=False, cors='*')
    def create_application(self, **kw):
        if not _validate_token(http.request):
            return Response(
                json.dumps({'error': 'Unauthorized'}),
                content_type='application/json; charset=utf-8',
                status=401
            )
        data = kw
        if http.request.httprequest.content_type and 'application/json' in http.request.httprequest.content_type:
            data = http.request.get_json_data()
        name = (data.get('name') or '').strip()
        email = (data.get('email') or '').strip()
        phone = (data.get('phone') or '').strip()
        job_id = data.get('job_id')
        description = (data.get('description') or '').strip()
        resume_data = None
        resume_filename = None
        if http.request.httprequest.content_type and 'multipart' in http.request.httprequest.content_type:
            file_fields = http.request.httprequest.files
            resume_file = file_fields.get('resume') if file_fields else None
            if resume_file and getattr(resume_file, 'filename', None):
                resume_file.seek(0)
                raw_data = resume_file.read()
                if raw_data:
                    resume_data = base64.b64encode(raw_data)
                    resume_filename = resume_file.filename
        if not all([name, email, phone, job_id]):
            return Response(
                json.dumps({'error': 'name, email, phone, and job_id are required'}),
                content_type='application/json; charset=utf-8',
                status=400
            )
        job = http.request.env['hr.job'].sudo().browse(int(job_id))
        if not job.exists():
            return Response(
                json.dumps({'error': 'Invalid job_id'}),
                content_type='application/json; charset=utf-8',
                status=400
            )
        app = http.request.env['hr.applicant'].sudo().create({
            'partner_name': name,
            'email_from': email,
            'partner_phone': phone,
            'job_id': job.id,
            'applicant_notes': description,
        })
        if resume_data:
            attachment = http.request.env['ir.attachment'].sudo().create({
                'name': resume_filename or 'resume.pdf',
                'type': 'binary',
                'datas': resume_data,
                'res_model': 'hr.applicant',
                'res_id': app.id,
            })
            app.sudo().write({'message_main_attachment_id': attachment.id})
        return Response(
            json.dumps({'success': True, 'id': app.id}),
            content_type='application/json; charset=utf-8',
            status=201
        )


 
    @http.route('/api/jobs', type='http', auth='public', methods=['GET', 'OPTIONS'], csrf=False, cors='*')
    def get_jobs(self, **kw):
        if not _validate_token(http.request):
            return Response(
                json.dumps({'error': 'Unauthorized'}),
                content_type='application/json; charset=utf-8',
                status=401
            )
        job_model = http.request.env['hr.job'].sudo()
        jobs = job_model.search(_get_published_domain(job_model))
        result = []
        for job in jobs:
            result.append({
                'id': job.id,
                'name': job.name,
                'description': html2plaintext(job.description) if job.description else False,
                'department': job.department_id.name if job.department_id else False,
                'manager': job.manager_id.name if job.manager_id else False,
                'no_of_recruitment': job.no_of_recruitment,
                'company_id': job.company_id.id if job.company_id else False,
                'company_name': job.company_id.name if job.company_id else False,
                'create_date': job.create_date.isoformat() if job.create_date else False,
                'published': _is_job_published(job),
            })
        return Response(
            json.dumps(result, ensure_ascii=False),
            content_type='application/json; charset=utf-8',
            status=200
        )

        if not _validate_token(http.request):
            return Response(
                json.dumps({'error': 'Unauthorized'}),
                content_type='application/json; charset=utf-8',
                status=401
            )
        job = http.request.env['hr.job'].sudo().browse(job_id)
        if not job.exists():
            return Response(
                json.dumps({'error': 'Job not found'}),
                content_type='application/json; charset=utf-8',
                status=404
            )
        result = {
            'id': job.id,
            'name': job.name,
            'description': html2plaintext(job.description) if job.description else False,
            'department': job.department_id.name if job.department_id else False,
            'manager': job.manager_id.name if job.manager_id else False,
            'no_of_recruitment': job.no_of_recruitment,
            'company_id': job.company_id.id if job.company_id else False,
            'company_name': job.company_id.name if job.company_id else False,
            'create_date': job.create_date.isoformat() if job.create_date else False,
            'published': _is_job_published(job),
        }
        return Response(
            json.dumps(result, ensure_ascii=False),
            content_type='application/json; charset=utf-8',
            status=200
        )