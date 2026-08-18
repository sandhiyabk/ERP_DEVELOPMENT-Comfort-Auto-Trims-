#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.test import RequestFactory

factory = RequestFactory()
request = factory.post('/materials/create/', {}, HTTP_HX_REQUEST='true')
print("headers.get('Hx-Request'):", request.headers.get('Hx-Request'))
print("META.get('HTTP_HX_REQUEST'):", request.META.get('HTTP_HX_REQUEST'))
print("All META keys with HX:", [k for k in request.META if 'HX' in k])
print("\nAll headers:", dict(request.headers))
