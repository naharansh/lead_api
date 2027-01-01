# -*- coding: utf-8 -*-
{
    'name': "lead_api",

    'summary': "Short (1 phrase/line) summary of the module's purpose",

    'description': """
Long description of module's purpose
    """,
    'license': 'LGPL-3',   
    'author': "My Company",
    'website': "https://www.yourcompany.com",

    'category': 'Uncategorized',
    'version': '0.4',

    # any module necessary for this one to work correctly
    'depends': ['base', 'hr_attendance', 'crm', 'sales_team', 'hr_recruitment', 'website', 'website_hr_recruitment'],

    'data': [
        'views/views.xml',
    ],

    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
}
