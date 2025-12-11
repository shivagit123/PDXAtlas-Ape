from django.contrib import admin
from clinical.models import Patient, Clinical, TumorSample

'''
CustomAdmin classes are used to customise how the admin interface displays stored data
`list_dispay`: A tuple that determines which model fields are displayed
`search_fields`: A list of fields you can search from
 `ordering`: Objects are ordered according to the fields specified here
'''


class CustomPatientAdmin(admin.ModelAdmin):
    model = Patient
    list_display = ('patient_number', 'psa')
    search_fields = ('patient_number',)
    ordering = ('patient_number',)


class CustomSampleAdmin(admin.ModelAdmin):
    model = TumorSample
    list_display = ('id', 'patient', 'age_sample_collected')
    ordering = ('patient',)


class CustomClinicalAdmin(admin.ModelAdmin):
    model = Clinical
    list_display = ('sample', 'sample_site', 'sample_source', 'gleason_score', 'treatment_prior_to_specimen_collection')
    ordering = ('sample__patient',)
    search_fields = ('sample__id', 'treatment_prior_to_specimen_collection')


admin.site.register(Patient, CustomPatientAdmin)
admin.site.register(Clinical, CustomClinicalAdmin)
admin.site.register(TumorSample, CustomSampleAdmin)
