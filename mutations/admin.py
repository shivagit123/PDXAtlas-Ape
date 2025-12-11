from django.contrib import admin

# Register your models here.
from .models import Experiments,Mutation,Experiments_platform,CnvCurated

# Register your models here.
admin.site.register(Experiments)
admin.site.register(Mutation)
admin.site.register(CnvCurated)
admin.site.register(Experiments_platform)