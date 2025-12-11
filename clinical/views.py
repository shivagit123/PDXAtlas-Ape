from django.shortcuts import render
from .models import TumorSample
from pdx.models import Pdx
from .forms import  *
from django.urls import reverse
from datetime import datetime

def addPatientSample(request):
    """
    Add a patient to the database by filling out forms for patient, diagnostic pathology,
    biopsy, surgery & pathology. The minimum information required is a patient ID.
    """
    if request.method == 'POST':
       
        addPatient_form = AddPatientForm(request.POST)

        if addPatient_form.is_valid():
            timeNow = datetime.now()
            saveFormWithTime(addPatient_form,timeNow)
            
            # addPatient_form.save()
            return render(request, 'clinical/add_Data.html', {'message': "You have saved patient info successfully!" })
        return render(request, 'clinical/add_Data.html', {'message': "The data you entered is not valid!" })
    else:
        addPatient_form = AddPatientForm()
    return render(request, 'clinical/add_Data.html', {'form':addPatient_form})

def saveFormWithTime(form, timeNow):
        instance = form.save(commit = False)
        instance.dCreated = timeNow
        instance.dAudit = timeNow
        instance.save()

def addTumorSample(request):
    if request.method == 'POST': 
        addSample_form = AddTumorSampleForm(request.POST)
        addClinical_form = AddClinicalForm(request.POST)
        if addSample_form.is_valid() and addClinical_form.is_valid():
            form_sample_id = addSample_form.cleaned_data['id']
            timeNow = datetime.now()
            saveFormWithTime(addSample_form, timeNow)
            
            instance = addClinical_form.save(commit = False)
            instance.dCreated = timeNow
            instance.dAudit = timeNow
            instance.sample = TumorSample.objects.get(id = form_sample_id)
            instance.save()
            successMessage = 'You have saved the record:' + form_sample_id
            return render(request, 'clinical/add_Data.html', {'message':successMessage})       
    else:
        addSample_form = AddTumorSampleForm()
        addClinical_form = AddClinicalForm()
    return render(request,'clinical/add_tumorSample.html', {'addSample_form': addSample_form, 'addClinical_form':addClinical_form})

def addPdxSample(request):
    if request.method == 'POST':
        pdx_form = AddPdxForm(request.POST)
        pdxBio_form = AddPdxBiomarkersForm(request.POST)
        if pdx_form.is_valid() and pdxBio_form.is_valid():
            pdx_id_from_form = pdx_form.cleaned_data['pdx_id']
            returnUrl = reverse('add_pdx_sample')
            timeNow = datetime.now()
            saveFormWithTime(pdx_form, timeNow)
            instance = pdxBio_form.save(commit = False)
            instance.dCreated = timeNow
            instance.dAudit = timeNow
            instance.id = list(Pdx.objects.filter(pdx_id = pdx_id_from_form).values_list('id', flat=True))[0]
            instance.save()

            Message = 'You have saved the pdx record:' + pdx_id_from_form + ' successfully!'
            return render(request, 'clinical/add_Data.html', {'message':Message, 'returnUrl':returnUrl, 'form':pdx_form})
    else: 
        pdx_form = AddPdxForm()
        pdxBio_form = AddPdxBiomarkersForm()
    return render(request,'clinical/add_pdxBio.html', {'pdx_form': pdx_form, 'pdxBio_form': pdxBio_form})