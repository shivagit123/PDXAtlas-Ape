from django.shortcuts import render,get_object_or_404
from django_tables2 import RequestConfig,SingleTableView
from django_tables2.export.export import TableExport
from django.db.models import Q
from django.db import connection
from django.http import JsonResponse

from clinical.models import *
from mutations.models import *
from dal import autocomplete

from common.table_base import FilteredSingleTableView
from .models import Pdx,PdxBiomarkers
from .tables import *
from .filters import *
from .forms import *
from django.views.generic.base import TemplateView

import pandas as pd
import os
import time
import math
import numpy as np
import warnings
from io import BytesIO

import os
from pmcdb_public.settings import BASE_DIR
from datetime import datetime
from django.utils import timezone

# Suppress FutureWarning about downcasting in pandas replace
warnings.filterwarnings('ignore', category=FutureWarning, message='.*Downcasting behavior in `replace`.*')

import plotly.express as px
from plotly.offline import plot as _plot
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import pyoncoprint
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

# --- ADDING THIS HELPER FUNCTION AT THE TOP for table sorting for mutations & CNV data ---
def render_with_ajax_check(request, template_name, context):
    """
    Checks if the frontend is asking for a specific table via AJAX.
    If yes, returns ONLY the HTML for that table. Otherwise, returns the full page.
    """
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        target_table = request.headers.get('x-target-table')
        
        if target_table == 'mutations' and 'mutations_table' in context:
            return render(request, 'pdx/partial_table.html', {'table': context['mutations_table']})
        elif target_table == 'cnvs' and 'cnv_table' in context:
            return render(request, 'pdx/partial_table.html', {'table': context['cnv_table']})
            
    # If not AJAX, return the normal full page
    return render(request, template_name, context)


global mutation_markers_origin
mutation_markers_origin = {
        "missense_variant": dict(marker="fill", color="#D41159", zindex=1),
        "stop_gained": dict(marker="fill", color="#E66218", linewidth = 0.6, zindex=0),
        "frameshift_variant": dict(marker="fill", color="#40B0A6", zindex=1),
        "splice_donor_variant": dict(marker="fill", color="#BB7426", width = 0.6, height=0.5, linewidth = 0.6, zindex=2),
        "missense(splice_region) variant": dict(marker="fill", color="#D35FB7", linewidth = 0.6, zindex=0), # "missense_variant,splice_region_variant"
        "splice_acceptor_variant": dict(marker="fill", color="#99D8C9", linewidth = 0.6, zindex=0),
        #"frameshift(splice_region) variant)": dict(marker="fill", color="#AE2801",width = 0.6, height=0.5, linewidth=0.6, zindex=3), # "frameshift_variant,splice_region_variant"
        #"frameshift_variant,splice_region_variant": dict(marker="fill", color="black",width = 0.6, height=0.5, linewidth=0.6, zindex=3), # "frameshift_variant,splice_region_variant"
        #"inframe insertion(splice_region variant)": dict(marker="fill", color="lime", width = 0.6, height=0.5, linewidth = 0.6, zindex=2), # "inframe_insertion,splice_region_variant"
        "inframe_insertion": dict(marker="fill", color="#739869", width = 0.6, height=0.5, linewidth=0.6, zindex=2),
        "start_lost": dict(marker="fill", color="#1E88E5", linewidth = 0.6, height=0.5, zindex=0),
        "inframe_deletion": dict(marker="fill", color="#DEB527", linewidth = 0.6, height=0.5, zindex=0),
        #"splice_donor(non_code_transcript) variant": dict(marker="fill", color="#989A41", linewidth = 0.6, height=0.5, zindex=0), # "splice_donor_variant,non_coding_transcript_variant"
        "stop_lost": dict(marker="fill", color="#006CD1", height=0.5, zindex=2),
        "GSR": dict(marker="fill", color="#FF6B9D", linewidth = 0.6, height=0.5, zindex=0),
        # --- Match your new semicolon structure exactly ---
        "missense_variant;splice_region_variant": dict(marker="fill", color="#D35FB7", zindex=2),
        "frameshift_variant;splice_region_variant": dict(marker="fill", color="#AE2801", zindex=2),
        "inframe_insertion;splice_region_variant": dict(marker="fill", color="lime", zindex=2),
        "splice_donor_variant;non_coding_transcript_variant": dict(marker="fill", color="#989A41", zindex=2),
        }

#Browse
class PdxOverviewTableView(FilteredSingleTableView):
    """
    Class-based view to display an overview of the samples in the database.
    """
    model = Pdx
    table_class = OverviewTable
    template_name = 'pdx/browse.html'

    # To override FilteredSingleTableView
    paginate_by = 8
    filter_class = OverviewFilter
    form_helper_class = OverviewFilterFormHelper
    # --- ADD THIS METHOD TO ENABLE AJAX SORTING & PAGINATION ---
    def render_to_response(self, context, **response_kwargs):
        if self.request.headers.get('x-requested-with') == 'XMLHttpRequest':
            target_table = self.request.headers.get('x-target-table')

            # SingleTableView passes the table object under the context name 'table'
            if target_table == 'browse_table' and 'table' in context:
                return render(self.request, 'pdx/partial_table.html', {'table': context['table']})

        return super().render_to_response(context, **response_kwargs)


#Search by IDs
class MutationTableView(FilteredSingleTableView):
    model = Mutation
    template_name = "pdx/searchByID.html"
    table_class= MutationTable

    paginate_by = 150
    filter_class = MutationFilter
    form_helper_class = MutationFilterFormHelper

    # --- ADD THIS BLOCK ---
    def render_to_response(self, context, **response_kwargs):
        if self.request.headers.get('x-requested-with') == 'XMLHttpRequest':
            target_table = self.request.headers.get('x-target-table')

            # Note: In SingleTableView, the primary table is usually passed as 'table'
            if target_table == 'mutations' and 'table' in context:
                return render(self.request, 'pdx/partial_table.html', {'table': context['table']})
            elif target_table == 'cnvs' and 'cnv_table' in context:
                return render(self.request, 'pdx/partial_table.html', {'table': context['cnv_table']})
            # --- ADDING THIS NEW CONDITION FOR DRUG DOSING ---
            elif target_table == 'drug_dosing' and 'drug_dosing_table' in context:
                return render(self.request, 'pdx/partial_table.html', {'table': context['drug_dosing_table']})
        return super().render_to_response(context, **response_kwargs)
    # ----------------------

    def get_context_data(self, **kwargs):
        context = super(MutationTableView, self).get_context_data(**kwargs)
        query_request= self.request.GET
        if(query_request == {}):
            return context

        # Pass active_tab parameter to template for initial tab selection
        context['active_tab'] = self.request.GET.get('active_tab', None)

        if (len(query_request['experiments_pdx_details_id__pdx__pdx_id']) != 0 ): 
            context= self.get_pdx_context()
            
        elif (len(query_request['experiments_pdx_details_id__pdx__sample']) != 0):
            context = self.get_tumor_context()
            
        elif (len(query_request['experiments_pdx_details_id__pdx__sample__patient']) != 0):
            context = self.get_patient_context()
    
        mut_data_queryset = context['mutation_list']
        cnv_info = context['cnv_info']     # cnv_df = read_frame(cnv_info)
        d_value = len(cnv_info.values_list('gene_symbol', flat=True).distinct())
        

        """
        # --- DYNAMIC FILENAME EXTRACTION FOR ID SEARCHES ---
        search_query_name = "search_result"
        if query_request.get('experiments_pdx_details_id__pdx__pdx_id'):
            pdx_pk = query_request.get('experiments_pdx_details_id__pdx__pdx_id')
            pdx_obj = Pdx.objects.filter(id=pdx_pk).first()
            search_query_name = pdx_obj.pdx_id if pdx_obj else f"pdx_{pdx_pk}"
        elif query_request.get('experiments_pdx_details_id__pdx__sample'):
            sample_pk = query_request.get('experiments_pdx_details_id__pdx__sample')
            sample_obj = TumorSample.objects.filter(id=sample_pk).first()
            search_query_name = sample_obj.sample_id if sample_obj else f"sample_{sample_pk}"
        elif query_request.get('experiments_pdx_details_id__pdx__sample__patient'):
            patient_pk = query_request.get('experiments_pdx_details_id__pdx__sample__patient')
            patient_obj = Patient.objects.filter(id=patient_pk).first()
            search_query_name = patient_obj.patient_number if patient_obj and hasattr(patient_obj, 'patient_number') else f"patient_{patient_pk}"
        """
        # --- DYNAMIC FILENAME EXTRACTION FOR ID SEARCHES (SAFE VERSION) ---
        search_query_name = "search_result"

        if query_request.get('experiments_pdx_details_id__pdx__pdx_id'):
            pdx_pk = query_request.get('experiments_pdx_details_id__pdx__pdx_id')
            pdx_obj = Pdx.objects.filter(id=pdx_pk).first()
            search_query_name = getattr(pdx_obj, 'pdx_id', None) or f"pdx_{pdx_pk}"

        elif query_request.get('experiments_pdx_details_id__pdx__sample'):
            sample_pk = query_request.get('experiments_pdx_details_id__pdx__sample')
            sample_obj = TumorSample.objects.filter(id=sample_pk).first()
            # Safely check multiple possible field names, falling back to the primary key ID
            search_query_name = (
                getattr(sample_obj, 'sample_id', None) or
                getattr(sample_obj, 'sample_name', None) or
                getattr(sample_obj, 'name', None) or
                f"sample_{sample_pk}"
            )

        elif query_request.get('experiments_pdx_details_id__pdx__sample__patient'):
            patient_pk = query_request.get('experiments_pdx_details_id__pdx__sample__patient')
            patient_obj = Patient.objects.filter(id=patient_pk).first()
            search_query_name = (
                getattr(patient_obj, 'patient_number', None) or
                getattr(patient_obj, 'name', None) or
                f"patient_{patient_pk}"
            )
        # -----------------------------------------------------------------
        # Pass the dynamic filename into the CNV plot functions
        
        cnv_fig = process_cnv_to_fig_call(cnv_info, (53 - d_value)*(d_value+2), 270, False, 'id',filename=f"{search_query_name}_cnv_heatmap") #length, height
        cnv_fig_2 = process_cnv_to_fig_call_3(cnv_info,filename=f"{search_query_name}_cnv_details")
        """ commented by SK
        mutation_fig = mutation_expression(mut_data_queryset)
        
        context['svg_data'] = mutation_fig
        context['cnv_fig'] = cnv_fig       
        context['cnv_fig_2'] = cnv_fig_2  
        """
        # --- UPDATED HERE ---
        # 1. Capture the unique filename returned by mutation_expression
        plot_filename = mutation_expression(mut_data_queryset)
        """
        # Catch the TOO_SMALL error OR add the path to context
        if plot_filename == "TOO_SMALL":
            # Tell the template we don't have a plot, and provide the reason why
            context['plot_filename'] = None
            context['plot_error'] = "Not enough overlapping data to generate an Oncoprint heatmap (requires at least 2 samples and 2 distinct genes). Please refer to the table"

        """
        # 2. Add to context
        if plot_filename:
            context['plot_filename'] = plot_filename
            context['plot_path'] = f"pics/{plot_filename}"

        context['cnv_fig'] = cnv_fig
        context['cnv_fig_2'] = cnv_fig_2

        # Ensure active_tab is still in context after get_pdx_context/get_tumor_context/get_patient_context
        if 'active_tab' not in context:
            context['active_tab'] = self.request.GET.get('active_tab', None)
        
        return context


    def get_patient_context(self, **kwargs):
        context = super(MutationTableView, self).get_context_data(**kwargs)
        patient_id_q= self.request.GET['experiments_pdx_details_id__pdx__sample__patient'] #sample_number
        
        """
        Information info
            'patient_info':patient_info,
            'tumorSample_info':tumorSample_info,
            'clinical_info':clinical_info,
            'pdx_info':pdx_info,
            'host_type':host_type,
            'graft_site':graft_site,
            'mutations_info':mutations_info,
        """

        if Patient.objects.filter(id=patient_id_q).values():
            patient_info = Patient.objects.filter(id=patient_id_q).values()   
        else:
            return render(self.request,'pdx/searchByID.html')

        context['patient_info'] =patient_info
        
        #find  Tumour info
        tumorSample_info=Patient.objects.get(id = patient_id_q).related_samples.all()
        context['tumorSample_info']=tumorSample_info
        
        #find ClinicalSample
        sample_id_q = TumorSample.objects.filter(patient = patient_id_q).\
            values_list("id",flat=True)
        clinical_info=Clinical.objects.filter(sample_id__in=sample_id_q).values()
        context['clinical_info'] =clinical_info
        
        #find pdx_info
        pdx_info=Pdx.objects.filter(sample_id__in=sample_id_q).values()
        context['pdx_info'] =pdx_info

        # --- ADDING FILENAME DYNAMICS HERE ---
        # Get a string representation of the patient for naming
        patient_name = str(patient_id_q)

        #find pdxBiomarkers_info
        pdx_details_id=Pdx.objects.filter(sample_id__in=sample_id_q).\
        values_list("id",flat=True)
        pdxBiomarkers_info = PdxBiomarkers.objects.filter(id__in=pdx_details_id).values()
        context['pdxBiomarkers_info'] =pdxBiomarkers_info
       
       #find cnv_info
        
        cnv_info = CnvCurated.objects.filter(experiments_pdx_details_id__in=pdx_details_id).values()
        cnv_table=CnvTable(CnvCurated.objects.filter(experiments_pdx_details_id__in=pdx_details_id), prefix="1-")
        
        RequestConfig(self.request, paginate={"per_page": 150}).configure(cnv_table)
        export_format_cnv = self.request.GET.get("_exportcnv", None)
        
        if TableExport.is_valid_format(export_format_cnv):
            exporter = TableExport(export_format_cnv, cnv_table)
            return exporter.response("table.{}".format(export_format_cnv))

        context['cnv_table'] = cnv_table
        context['cnv_info'] =cnv_info
        #export_format_cnv = self.request.GET.get("_export", None)
        
        # find drug dosing info
        """
        drug_dosing_info = DrugDosing.objects.filter(drug_pdx_details_id__in=pdx_details_id).values()
        drug_dosing_table=DrugDosingTable(DrugDosing.objects.filter(drug_pdx_details_id__in=pdx_details_id), prefix="1-")
        RequestConfig(self.request, paginate={"per_page": 150}).configure(drug_dosing_table)
        export_format = self.request.GET.get("_exportdrug", None)


        if TableExport.is_valid_format(export_format):
            exporter = TableExport(export_format, drug_dosing_table)
            return exporter.response("table.{}".format(export_format))

        context['drug_dosing_table'] = drug_dosing_table
        context['drug_dosing_info'] =drug_dosing_info
        export_format = self.request.GET.get("_export", None)
        ####End of search results to display drug dosing table
        """
        
        '''
        Expressions boxplot 
        '''
       
        total_path = os.path.join(BASE_DIR, 'pdx/analysedDataset/out_sampleID.csv') 
        df = pd.read_csv(total_path)
        pkl_values=df.columns.values

        pdx_id_l=[]
        for i in pdx_info:
            pdx_id_l.append(i['pdx_id'])
            
        #match expressions details data with database gene details
        l=[]
        xaxis_l=[]
        for i in pdx_id_l:
            for j in pkl_values:
                if i in j:
                    if i not in xaxis_l:
                        xaxis_l.append(i)
                    if j not in l:
                        l.append(j)
                        
        #plot data and save offline  a2=df[gene_str].apply(np.log2).values gene_a=a2.reshape(1,len(a2))
        # Load the colorblind-safe palette
        safe_colors = px.colors.qualitative.Safe # added by SK
   
        fig_list=[]
        for j in range(0,len(l)):
            box_color = safe_colors[j % len(safe_colors)] # added by SK
            fig=go.Box(y=df[l[j]].values,name=xaxis_l[j],marker_color=box_color) # box_color added by SK)
            fig_list.append(fig)
        
        layout = go.Layout(title='Boxplot of expression profile',
        xaxis=dict(title="Sample ID"),
        yaxis=dict(title="Expression values (in counts per million (CPM))")
        )
        if (len(fig_list)>0):
            fig_expression = plot({"data": fig_list, "layout": layout}, output_type='div',filename=f"patient_{patient_id_q}_boxplot")
        else:
            fig_expression = []
       
        context['fig_expression'] =   fig_expression
        return context

      

    def get_tumor_context(self, **kwargs):
        context = super(MutationTableView, self).get_context_data(**kwargs)
        sample_id_q= self.request.GET['experiments_pdx_details_id__pdx__sample'] #sample_number
        
        """
        Information info
            'patient_info':patient_info,
            'tumorSample_info':tumorSample_info,
            'clinical_info':clinical_info,
            'pdx_info':pdx_info,
            'host_type':host_type,
            'graft_site':graft_site,
            'mutations_info':mutations_info,
        """
        #id - TumorSample
        tumorSample_info=TumorSample.objects.filter(id=sample_id_q).all()
        context['tumorSample_info'] =tumorSample_info

        #id (TumorSample) - patient_details
        patient_id_q=TumorSample.objects.filter(id=sample_id_q).values_list('patient', flat=True).get() #Patient"id" --> TumorSample"patient"
        patient_info=Patient.objects.filter(id=patient_id_q).all()
        context['patient_info'] =patient_info

        #id (TumorSample) - sample_id(clinical_details )
        clinical_info=Clinical.objects.filter(sample_id=sample_id_q).values()
        context['clinical_info'] =clinical_info

        #id - sample_id(pdx_details)
        pdx_info = Pdx.objects.filter(sample = sample_id_q).values()
        context['pdx_info'] =pdx_info
        # --- ADDING FILENAME DYNAMICS HERE ---
        sample_str = str(sample_id_q)

        pdx_details_id=Pdx.objects.filter(sample_id=sample_id_q).\
        values_list("id",flat=True)
        pdxBiomarkers_info = PdxBiomarkers.objects.filter(id__in=pdx_details_id).values()
        context['pdxBiomarkers_info'] =pdxBiomarkers_info

       #find cnv_info
        cnv_info = CnvCurated.objects.filter(experiments_pdx_details_id__in=pdx_details_id).values()
        cnv_table=CnvTable(CnvCurated.objects.filter(experiments_pdx_details_id__in=pdx_details_id), prefix="1-")
        RequestConfig(self.request, paginate={"per_page": 150}).configure(cnv_table)
        export_format = self.request.GET.get("_exportcnv", None)
        
        if TableExport.is_valid_format(export_format):
            exporter = TableExport(export_format, cnv_table)
            return exporter.response("table.{}".format(export_format))

        context['cnv_table'] = cnv_table
        context['cnv_info'] =cnv_info

        '''
        Expressions boxplot 
        '''
        total_path = os.path.join(BASE_DIR, 'pdx/analysedDataset/out_sampleID.csv')
        df= pd.read_csv(total_path)

        pkl_values=df.columns.values
        sample_id_str=str(sample_id_q)
       
        l=[]
        name_l=[]
        for i in pkl_values:
            if sample_id_str in i:
                name_l.append(i[1:])
                l.append(i)
        safe_colors = px.colors.qualitative.Safe # added by SK
        fig_list=[]
          
        for j in range(0,len(l)):
            box_color = safe_colors[j % len(safe_colors)] # added by SK
            fig=go.Box(y=df[l[j]].values,name=name_l[j],marker_color=box_color) # box_color added by shiva
            fig_list.append(fig)
        layout = go.Layout(font=dict(family="Arial"), title='Boxplot of expression profile',
        xaxis=dict(title="Sample ID"), # while search for tumor sample IDs..
        yaxis=dict(title="Expression values (in counts per million (CPM))")
        )
        if fig_list:
            fig_expression = plot({"data": fig_list, "layout": layout}, output_type='div',filename=f"sample_{sample_id_q}_boxplot")
            context['fig_expression'] =   fig_expression

        return context

    def get_pdx_context(self, **kwargs):
        context = super(MutationTableView, self).get_context_data(**kwargs)
        pdx_details_id_q= self.request.GET['experiments_pdx_details_id__pdx__pdx_id'] #pdx id number
        pdx_info= Pdx.objects.filter(id=pdx_details_id_q).values()
         
        pdxBiomarkers_info = PdxBiomarkers.objects.filter(id=pdx_details_id_q).all()
        #context['pdx_info'] =  PdxTable(pdx_info, prefix="1-")
        context['pdx_info'] =pdx_info
        context['pdxBiomarkers_info'] =pdxBiomarkers_info

        sample_id=Pdx.objects.get(id=pdx_details_id_q).sample #Pdx"sample" is the FK to TumorSample"id"
        tumorSample_info = TumorSample.objects.filter(id=sample_id).all() #single items:tumor_age_sample_collected=pdx.get(pdx_id=pdx_id_q).sample.age_sample_collected
        context['tumorSample_info'] =tumorSample_info

        #find Patient_info
        patient_id=TumorSample.objects.filter(id=sample_id).values_list('patient', flat=True).get() #Patient"id" --> TumorSample"patient"
        patient_info=Patient.objects.filter(id=patient_id).all()
        context['patient_info'] =patient_info

        #find Clinical_info
        clinicalSample_id=TumorSample.objects.filter(id=sample_id).values_list('id', flat=True).get() #Patient"id" --> TumorSample"patient"
        clinical_info=Clinical.objects.filter(sample_id=clinicalSample_id).all()
        context['clinical_info'] =clinical_info
        
        '''
        cnv table
        '''
        
        cnv_info = CnvCurated.objects.filter(experiments_pdx_details_id=pdx_details_id_q).values()
        cnv_table=CnvTable(CnvCurated.objects.filter(experiments_pdx_details_id=pdx_details_id_q), prefix="1-")
        RequestConfig(self.request, paginate={"per_page": 150}).configure(cnv_table)
        export_format = self.request.GET.get("_exportcnv", None)
        

        if TableExport.is_valid_format(export_format):
            exporter = TableExport(export_format, cnv_table)
            return exporter.response("table.{}".format(export_format))

        context['cnv_table'] = cnv_table
        context['cnv_info'] =cnv_info
	
	
        '''
        drug dosing table
        '''
        drug_dosing_info = DrugDosing.objects.filter(drug_pdx_details_id=pdx_details_id_q).values()
        drug_dosing_table=DrugDosingTable(DrugDosing.objects.filter(drug_pdx_details_id=pdx_details_id_q), prefix="1-")
        RequestConfig(self.request, paginate={"per_page": 150}).configure(drug_dosing_table)
        export_format = self.request.GET.get("_exportdrug", None)


        if TableExport.is_valid_format(export_format):
            exporter = TableExport(export_format, drug_dosing_table)
            return exporter.response("table.{}".format(export_format))

        context['drug_dosing_table'] = drug_dosing_table
        context['drug_dosing_info'] =drug_dosing_info
        # --- DYNAMIC FILENAMES FOR EXPRESSION BOXPLOT & LINE PLOTS ---
        pdx_id_q_str = str(pdx_details_id_q)

        '''
        Expressions boxplot 
        '''
        total_path = os.path.join(BASE_DIR, 'pdx/analysedDataset/out_pdxID.csv')
        df = pd.read_csv(total_path)
       
        pdx_details_id_A=df.columns.values
        pdx_id_q_str=str(pdx_details_id_q)
        sample_id_str=str(sample_id)
        if pdx_id_q_str in pdx_details_id_A:
            y=list(df[pdx_id_q_str])
            d={}
            d[sample_id_str]=y
            #fig = px.box(d)
            fig = px.box(d, color_discrete_sequence=px.colors.qualitative.Safe) # added by SK
            fig.update_layout(font=dict(family="Arial"), title='Boxplot of expression profile',xaxis_title='Sample ID',
                yaxis_title="Expression values (in counts per million (CPM))",)
            fig_expression = plot(fig,output_type='div', filename=f"PDX_{pdx_id_q_str}_boxplot")
            context['fig_expression'] = fig_expression
            context['sample_id_str']=sample_id_str

        '''
        Expressions line plots
        '''
        total_path = os.path.join(BASE_DIR, 'pdx/analysedDataset/tumor_volume_data_for_5pdx_lines_to_upload.csv')
        
        df = pd.read_csv(total_path)
        pdx_id_q_int= int(pdx_details_id_q)
        if pdx_id_q_int in df['tv_pdx_details_id'].unique():
            df = df[(df['tv_pdx_details_id'] == pdx_id_q_int)]
            pdxID = str(df['pdx_id'].unique()[0])
            fig = px.line(df,x = "time", y ="volume",color_discrete_sequence=px.colors.qualitative.Safe, color="replicate",facet_col="drug",facet_col_wrap=2,width=1000,height=1000, labels={"time": "Time (days)", "volume": "Volume (mm\N{SUPERSCRIPT THREE})","replicate":"Replicates"},title="<b>Tumour volume data of  " +pdxID+"</b>")
            fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
            fig.update_layout(font=dict(family="Arial"), title={'y':0.98,'x':0.5,'xanchor': 'center','yanchor': 'top','font_color':"black"})
            fig_expression2 = plot(fig, output_type="div", filename=f"PDX_{pdxID}_tumor_volume_lineplot")
            context['fig_expression2'] = fig_expression2
        return context

def get_all_gene_names():
    """
    Get all unique gene names from both gene_details_merged and gene_details tables.
    Returns a sorted list of gene names.
    """
    gene_names_set = set()
    # Get from merged table
    for gene in Gene_Details.objects.all():
        if gene.gene_name:
            gene_names_set.add(gene.gene_name)
    # Get from all table (excluding duplicates from merged)
    merged_symbols = set(Gene_Details.objects.values_list('gene_symbol', flat=True))
    for gene in Gene_Details_All.objects.exclude(gene_symbol__in=merged_symbols):
        if gene.gene_name:
            gene_names_set.add(gene.gene_name)
    gene_names_list = list(gene_names_set)
    gene_names_list.sort()
    return gene_names_list

geneNames = Gene_Details.objects.all()
# Lazy evaluation to avoid database queries at module import time (breaks tests)
_newGeneNames_ex_cache = None

def get_newGeneNames_ex():
    """Lazy getter for newGeneNames_ex to avoid module-level database queries"""
    global _newGeneNames_ex_cache
    if _newGeneNames_ex_cache is None:
        _newGeneNames_ex_cache = get_all_gene_names()
    return _newGeneNames_ex_cache

def get_gene_info(gene_symbol):
    """
    Get gene information, trying gene_details_merged first, then falling back to gene_details.
    Returns a list of dictionaries or empty list.
    """
    # Try gene_details_merged first (has expression data)
    gene_info = Gene_Details.objects.filter(gene_symbol=gene_symbol).values()
    if len(gene_info) > 0:
        return list(gene_info)
    
    # Fallback to gene_details (all genes)
    gene_info = Gene_Details_All.objects.filter(gene_symbol=gene_symbol).values()
    return list(gene_info)

def get_go_process(gene_info):
    """
    Safely extract and process go_process from gene_info.
    Returns a list of capitalized GO process terms, or empty list if not available.
    """
    if gene_info and len(gene_info) > 0 and gene_info[0]['go_process']:
        try:
            go_process = str(gene_info[0]['go_process'], 'utf-8')
            go_process_n = go_process.split("|")
            #Capitalize, remove edge whitespace, and drop empty strings
            go_process_n = [i.strip() for i in go_process_n if i.strip()]
            # Remove duplicates while preserving the original sequence order
            unique_go_process = list(dict.fromkeys(go_process_n))
            return unique_go_process
            #go_process_n = [i.capitalize() for i in go_process_n] commented by SK
            #return go_process_n
        except (TypeError, ValueError, AttributeError):
            return []
    return []

#search by Genes
def searchByGene(request):
    if 'term' in request.GET:
        term = request.GET.get('term')
        # Search in gene_details_merged first
        qs1 = Gene_Details.objects.filter(
            Q(gene_name__icontains=term) | Q(gene_symbol__icontains=term)
        )[:10]
        # Also search in gene_details for genes not in merged table
        merged_symbols = Gene_Details.objects.values_list('gene_symbol', flat=True)
        qs2 = Gene_Details_All.objects.filter(
            Q(gene_name__icontains=term) | Q(gene_symbol__icontains=term)
        ).exclude(gene_symbol__in=merged_symbols)[:10]
        
        titles = list()
        for product in qs1:
            titles.append(product.gene_symbol or product.gene_name)
        for product in qs2:
            titles.append(product.gene_symbol or product.gene_name)
        
        # Remove duplicates and limit to 10
        titles = sorted(list(set(titles)))[:10]
        return JsonResponse(titles, safe=False)
    #consequence= Mutation.objects.values_list('consequence',flat=True).distinct()
    #cnv_call_l = list(CnvCurated.objects.values_list('cnv_call',flat=True).distinct())
    ## Added by SK
    #-----------------------
    raw_consequences = Mutation.objects.exclude(consequence__isnull=True).exclude(consequence__exact='').values_list('consequence', flat=True).distinct()

    # Create a list of dictionaries with both the raw value and formatted display value
    consequence = [
        {
            'raw': val,
            'display': val.replace('_', ' ').capitalize().replace('Gsr', 'GSR')
        }
        for val in raw_consequences
    ]
    
    raw_cnv_calls = CnvCurated.objects.exclude(cnv_call__isnull=True).exclude(cnv_call__exact='').values_list('cnv_call', flat=True).distinct()

    # A mapping dictionary to explicitly set the exact formatting you want
    cnv_format_map = {
        "homdel": "Homdel",
        "homodel": "Homdel", # Added both spellings just in case!
        "loss": "Loss",
        "gain": "Gain",
        "gain-high": "Gain-High",
        "GSR": "GSR"
    }

    cnv_call_l = []
    seen_displays = set() #<-- 1. new tracker set to catch duplicates display
    for val in raw_cnv_calls:
        # .strip().lower() cleans up things like 'Gain\r' or ' loss ' so the map catches it
        clean_val = val.strip().lower()

        # Look it up in our map, or fallback to standard capitalization
        display = cnv_format_map.get(clean_val, clean_val.capitalize())
        display = display.replace('Gsr','GSR')
        # <--- 2. THE DUPLICATE CHECK --->
        # Only add to the list if we haven't seen this display name yet
        if display not in seen_displays:
            cnv_call_l.append({
                'raw': val,       # Keep the raw database string safe
                'display': display # What the user sees
            })
            seen_displays.add(display) # Mark this word as "seen"
    # ---------------------------------

  
    context={ 
        'consequence':consequence,
        'cnv_call':cnv_call_l,
        'geneNames':get_newGeneNames_ex()
        
    }
    return render(request,'pdx/searchByGene.html',context)


def geneResult(request):
   
    # CNV search window 
    if('cnv_call' in request.GET): 
        if (len(request.GET["gene"])!=0 and request.GET["cnv_call"]=='--Select CNV Calls--'):
            #gene only
            gene = request.GET["gene"]
            gene_info = get_gene_info(gene)
            
            if len(gene_info) == 0: 
                return render(request,'pdx/error.html')

            go_process_n = get_go_process(gene_info)
            
            cnv_info = CnvCurated.objects.filter(gene_symbol = gene).values()
            cnv_fig = process_cnv_to_fig_call(cnv_info, 250, (51-len(cnv_info))*len(cnv_info), True, 'gene', filename=f"{gene}_cnv_heatmap")
            cnv_fig_2 = process_cnv_to_fig_call_2(cnv_info, (58-len(cnv_info))*(len(cnv_info)+4), 250,filename=f"{gene}_cnv_details")
            cnv_table=CnvTable(CnvCurated.objects.filter(gene_symbol = gene), prefix="1-")

            mutations_info = Mutation.objects.filter(gene_symbol = gene).values()
            mutation_heatmap = mutation_expression_2(mutations_info)
            mutations_table = MutationTable(Mutation.objects.filter(gene_symbol = gene),prefix="1-")

            RequestConfig(request, paginate={"per_page": 150}).configure(cnv_table)
            export_format_cnv = request.GET.get("_exportcnv", None)
            if TableExport.is_valid_format(export_format_cnv):
                exporter = TableExport(export_format_cnv, cnv_table)
                return exporter.response("table.{}".format(export_format_cnv))

            RequestConfig(request, paginate={"per_page": 150}).configure(mutations_table)
            export_format = request.GET.get("_exportmutations", None)
            if TableExport.is_valid_format(export_format):
                exporter = TableExport(export_format, mutations_table)
                return exporter.response("table.{}".format(export_format))

            fig_expression,no_expression = getExpression(gene, filename=f"{gene}_expression_profile")
        
            context={
            'mutations_info':mutations_info,
            'cnv_table':cnv_table,
            'mutations_table':mutations_table,
            'fig_expression':fig_expression,
            'no_expression':no_expression,
            'gene_str':gene,
            'gene_info':gene_info,
            'go_process':go_process_n,
            'mutation_heatmap': mutation_heatmap,
            'cnv_heatmap': cnv_fig,
            'cnv_heatmap_2': cnv_fig_2,
            'active_tab': request.GET.get('active_tab', None),
            }
            #return render(request,'pdx/geneResult.html',context)
            return render_with_ajax_check(request, 'pdx/geneResult.html', context)
   

        elif( len(request.GET["gene"])!=0 and request.GET["cnv_call"]!='--Select CNV Calls--'):
            #cnv + gene
            gene_q = request.GET["gene"]
            cnv_call_q=str(request.GET["cnv_call"]).strip() 
            mutations_info = Mutation.objects.filter(gene_symbol = gene_q).values()
            mutation_heatmap = mutation_expression_2(mutations_info)
            
            gene_info = get_gene_info(gene_q)
            
            if len(gene_info) == 0:
                return render(request,'pdx/error.html')
            
            go_process_n = get_go_process(gene_info)

            if cnv_call_q=='gain':
                cnv_table=CnvTable(CnvCurated.objects.filter(Q(cnv_call = 'gain\r', gene_symbol = gene_q)), prefix="1-")
                cnv_info = CnvCurated.objects.filter(Q(cnv_call = 'gain\r', gene_symbol = gene_q)).values()
            else:
                cnv_table=CnvTable(CnvCurated.objects.filter(Q(cnv_call__startswith = cnv_call_q, gene_symbol = gene_q)), prefix="1-")
                cnv_info = CnvCurated.objects.filter(Q(cnv_call__startswith = cnv_call_q, gene_symbol = gene_q)).values()
            
            # Generate the CNV Heatmap with proper dimensions
            # When reversed=True, width and height parameters are swapped in the function
            # For reversed plot: x-axis = samples, y-axis = genes
            # So: width param → becomes actual height (for y-axis/genes), height param → becomes actual width (for x-axis/samples)
            num_genes = len(cnv_info.values_list('gene_symbol', flat=True).distinct())
            num_samples = len(cnv_info.values_list('experiments_pdx_details_id', flat=True).distinct())
            width_calc = max(400, num_genes * 50)  # This becomes actual height (for y-axis/genes)
            height_calc = max(800, num_samples * 15)  # This becomes actual width (for x-axis/samples)
            cnv_fig = process_cnv_to_fig_call(cnv_info, width_calc, height_calc, True, 'gene', filename=f"{gene_q}_{cnv_call_q}_cnv_heatmap")
            cnv_fig_2 = process_cnv_to_fig_call_2(cnv_info, 1000, max(250, num_genes * 50), filename=f"{gene_q}_{cnv_call_q}_cnv_details")

            RequestConfig(request, paginate={"per_page": 150}).configure(cnv_table)
            export_format_cnv = request.GET.get("_exportcnv", None)
            if TableExport.is_valid_format(export_format_cnv):
                exporter = TableExport(export_format_cnv, cnv_table)
                return exporter.response("table.{}".format(export_format_cnv))
            
            mutations_table = MutationTable(Mutation.objects.filter(gene_symbol = gene_q),prefix="1-")
        
            RequestConfig(request, paginate={"per_page": 150}).configure(mutations_table)
            export_format = request.GET.get("_exportmutations", None)
            if TableExport.is_valid_format(export_format):
                exporter = TableExport(export_format, mutations_table)
                return exporter.response("table.{}".format(export_format))
           
            fig_expression, no_expression = getExpression(gene_q, filename=f"{gene_q}_expression_profile")
            
            context={
            'mutations_info':mutations_info,
            'cnv_table':cnv_table,
            'mutations_table':mutations_table,
            'fig_expression':fig_expression,
            'no_expression':no_expression,
            'gene_str':gene_q,
            'gene_info':gene_info,
            'go_process':go_process_n,
            'mutation_heatmap': mutation_heatmap,
            'cnv_heatmap': cnv_fig,
            'cnv_heatmap_2': cnv_fig_2,
            'active_tab': request.GET.get('active_tab', None),
            }

            #return render(request,'pdx/geneResult.html',context)
            return render_with_ajax_check(request, 'pdx/geneResult.html', context)
        
        elif(len(request.GET["gene"])==0  ):
            #CNV only

            if (request.GET["cnv_call"]=='--Select CNV Calls--'):
                return render(request,'pdx/error.html')

            cnv_call_q=str(request.GET["cnv_call"]).strip()
            if cnv_call_q=='gain':
                cnv_table=CnvTable(CnvCurated.objects.filter(cnv_call = 'gain\r'), prefix="1-")
                cnv_info = CnvCurated.objects.filter(cnv_call = 'gain\r').values()
                
            else:
                cnv_table=CnvTable(CnvCurated.objects.filter(Q(cnv_call__startswith = cnv_call_q)), prefix="1-")
                cnv_info = CnvCurated.objects.filter(Q(cnv_call__startswith = cnv_call_q)).values()
            
            # Generate the CNV Heatmap of all samples by selected Call type
            d_value = len(cnv_info.values_list('gene_symbol', flat=True).distinct())
            # When reversed=True, width and height parameters are swapped in the function (line 1173)
            # For reversed plot: x-axis = samples, y-axis = genes
            # So: width param → becomes actual height (for y-axis/genes), height param → becomes actual width (for x-axis/samples)
            num_samples = len(cnv_info.values_list('experiments_pdx_details_id', flat=True).distinct())
            width_calc = max(400, d_value * 50)  # This becomes actual height (for y-axis/genes)
            height_calc = max(800, num_samples * 15)  # This becomes actual width (for x-axis/samples)
            cnv_fig = process_cnv_to_fig_call(cnv_info, width_calc, height_calc, True, 'gene', filename=f"{cnv_call_q}_cnv_heatmap")
            cnv_fig_2 = process_cnv_to_fig_call_2(cnv_info, 1000, max(250, d_value * 50),filename=f"{cnv_call_q}_cnv_details")
             
            RequestConfig(request, paginate={"per_page": 150}).configure(cnv_table)
            export_format_cnv = request.GET.get("_exportcnv", None)
            
            if TableExport.is_valid_format(export_format_cnv):
                exporter = TableExport(export_format_cnv, cnv_table)
                return exporter.response("table.{}".format(export_format_cnv))
            
            context={
            'cnv_table': cnv_table,
            'cnv_fig': cnv_fig,
            'cnv_fig_2': cnv_fig_2,
            }

            #return render(request,'pdx/cnvResult.html',context)
            return render_with_ajax_check(request, 'pdx/cnvResult.html', context)

    elif ('mutations' in request.GET ) :
        if ( len(request.GET["gene"])==0 and request.GET["mutations"]!='--Select Mutations--'):
     
            #only mutations consequence -- (request.GET["mutations" != 'Search By Mutations Type')
            mutations=request.GET["mutations"]

            mutations_info = Mutation.objects.filter(consequence = mutations).values()
            # 1. Capture the new unique filename added by SK
            plot_name = mutation_expression_default(mutations_info, mutations)

            mutations_table = MutationTable(Mutation.objects.filter(consequence = mutations),prefix="1-")
            mutation_heatmap = mutation_expression_default(mutations_info, mutations)
        
            RequestConfig(request, paginate={"per_page": 150}).configure(mutations_table)
            export_format = request.GET.get("_exportmutations", None)
            if TableExport.is_valid_format(export_format):
                exporter = TableExport(export_format, mutations_table)
                return exporter.response("table.{}".format(export_format))
            
            # 2. Bulding context with dynamic paths..
            context={
            'mutations_info': mutations_info,
            'mutations_table': mutations_table,    
            #'mutation_heatmap': mutation_heatmap,
            'mutation_heatmap': plot_name, # This acts as your filename
            'plot_filename': plot_name,
            'plot_path': f"pics/{plot_name}" if plot_name else ""
            }
            #return render(request,'pdx/mutationResult.html',context) 
            return render_with_ajax_check(request, 'pdx/mutationResult.html', context)
       
        elif (len(request.GET["gene"])!=0 and request.GET["mutations"]!='--Select Mutations--'):
            #both mutations + gene
            mutations=request.GET["mutations"]
            gene_q=request.GET["gene"]
            gene_str=str(gene_q)

            gene_info = get_gene_info(gene_q)
            
            if len(gene_info) == 0:
                return render(request,'pdx/error.html')
            
            go_process_n = get_go_process(gene_info)

            mutations_info=Mutation.objects.filter(consequence = mutations,gene_symbol=gene_q).values()
            mutations_table = MutationTable(Mutation.objects.filter(consequence = mutations,gene_symbol=gene_q),prefix="1-")
            mutation_heatmap = mutation_expression_2(mutations_info)
            cnv_table = CnvTable(CnvCurated.objects.filter(gene_symbol=gene_q),prefix="1-") 
            
            # For this page: only use the CNV heatmap 
            cnv_info = CnvCurated.objects.filter(gene_symbol=gene_q).values()
            cnv_fig = process_cnv_to_fig_call(cnv_info, 300, (58-len(cnv_info))*(len(cnv_info)), True, 'gene', filename=f"{gene_q}_cnv_heatmap")
            cnv_fig_2 = process_cnv_to_fig_call_2(cnv_info, (58-len(cnv_info))*(len(cnv_info)+4), 250, filename=f"{gene_q}_cnv_details")
            
            RequestConfig(request, paginate={"per_page": 150}).configure(cnv_table)
            export_format_cnv = request.GET.get("_exportcnv", None)
            if TableExport.is_valid_format(export_format_cnv):
                exporterCnv = TableExport(export_format_cnv, cnv_table)
                return exporterCnv.response("table.{}".format(export_format_cnv))
            
            RequestConfig(request, paginate={"per_page": 150}).configure(mutations_table)
            export_format = request.GET.get("_exportmutations", None)
            if TableExport.is_valid_format(export_format):
                exporter = TableExport(export_format, mutations_table)
                return exporter.response("table.{}".format(export_format))

            fig_expression, no_expression = getExpression(gene_q, filename=f"{gene_q}_expression_profile")

            context={
            'mutations_info':mutations_info,
            'cnv_table':cnv_table,
            'mutations_table':mutations_table,
            'fig_expression':fig_expression,
            'no_expression':no_expression,
            'gene_str':gene_str,
            'gene_info':gene_info,
            'go_process':go_process_n,
            'mutation_heatmap': mutation_heatmap,
            'cnv_heatmap': cnv_fig,
            'cnv_heatmap_2': cnv_fig_2,
            'active_tab': request.GET.get('active_tab', None),
            }

            #return render(request,'pdx/geneResult.html',context)
            return render_with_ajax_check(request, 'pdx/geneResult.html', context)

            
        elif (len(request.GET["gene"])!=0 and request.GET["mutations"]=='--Select Mutations--'):
            #gene only 
            gene = request.GET["gene"]
            gene_info = get_gene_info(gene)
            
            if len(gene_info) == 0: 
                return render(request,'pdx/error.html')
            
            go_process_n = get_go_process(gene_info)
            
            cnv_info = CnvCurated.objects.filter(gene_symbol = gene).values()
            cnv_fig = process_cnv_to_fig_call(cnv_info, 300, (58-len(cnv_info))*(len(cnv_info)), True, 'gene', filename=f"{gene}_cnv_heatmap")
            cnv_fig_2 = process_cnv_to_fig_call_2(cnv_info, (58-len(cnv_info))*(len(cnv_info)+4), 250, filename=f"{gene}_cnv_details")
            #cnv_fig = process_cnv_to_fig(cnv_info, 280, (51-len(cnv_info))*len(cnv_info))
            cnv_table=CnvTable(CnvCurated.objects.filter(gene_symbol = gene), prefix="1-")
            
            mutations_info = Mutation.objects.filter(gene_symbol = gene).values()
            mutation_heatmap = mutation_expression_2(mutations_info)
            mutations_table = MutationTable(Mutation.objects.filter(gene_symbol = gene),prefix="1-")

            RequestConfig(request, paginate={"per_page": 150}).configure(cnv_table)
            export_format_cnv = request.GET.get("_exportcnv", None)
            if TableExport.is_valid_format(export_format_cnv):
                exporter = TableExport(export_format_cnv, cnv_table)
                return exporter.response("table.{}".format(export_format_cnv))

            RequestConfig(request, paginate={"per_page": 150}).configure(mutations_table)
            export_format = request.GET.get("_exportmutations", None)
            if TableExport.is_valid_format(export_format):
                exporter = TableExport(export_format, mutations_table)
                return exporter.response("table.{}".format(export_format))
            
            fig_expression, no_expression = getExpression(gene, filename=f"{gene}_expression_profile")
            context={
            'mutations_info':mutations_info,
            'cnv_table':cnv_table,
            'mutations_table':mutations_table,
            'fig_expression':fig_expression,
            'no_expression':no_expression,
            'gene_str':gene,
            'gene_info':gene_info,
            'go_process':go_process_n,
            'mutation_heatmap': mutation_heatmap,
            'cnv_heatmap': cnv_fig,
            'cnv_heatmap_2': cnv_fig_2,
            'active_tab': request.GET.get('active_tab', None),
            }
            #return render(request,'pdx/geneResult.html',context)
            return render_with_ajax_check(request, 'pdx/geneResult.html', context)
        else:
            return render(request,'pdx/error.html')

    else:
        return render(request,'pdx/error.html')


## For 'Search by mutation' Page
def mutation_expression_default(mutations_info, mut_type):
    #if len(mutations_info) == 0:
    #    return "TOO_SMALL"

    # --- FIX 1: Dynamic Cleaning ---
    # Keep the full string for the title, but clean the mutation type for the plot markers
    title_str = "Heatmap of sample and genes with the alteration type: " + mut_type
    mut_type_clean = str(mut_type).split(',')[0].strip()

    data_ls = []
    for item in mutations_info:
        pdx_bio_id = item['experiments_pdx_details_id']
        biomakers = PdxBiomarkers.objects.filter(id=pdx_bio_id)
        biomaker = biomakers.get()

        biomaker_pdx_id = biomaker.pdx.pdx_id

        # Inject the clean base name (e.g., 'inframe_insertion') into the data
        #tuple = (biomaker_pdx_id, item['gene_symbol'], mut_type_clean)
        # Inject the RAW combination name (mut_type) into the data, NOT mut_type_clean! added by SK
        # This ensures the dataframe and the final legend contain the exact search string.
        tuple = (biomaker_pdx_id, item['gene_symbol'], mut_type)
        if tuple not in data_ls:
            data_ls.append(tuple)

    df = pd.DataFrame(data_ls, columns=['sample ID','gene','consequence'])
    # --- ADD THIS LINE: The Semicolon Fix ---
    # Hide the commas from pyoncoprint so combinations map to a single solid color
    df['consequence'] = df['consequence'].apply(lambda x: str(x).replace(',', ';') if pd.notnull(x) else x)
    df_3d = df.pivot_table(index='sample ID', columns='gene', values='consequence', aggfunc=','.join)

    # --- FIX 2: Standardized Matrix Shape Check ---
    # Replaced 'if num_rows <= 3' with our robust 2x2 matrix check
    #if df_3d.shape[0] < 2 or df_3d.shape[1] < 2:
    #    return "TOO_SMALL"

    occur_mutation_ls = df['consequence'].unique()

    # Customize the figure size
    figsize = [13, 7]
    if mut_type_clean == "missense_variant":
        figsize = [27, 12]

    # --- FIX 3: Removed duplicate pyoncoprint calls here ---
    # (Your draw_oncoprint function already handles the heavy lifting perfectly!)

    current_time = int(time.time())
    unique_filename = f"default_mutation_{current_time}.png"
    save_path = f"static/pics/{unique_filename}"

    # Pass the unique save_path to your centralized drawing function
    draw_oncoprint(df_3d, occur_mutation_ls, topplot=False, figsize=figsize,
                   figtitle=save_path, change_leg=True)

    return unique_filename
"""
def mutation_expression_default(mutations_info, mut_type):
    if len(mutations_info) == 0:
        return
    name_correction_map = {
    "missense_variant,splice_region_variant": "missense(splice_region) variant",
    "frameshift_variant,splice_region_variant": "frameshift(splice_region) variant)", 
    "inframe_insertion,splice_region_variant": "inframe insertion(splice_region variant)", 
    "splice_donor_variant,non_coding_transcript_variant": "splice_donor(non_code_transcript) variant", 
    }
    
    title_str = "Heatmap of sample and genes with the alteration type: " + mut_type
    if mut_type in name_correction_map:
        mut_type = name_correction_map[mut_type]
        
    data_ls = []
    for item in mutations_info:        
        pdx_bio_id = item['experiments_pdx_details_id']
        biomakers = PdxBiomarkers.objects.filter(id=pdx_bio_id)
        biomaker = biomakers.get()

        biomaker_pdx_id = biomaker.pdx.pdx_id
        tuple = (biomaker_pdx_id, item['gene_symbol'], mut_type)
        if tuple not in data_ls:
            data_ls.append(tuple)
    
    df = pd.DataFrame(data_ls,columns=['sample ID','gene','consequence'])
     
    df_3d = df.pivot_table(index = 'sample ID',columns ='gene',values = 'consequence', aggfunc=','.join)
    
    # Print the size
    num_rows, num_columns = df_3d.shape
    if num_rows <= 3:
        return None # none added by SK
    occur_mutation_ls = df['consequence'].unique() # Get the distinct values in mutation, to add a mask on the legend   
    
    # Customize the figure size
    figsize=[13, 7]
    if mut_type == "missense_variant":
        figsize = [27, 12]
        
    # Marker for occurred variant types
    mutation_markers = {mut_type: mutation_markers_origin[mut_type]}
    op = pyoncoprint.OncoPrint(df_3d)  
    fig, axes = op.oncoprint(mutation_markers, figsize=figsize, gap=[0.1, 0.1], gene_sort_method='unsorted', 
                             sample_sort_method='unsorted',title = title_str, 
                             ratio_template="{0:.1%}", legend = True, topplot = False, rightplot = True) 
    fig.patch.set_facecolor('white')
    
    # svg_file = BytesIO()
    # plt.savefig(svg_file, format='svg')     # save the file to io.BytesIO
    # svg_file.seek(0)
    # svg_data = svg_file.getvalue().decode() # retreive the saved data
    # svg_data = '<svg' + svg_data.split('<svg')[1] 
    # return svg_data
    # commented by SK
    #plt.savefig('static/pics/default_mutation.png')
    #return None
    
     # --- NEW DYNAMIC FILENAME LOGIC ---
    #import time
    current_time = int(time.time())
    unique_filename = f"default_mutation_{current_time}.png"
    save_path = f"static/pics/{unique_filename}"

    # Pass the unique save_path to draw_oncoprint via 'figtitle'
    draw_oncoprint(df_3d, df['consequence'].unique(), topplot=False, figsize=[13, 7],
                   figtitle=save_path, change_leg=True)

    # CRITICAL: Return the filename for the view to use
    return unique_filename
"""
 

def getExpression(gene, filename="expression_profile"):
    heatmap_df= pd.DataFrame()
    fig_expression=''
    no_expression=''
    
    total_path = os.path.join(BASE_DIR, 'pdx/analysedDataset/gene_heatmap.csv')
    sample_gene_df = pd.read_csv(total_path)
    newGeneNames=sample_gene_df.columns.tolist() #total gene list with expression value
    newGeneNames = newGeneNames[1:]

    if gene in newGeneNames:
        sample_gene_df['sample_name']=sample_gene_df['sample_name'].map(lambda x:str(x)[1:])
        currentSamples=sample_gene_df['sample_name'].values.tolist()
        sample_gene_df.set_index(['sample_name'],inplace=True)
        heatmap_df[gene] = sample_gene_df[gene]
        sqlAr = "SELECT p.id, pb.id, p.pdx_id, pb.markers_ar, pb.markers_psa, pb.markers_psma, pb.markers_ne, pb.markers_erg FROM  pdx_biomarkers pb, pdx_details p where p.id=pb.id and p.pdx_id in (%s)" % (
        ','.join(['%s'] * len(currentSamples)))
        cur = connection.cursor()
        cur.execute(sqlAr, currentSamples)

        #names = [x[0] for x in cur.description]
        names=['id','id','pdx_id','AR','PSA','PSMA','NE','ERG']
        rows = cur.fetchall()
        
        arDf = pd.DataFrame(rows, columns=names)
        arDf.set_index(['pdx_id'],inplace=True)
        
        arDf=arDf.drop(columns = ['id','id'])
        arDfstr_list=arDf.values.tolist()
        arDf=arDf.replace({"Y":20,"N":-3})
        fig = make_subplots(1, 2, column_widths=[0.4, 0.6], shared_yaxes=True)
        
        fig.add_trace(go.Heatmap(
                        z=arDf.values.tolist(),
                        x=arDf.columns.tolist() ,
                        y=arDf.index,
                        text=arDfstr_list,
                        hovertemplate='Sample Name: %{y}<br> %{x} : %{text}',
                        colorscale='Cividis',
                        name='', xgap=2,ygap =2), 1, 1)
        
                        
        fig.add_trace(go.Heatmap(
                        z=heatmap_df.values.tolist(),
                        x=heatmap_df.columns.tolist(),
                        y=heatmap_df.index.tolist(),
                        hovertemplate='Gene Name: %{x} <br>Sample Name: %{y}<br>Gene Expression Value: %{z:.3f}<extra></extra>',
                        #Setting the heatmap color
                        colorscale=[[0.0, "rgb(49,54,149)"],
                                    [0.1111111111111111, "rgb(69,117,180)"],
                                    [0.2222222222222222, "rgb(116,173,209)"],
                                    [0.3333333333333333, "rgb(171,217,233)"],
                                    [0.4444444444444444, "rgb(224,243,248)"],
                                    [0.5555555555555556, "rgb(254,224,144)"],
                                    [0.6666666666666666, "rgb(253,174,97)"],
                                    [0.7777777777777778, "rgb(244,109,67)"],
                                    [0.8888888888888888, "rgb(215,48,39)"],
                                    [1.0, "rgb(165,0,38)"]],
                        colorbar=dict(title='Counts per Million'),
                        name=''), 1, 2)
        fig.update_layout(width=700, height=700, autosize=False)
        fig.update_layout(yaxis=dict(title_text="Sample ID", title_standoff=25),)
        fig.update_layout(yaxis_nticks=len(currentSamples))
        #Hiding the colorscale of AR types
        fig.data[0].showscale = False
        fig.update_xaxes(title_text="Biomarkers", row=1, col=1)
        fig.update_xaxes(title_text="Gene Expression (in counts per million (CPM))", row=1, col=2)

        fig_expression = plot(fig,output_type='div', filename=filename)
    else: 
        no_expression = ('No valid expression profile available for '+ gene)
    return fig_expression, no_expression




# Updated By: Zhihan /SK
# Main functions for generating the Mutation and the CNV plots
    
# Generate Oncoprint Heatmap for the pdx table of Mutations
def mutation_expression(queryset):  
    if len(queryset) == 0:
        return
    
    data_ls = []
    tuple_ls = []
    for item in queryset:
        pdx_bio_id = item.experiments_pdx_details.id
        biomakers = PdxBiomarkers.objects.filter(id=pdx_bio_id)
        biomaker = biomakers.get()
        biomaker_pdx_id = biomaker.pdx.pdx_id

        # tuple = (
        #     biomaker_pdx_id, item.gene_symbol, item.total_read_depth, item.alternate_allele_frequency,  item.consequence,
        #     item.exon, item.gnomad_af, item.cadd_phred, item.clinvar_clinsig, item.experiments_platform)

        tuple = (biomaker_pdx_id, item.gene_symbol, item.consequence)
        if tuple not in data_ls:
            data_ls.append(tuple)

    df = pd.DataFrame(data_ls,columns=['sample ID','gene','consequence'])
    """ commented by SK and updated with new code below..
    df.replace("missense_variant,splice_region_variant", "missense(splice_region) variant", inplace=True)
    df.replace("frameshift_variant,splice_region_variant", "frameshift(splice_region) variant)", inplace=True)
    df.replace("inframe_insertion,splice_region_variant", "inframe insertion(splice_region variant)", inplace=True)
    df.replace("splice_donor_variant,non_coding_transcript_variant", "splice_donor(non_code_transcript) variant", inplace=True)
    """
    # Dynamically grab the first mutation type before the comma for the plot
    #df['consequence'] = df['consequence'].apply(lambda x: str(x).split(',')[0].strip() if pd.notnull(x) and x != '' else x)
    df['consequence'] = df['consequence'].apply(lambda x: str(x).replace(',', ';') if pd.notnull(x) else x)
    df_3d = df.pivot_table(index = 'sample ID',columns ='gene',values = 'consequence', aggfunc=','.join) 
    occur_mutation_ls = df['consequence'].unique() # Get the distinct values in mutation, to add a mask on the legend
    """ commented by SK
    mutation_expression = draw_oncoprint(df_3d, occur_mutation_ls, topplot = True, figsize = [13, 6], 
                                         figtitle = 'static/pics/SampleId_mutation.png', change_leg = True)
    return mutation_expression
    """
    # --- ADD THIS SAFETY CHECK ---
    # Heatmaps/Oncoprints generally need at least a 2x2 matrix to avoid clustering crashes.
    # If we have less than 2 samples OR less than 2 genes, abort the plot.
    #if df_3d.shape[0] < 2 or df_3d.shape[1] < 2:
    #    return "TOO_SMALL"
    # -----------------------------

    # --- NEW DYNAMIC FILENAME LOGIC ADDED BY SK ---
    current_time = int(time.time())
    unique_filename = f"sample_mutation_{current_time}.png"
    save_path = f"static/pics/{unique_filename}"
    # Pass the unique save path to the drawing function
    # Note: assuming draw_oncoprint uses the 'figtitle' argument to plt.savefig()
    draw_oncoprint(df_3d, occur_mutation_ls, topplot=True, figsize=[13, 6],
                   figtitle=save_path, change_leg=True)

    # RETURN the unique filename so the view can catch it
    return unique_filename

    

def mutation_expression_2(mutations_info):
    if len(mutations_info) == 0:
        return
    
    data_ls = []
    for item in mutations_info:        
        pdx_bio_id = item['experiments_pdx_details_id']
        biomakers = PdxBiomarkers.objects.filter(id=pdx_bio_id)
        biomaker = biomakers.get()

        biomaker_pdx_id = biomaker.pdx.pdx_id
        tuple = (biomaker_pdx_id, item['gene_symbol'], item['consequence'])
        if tuple not in data_ls:
            data_ls.append(tuple)
            
    df = pd.DataFrame(data_ls,columns=['sample ID','gene','consequence'])
    """ commented by SK and upated this with new code below..
    df.replace("missense_variant,splice_region_variant", "missense(splice_region) variant", inplace=True)
    df.replace("frameshift_variant,splice_region_variant", "frameshift(splice_region) variant)", inplace=True)
    df.replace("inframe_insertion,splice_region_variant", "inframe insertion(splice_region variant)", inplace=True)
    df.replace("splice_donor_variant,non_coding_transcript_variant", "splice_donor(non_code_transcript) variant", inplace=True)
    """
    # Dynamically grab the first mutation type before the comma for the plot
    #df['consequence'] = df['consequence'].apply(lambda x: str(x).split(',')[0].strip() if pd.notnull(x) and x != '' else x)
    df['consequence'] = df['consequence'].apply(lambda x: str(x).replace(',', ';') if pd.notnull(x) else x)

    df_3d = df.pivot_table(index = 'sample ID',columns ='gene',values = 'consequence', aggfunc=','.join)
    df_final = df_3d.T

    occur_mutation_ls = df['consequence'].unique() # Get the distinct values in mutation, to add a mask on the legend
    """ commented by SK
    mutation_expression = draw_oncoprint(df_final, occur_mutation_ls, topplot = False, figsize = [11, 6], 
    figtitle = 'static/pics/GeneId_mutation.png', change_leg = False)
    return mutation_expression
    """
    # --- ADD THIS SAFETY CHECK ---
    # Heatmaps/Oncoprints generally need at least a 2x2 matrix to avoid clustering crashes.
    # If we have less than 2 samples OR less than 2 genes, abort the plot.
    #if df_3d.shape[0] < 2 or df_3d.shape[1] < 2:
    #    return "TOO_SMALL"
    # -----------------------------
     # --- NEW DYNAMIC FILENAME LOGIC ---
    current_time = int(time.time())
    unique_filename = f"gene_mutation_{current_time}.png"
    save_path = f"static/pics/{unique_filename}"

    # Pass the dynamic path to draw_oncoprint
    draw_oncoprint(df_final, occur_mutation_ls, topplot=False, figsize=[11, 6],
                   figtitle=save_path, change_leg=False)

    # CRITICAL: Return the filename so the HTML knows what to display!
    return unique_filename

def draw_patch(ax, position_tup, w, h, color, lw, zorder):
    marker_patch = Rectangle(position_tup, w, h, color=color, lw = lw, zorder = zorder)
    ax.add_patch(marker_patch)
""" commented by SK as this function draw_legend is using the draw_patch logic twice!
# replaced this function and draw_oncoprint function below
# Customize the legend in mutation plot
# By drawing the `rectangle`s (markers) manually
def draw_legend(ax_legend, mutation_markers):
    
    ax_legend.clear() # Clear the default displays on legend
    i = 0
    for index, (key, value) in enumerate(mutation_markers.items()):
        if (index <= 3):
            draw_patch(ax_legend,(index * 0.12, 0), 0.02, 0.4, 'lightgrey', 0,  0)
            ax_legend.text(index * 0.12+0.025, 0.2, key, va='center', fontsize=10)
            color = value['color']
            zorder = value['zindex']
            
            if value['marker'] == 'fill':
                if ('width' in value) and ('height' in value):
                    w = value['width']*0.02 # Re-scale the width of legend bars
                    h = value['height']*0.4
                    draw_patch(ax_legend,( index*0.12+(0.02-w)/2, (0.4-h)/2 ), w, h, color, 0,  zorder)

                elif ('width' not in value) and ('height' in value):
                    h = value['height']*0.4
                    draw_patch(ax_legend,(index * 0.12, (0.4-h)/2), 0.02, h, color, 0,  zorder)
                else:
                    draw_patch(ax_legend,(index * 0.12, 0), 0.02, 0.4, color, 0,  zorder)
        # If have more than four markers, draw the excess markers in the second line
        else:
            index = index - 4
            draw_patch(ax_legend,(index * 0.12, -1), 0.02, 0.4, 'lightgrey', 0,  0)
            ax_legend.text(index * 0.12+0.025, -0.8, key, va='center', fontsize=10)
            color = value['color']
            zorder = value['zindex']
            
            if value['marker'] == 'fill':
                if ('width' in value) and ('height' in value):
                    w = value['width']*0.02 # Re-scale the width of legend bars
                    h = value['height']*0.4
                    draw_patch(ax_legend,( index*0.12+(0.02-w)/2, (0.4-h)/2-1 ), w, h, color, 0,  zorder)

                elif ('width' not in value) and ('height' in value):
                    h = value['height']*0.4
                    draw_patch(ax_legend,(index * 0.12, (0.4-h)/2-1), 0.02, h, color, 0,  zorder)
                else:
                    draw_patch(ax_legend,(index * 0.12, -1), 0.02, 0.4, color, 0,  zorder)

    ax_legend.set_yticks([])
    ax_legend.set_title('Mutation Type', loc = 'left', fontdict = {'fontsize': 10})
"""
""" commented by SK see above updated code
def draw_oncoprint(df_1, occur_mutation_ls, topplot, figsize, figtitle, change_leg):
    # Define base sizes
    base_width = figsize[0]  # Minimum width
    base_height = figsize[1]  # Minimum height

    # Scale the figure size based on the data dimensions
    # Adjust these scaling factors as needed
    width_scaling_factor = 0.3  # Increase for wider plots with more genes
    height_scaling_factor = 0.8  # Increase for taller plots with more samples
    
    mutation_markers = {key: mutation_markers_origin[key] for key in occur_mutation_ls if key in mutation_markers_origin}
    
    fig_width = base_width + len(df_1.columns) * width_scaling_factor
    fig_height = base_height + len(df_1.index) * height_scaling_factor
    figsize = (fig_width, fig_height)
 
    op = pyoncoprint.OncoPrint(df_1)
    fig, axes = op.oncoprint(mutation_markers, figsize=figsize, gap=[0.2, 0.1], gene_sort_method='default', sample_sort_method='unsorted',
                             ratio_template="{0:.1%}", legend = True, topplot = topplot, rightplot = True) 
    fig.suptitle("Heatmap of Mutations on Samples", fontsize=24)
    fig.patch.set_facecolor('white')
    ax_main = axes[0]
    ax_main.tick_params(axis='x', rotation=45, pad = 5) # Adjust the rotation of x axis in main plot
    
    # adjust main fig when the mutation is high
    if (len(df_1.columns) >15):
        ax_main.axis('auto')
    else:
        ax_main.axis('scaled')
    # Change the padding of labels on left and right
    ax_main.tick_params(axis='y', which='major', pad=-10) 
    axes[1].tick_params(axis='y', which='major', pad=-10) 
   
    ax_right = axes[-2] 
    ax_right.set_title('Count of mutation on samples', loc = 'left', fontdict = {'fontsize': 10}, pad = 20)
    # ax_right.axis('auto') 
    ax_right.tick_params(axis= 'both',which='both', pad=5, rotation=0)
    
    
    ax_legend = axes[-1]
    if change_leg is True:
        ax_legend.axis('tight')
    else: 
        ax_legend.axis('scaled')   
    ax_legend.tick_params(axis='y',which='major')
    
    if topplot:
        ax_top = axes[2]
        #ax_main.get_shared_x_axes().remove(ax_top) 
        
        # Modify the display of tick and lables
        ax_top.tick_params(left=False)    
        ori_ytick = ax_top.get_yticks()
        if len(ori_ytick) >= 2:
            ax_top.set_yticks([ori_ytick[0], ori_ytick[-1]])
        ax_top.tick_params(axis='y', which='major', pad=-10)
        for spine in ax_top.spines.values():
            spine.set_visible(False)
            
        ax_top.axis('equal')
        ax_top.set_title('Count of mutation on genes', loc = 'left', fontdict = {'fontsize': 10}, pad = 20)

    ax_right.axis('scaled')
    # ax_right.axis('tight')
    
    # Just save the plot, not returning the plotting data; 
    # The mutation plot in different pages are stored in different static locations to distinguish.
    plt.savefig(figtitle)
    return None
"""

# Working code added by SK
def draw_legend(ax_legend, mutation_markers):
    ax_legend.clear()

    ax_legend.set_xlim(0, 1)

    # 1 item per row
    num_rows = len(mutation_markers)
    ax_legend.set_ylim(-3.0 * num_rows, 2.0)

    for index, (key, value) in enumerate(mutation_markers.items()):

        # Everything stays in column 0 (the far left)
        x_pos = 0.0

        # Move down 2.0 units for every new item
        y_pos = -(index * 3.0)
        text_y = y_pos + 0.2

        # Draw the background grey bar (widened to 0.05 for better visibility)
        draw_patch(ax_legend, (x_pos, y_pos), 0.05, 0.4, 'lightgrey', 0, 0)
        # --- CRITICAL FIX: Format the label text ---
        # 1. Replace underscores with spaces
        # 2. Use .title() to capitalize the first letter of every word
        # --- CRITICAL FIX: Format the label text but protect acronyms ---
        if key == 'GSR':
            formatted_key = 'GSR'
        else:
            # Replace underscores with spaces and capitalize words
            formatted_key = key.replace('_', ' ').title()

        # Draw the formatted text label next to the bar
        ax_legend.text(x_pos + 0.08, text_y, formatted_key, va='center', fontsize=11)

        color = value['color']
        zorder = value['zindex']

        # Draw the specific marker style inside the bar
        if value['marker'] == 'fill':
            if ('width' in value) and ('height' in value):
                w = value['width'] * 0.05
                h = value['height'] * 0.4
                draw_patch(ax_legend, (x_pos + (0.05-w)/2, y_pos + (0.4-h)/2), w, h, color, 0, zorder)
            elif ('width' not in value) and ('height' in value):
                h = value['height'] * 0.4
                draw_patch(ax_legend, (x_pos, y_pos + (0.4-h)/2), 0.05, h, color, 0, zorder)
            else:
                draw_patch(ax_legend, (x_pos, y_pos), 0.05, 0.4, color, 0, zorder)

    # Clean up the axis lines
    ax_legend.set_yticks([])
    ax_legend.set_xticks([])
    ax_legend.axis('off')

    # Legend Title
    ax_legend.set_title('Genetic Alterations', loc='left', fontdict={'fontsize': 14}, pad=10)


#Added by Shiva to fix the bar width and title overlap of genes with least sequence variants or mutations..
# this code prevents legend streching
def draw_oncoprint(df_1, occur_mutation_ls, topplot, figsize, figtitle, change_leg):
    # Check exactly how many items are on each axis
    num_x_items = len(df_1.columns)
    num_y_items = len(df_1.index)

    # --- FIX : Smart Legend-Aware Height ---
    # Calculate how much physical height the legend needs (2 items per row)
    #legend_rows = (len(occur_mutation_ls) // 2) + 1
    # Every mutation gets its own row now, so rows = total items
    legend_rows = len(occur_mutation_ls)
    # 0.35 inches per row looks perfectly spaced for vertical lists
    min_legend_height = legend_rows * 0.5 + 3 # 0.6 inches per legend row

    # Base figure calculations

    # --- FIX 1: Aggressive Scaling for Overlap Prevention ---
    fig_width = max(6, num_x_items * 0.25 + 3)

    #fig_height = max(5, num_y_items * 0.25 + 3)
    # Use the max of: standard height, calculated data height, OR legend height
    fig_height = max(6, num_y_items * 0.25 + 3, min_legend_height)
    figsize_adjusted = (fig_width, fig_height)
    #commented by SK
    #mutation_markers = {key: mutation_markers_origin[key] for key in occur_mutation_ls if key in mutation_markers_origin}
    # --- NEW DYNAMIC LEGEND BUILDER ---
    """
    mutation_markers = {}
    for mut_key in occur_mutation_ls:
        #print(f"DEBUG: Processing key: '{mut_key}'")
        # 1. If you manually styled this exact combination in your dictionary, use it!
        if mut_key in mutation_markers_origin:
            #print(f"DEBUG: Found direct match for: '{mut_key}'")
            mutation_markers[mut_key] = mutation_markers_origin[mut_key]

        else:
            # 2. If it's a new combination, extract the primary mutation to steal its color
            primary_mut = str(mut_key).split(',')[0].strip()

            if primary_mut in mutation_markers_origin:
                # Register the FULL combination string, but paint it with the PRIMARY color
                mutation_markers[mut_key] = mutation_markers_origin[primary_mut]
            else:
                # Fallback safety color just in case it's completely unrecognized
                mutation_markers[mut_key] = dict(marker="fill", color="#808080", zindex=1)
    """
    mutation_markers = {}
    for mut_key in occur_mutation_ls:

        # Check if the exact string (or our new " + " combination) is in your dictionary
        if mut_key in mutation_markers_origin:
            mutation_markers[mut_key] = mutation_markers_origin[mut_key]
        else:
            # Fallback color for anything you forgot to add to your dictionary
            mutation_markers[mut_key] = dict(marker="fill", color="#808080", zindex=1)
            print(f"WARNING: No color defined for {mut_key}") # Helps you debug!
    op = pyoncoprint.OncoPrint(df_1)

    # Increased gap to give cells breathing room
    fig, axes = op.oncoprint(mutation_markers, figsize=figsize_adjusted, gap=[0.3, 0.1],
                             gene_sort_method='default', sample_sort_method='unsorted',
                             ratio_template="{0:.1%}", legend=True, topplot=topplot, rightplot=True)

    # --- FIX 2: Title Overlap Resolution ---
    # Put title precisely at 92% of the figure height to close the massive gap
    fig.suptitle("Heatmap of Mutations on Samples", fontsize=20, y=0.92)
    fig.patch.set_facecolor('white')

    ax_main = axes[0]

    # --- FIX 3: X-Axis (Gene Labels) Readability ---
    # Increased labelsize to 14, pad=2 or pad=0 to snap them close to the grid
    ax_main.tick_params(axis='x', pad=0, labelsize=8)
    plt.setp(ax_main.get_xticklabels(), rotation=45, ha='right', rotation_mode='anchor')
    #ax_main.axis('tight') # 'tight' prevents detached whitespace better than 'auto'
    # Force the axes to hug the data tightly
    ax_main.set_xlim(-0.5, num_x_items - 0.5)
    ax_main.set_ylim(-0.5, num_y_items - 0.5)

    # --- FIX 4: Y-Axis (Sample Labels) Readability --- lock y axis label to the grid --
    # pad=1 pulls the sample names right up against the grid pad=0 removes the cushion. ha=right forces the text to align flush right.
    ax_main.tick_params(axis='y', which='major', pad=2, length=0, labelsize=9)
    plt.setp(ax_main.get_yticklabels(), ha='right', va='center')

    # Right-side bar chart labels (if present)
    if len(axes) >1:
        ax_right = axes[1]
        ax_right.tick_params(axis='y', which='major', pad=2,length=0, labelsize=9)
        plt.setp(ax_right.get_yticklabels(), ha='left', va='center')

        #ax_right = axes[-2]
        # Apply the title and X-axis ticks correctly
        ax_right.set_title('Count of mutation on samples', loc='left', fontdict={'fontsize': 11}, pad=15)
        ax_right.tick_params(axis='x', pad=2, rotation=0, labelsize=9) # Applied only to X so that don't break Y

    # --- FIX 5: Stop Legend from Stretching ---
    ax_legend = axes[-1]

    # We clear the default pyoncoprint legend and draw our custom fixed-width one
    if 'draw_legend' in globals():
        draw_legend(ax_legend, mutation_markers)
    else:
        # Fallback if draw_legend isn't found
        ax_legend.set_xlim(0, 1)
        ax_legend.axis('off')
    # --- NEW FIX: Decrease Custom Legend Font Size ---
    # loop through the text objects AFTER draw_legend has created them!
    for text_obj in ax_legend.texts:
        text_obj.set_fontsize(8) # Adjust this number (e.g., 6, 8, 10) to fit the needs
    # ------------------------------------------------

    if topplot:
        ax_top = axes[2]
        ax_top.tick_params(left=False)
        ori_ytick = ax_top.get_yticks()
        if len(ori_ytick) >= 2:
            ax_top.set_yticks([ori_ytick[0], ori_ytick[-1]])
        ax_top.tick_params(axis='y', which='major', pad=5, labelsize=9)
        for spine in ax_top.spines.values():
            spine.set_visible(False)

        ax_top.axis('equal')
        ax_top.set_title('Count of mutation on genes', loc='left', fontdict={'fontsize': 11}, pad=15)

    # --- FIX 6: Clean Layout & Save ---
    # tight_layout handles the margins cleanly, leaving the top 10% for the suptitle
    plt.tight_layout(rect=[0, 0, 1, 0.90])

    # Save the plot to the physical path provided
    plt.savefig(figtitle, bbox_inches='tight', dpi=120)

    # CRITICAL: Close the figure to prevent memory leaks
    plt.close(fig)

    return None



# Draw CNV Call figures
def process_cnv_to_fig_call(cnv_info, width, height, reversed, searchby, filename="cnv_heatmap"):
    if len(cnv_info) == 0:
        return

    data_general_ls = []
    data_call_ls = []
    
    for item in cnv_info:
        pdx_bio_id = item['experiments_pdx_details_id']
        biomakers = PdxBiomarkers.objects.filter(id=pdx_bio_id)
        biomaker = biomakers.get()
        biomaker_pdx_id = biomaker.pdx.pdx_id
        
        tuple_call = (biomaker_pdx_id, item['gene_symbol'], item['cnv_call'].strip())
        #hover_string = "CNV Copy: {} <br>CNV Call: {}".format(item['cnv_copy'], item['cnv_call'])
        tuple_general = (biomaker_pdx_id, item['gene_symbol'], item['cnv_copy'])
        
        if tuple_call not in data_call_ls:
            data_call_ls.append(tuple_call)
        if tuple_general not in data_general_ls:
            data_general_ls.append(tuple_general)

    
    df_call_cnv = pd.DataFrame(data_call_ls,columns=['sample ID','gene','cnv call'])
    if len(df_call_cnv) == 0:
        return
    df_3d_call = df_call_cnv.pivot_table(index = 'sample ID',columns ='gene',values = 'cnv call', aggfunc='first')
    
    # N/A --> "No change"
    df_call_filled = df_3d_call.fillna("No change")
    
    df_call_filled.replace("homdel", "Homdel", inplace=True) 
    df_call_filled.replace("loss", "Loss", inplace=True)
    df_call_filled.replace("gain", "Gain", inplace=True)
    df_call_filled.replace("gain-high", "Gain-High", inplace=True)
    df_call_filled.replace("gsr", "GSR", inplace=True)  # Normalize GSR to uppercase
    
    df_hover = pd.DataFrame(data_general_ls,columns=['sample ID','gene','cnv copy'])
    df_3d_hover = df_hover.pivot_table(index = 'sample ID',columns ='gene',values = 'cnv copy')
    
    value_map = {"No change": 0, "Homdel": 1, "Loss": 2, "Gain": 3, "Gain-High": 4, "GSR": 5} # Map the Call type into values to make it heatmap
    color_map = {0: 'rgb(78, 75, 75)', 1: 'rgb(211, 95, 183)', 2: 'rgb(64, 176, 166)', 3: 'rgb(212, 17, 89)', 4: 'rgb(230, 98, 24)', 5: 'rgb(135, 206, 250)'} # Colour-blind friendly scales
    # numeric_df_call = df_call_filled.applymap(lambda x: value_map[x])
    numeric_df_call = df_call_filled.replace(value_map).infer_objects(copy=False)
    
    # The axis order is different for different kinds of axes in
    # Plots are different when Search By type is Gene or Sample ID
    if searchby == 'id':
        numeric_df_call = numeric_df_call.sort_index(axis=0, ascending = False)
        df_3d_hover = df_3d_hover.sort_index(axis=0, ascending = False)
    if searchby == 'gene':
        numeric_df_call = numeric_df_call.sort_index(axis=0).sort_index(axis=1, ascending = False)
        df_3d_hover = df_3d_hover.sort_index(axis=0).sort_index(axis=1, ascending = False)
    
    # if height <= 450: color_scale = 2 else: color_scale = 0.7
        
    hover_text_call = get_hover_text(numeric_df_call, df_3d_hover, reversed) # Get the hovering text on heatmap
    distin_value_call = np.unique(numeric_df_call.values) # e.g. [0 4]   
    value_map_occurred, colorscale_call = get_discrete_scale(distin_value_call)
    if reversed == False:
        fig = go.Figure(data= go.Heatmap(
                            z = numeric_df_call.values.tolist(),  x = numeric_df_call.columns.tolist() , y = numeric_df_call.index,  
                            # colorscale = dcolorsc, 
                            # colorbar = dict(thickness=25,tickvals=tickvals, ticktext=ticktext),
                            colorscale = colorscale_call  ,
                            zmin=-0.5, zmax=5.5,  # UPDATED bounds added by SK to get rid of gradient color squashing..
                            #zmin=0, zmax=5,  # Explicitly set range to ensure proper color mapping
                            colorbar=dict(title = "Call Type", thickness = 10, title_side ='top', outlinewidth = 2,len=120,lenmode='pixels', tickmode='array', #UPDATED by SK 
                                          # len = color_scale,  
                            ticktext = list(value_map_occurred.keys()), tickvals = list(value_map_occurred.values()), ), 
                            name='', showscale=True,  ygap=2, xgap = 2, hovertext=hover_text_call, hoverinfo="text",))
        
        fig.update_layout( xaxis_title="Gene", yaxis_title="Sample ID",
            width = width, height = height, plot_bgcolor='white',# background color of heatmap
            xaxis=dict(tickmode='auto',tickangle=-45, tickfont = dict(size=9), ticklen = 0.3, tickwidth = 0.1),) # fontsize chagned to 9 SK
        fig.update_yaxes(showgrid=False) 
    
    else:       # Reverse the plot
        reversed_df_call = numeric_df_call.T
        fig = go.Figure(data= go.Heatmap(
                            z = reversed_df_call.values.tolist(),  x = reversed_df_call.columns.tolist() , y = reversed_df_call.index,  
                            colorscale = colorscale_call  ,
                            zmin=-0.5, zmax=5.5,  # UPDATED bounds by SK
                            #zmin=0, zmax=5,  # Explicitly set range to ensure proper color mapping
                            colorbar=dict( title = "Call Type",  thickness = 10, title_side ='top', outlinewidth = 2, len = 120, lenmode = 'pixels',tickmode='array', # UPDATED by SK
                            ticktext = list(value_map_occurred.keys()), tickvals = list(value_map_occurred.values()), ), 
                            name='', showscale=True,  ygap=2, xgap = 2, hovertext=hover_text_call, hoverinfo="text",))

        # --- APPLYING THE MARGIN AND TITLE FIX HERE --- added by Shiva
        fig.update_layout(
            width = height, height = width,
            xaxis_title="Sample ID", yaxis_title="Gene",
            title={
                'text': "Heatmap of Copy Number across PDX samples",
                'y': 0.98,
                'x': 0.5,
                'xanchor': 'center',
                'yanchor': 'top',
                'font': dict(family="Arial", size=14)
            },
            margin=dict(t=80), # Adds the top spacing
            plot_bgcolor='white',
            xaxis=dict(tickmode='auto',tickangle = -45, tickfont = dict(size=9), ticklen = 0.3, tickwidth = 0.1), # font size changed to 9 SK
        )
        
        """ commented by SK
        fig.update_layout(font=dict(family="Arial"), title="Heatmap of Copy Number across PDX samples", xaxis_title="Sample ID", yaxis_title="Gene",
        width = height, height = width, plot_bgcolor='white',# background color of heatmap
        xaxis=dict(tickmode='auto',tickangle = -45, tickfont = dict(size=8), ticklen = 0.3, tickwidth = 0.1),) 
        #yaxis = dict(tickcolor = 'yellow',tickwidth = 5.5, scaleanchor = 'y'), 
        """
    
    fig.update_xaxes(tickfont_family="Arial") # Change font to make the x-axis bolded
    fig_expression = plot(fig,output_type='div', filename=filename)
    #fig.write_image('cnv_plot_2.png')
    return fig_expression

def process_cnv_to_fig_call_2(cnv_info, width, height, filename="cnv_heatmap_2"):
    if len(cnv_info) == 0:
        return
    sqlcomm = "select distinct(pdx_id) from pdx_details;" 
    cur = connection.cursor()
    cur.execute(sqlcomm)
    row_tuple = cur.fetchall()
    ls0 = [row[0] for row in row_tuple]
    
    pdx_cnvcalls_dict = {pdx_id: {} for pdx_id in ls0}
    hover_dict = {pdx_id: {} for pdx_id in ls0}
    for item in cnv_info:
        pdx_bio_id = item['experiments_pdx_details_id']
        biomakers = PdxBiomarkers.objects.filter(id=pdx_bio_id)
        biomaker = biomakers.get()
        pdx_id = biomaker.pdx.pdx_id
        gene_symbol = item['gene_symbol']
        cnv_call = item['cnv_call'].strip()
        cnv_copy = item['cnv_copy']
        
        if pdx_id in pdx_cnvcalls_dict:
            pdx_dict = pdx_cnvcalls_dict[pdx_id]
            hover_dict_pdx = hover_dict[pdx_id]
            if gene_symbol not in pdx_dict:
                pdx_dict[gene_symbol] = cnv_call
                hover_dict_pdx[gene_symbol] = cnv_copy

    df_hover = pd.DataFrame.from_dict(hover_dict)
    df_call = pd.DataFrame.from_dict(pdx_cnvcalls_dict)
    df_call_filled = df_call.fillna("No change") 
    df_call_filled = df_call_filled.sort_index(axis=0, ascending = False)
    df_hover = df_hover.sort_index(axis=0, ascending = False)
    
    fig_expression = draw_cnv_fig_call(df_call_filled, df_hover, width, height, reversed = True, filename=filename)
    return fig_expression


def process_cnv_to_fig_call_3(cnv_info, filename="target_genes_cnv_heatmap"):
    if len(cnv_info) == 0:
        return
    geneList=["AR", "TP53", "RB1", "ASCL1","KLK2","KLK3","CHGA","SYP","FOLH1","MYC","CHD7","EZH2",
              "PTEN","CDH1","PIK3CB","BRAF","BRCA2","SPOP","AKT1","ATM","FOXA1","APC", "PIK3CA","CDK12"]
    
    # Create dictionary of call values and copy values of each PDX and gene
    pdx_cnvcalls_dict = {gene: {} for gene in geneList}
    hover_dict = {gene: {} for gene in geneList}
    for item in cnv_info:
        pdx_bio_id = item['experiments_pdx_details_id']
        biomakers = PdxBiomarkers.objects.filter(id=pdx_bio_id)
        biomaker = biomakers.get()
        pdx_id = biomaker.pdx.pdx_id
        gene_symbol = item['gene_symbol']
        cnv_call = item['cnv_call'].strip()
        cnv_copy = item['cnv_copy']
        
        if gene_symbol in pdx_cnvcalls_dict: # e.g. 'APC'
            pdx_dict = pdx_cnvcalls_dict[gene_symbol]
            hover_d_gene = hover_dict[gene_symbol]
            if pdx_id not in pdx_dict:
                pdx_dict[pdx_id] = cnv_call
                hover_d_gene[pdx_id] = cnv_copy
        else: # e.g. 'KMT2A'
            pdx_cnvcalls_dict[gene_symbol] = {pdx_id: cnv_call}
            hover_dict[gene_symbol] = {pdx_id: cnv_copy}
            
    
    # Transform dictionary into dataframe
    df_call = pd.DataFrame.from_dict(pdx_cnvcalls_dict) 
    df_hover = pd.DataFrame.from_dict(hover_dict)
    df_call_filled = df_call.fillna("No change") 
    
    # Sort by both X and Y axis
    df_call_filled = df_call_filled.sort_index(axis=1).sort_index(axis=0, ascending = False)
    df_hover = df_hover.sort_index(axis=1).sort_index(axis=0, ascending = False)
    
    fig_expression = draw_cnv_fig_call(df_call_filled, df_hover, 810, 270, reversed = False, filename=filename)
    return fig_expression
    
    
def draw_cnv_fig_call(df_call_filled, df_hover, width, height, reversed, filename="cnv_heatmap"):
    # Uppercase the Dataframe
    replace_dict = { 
        "homdel": "Homdel",
        "loss": "Loss",
        "gain": "Gain",
        "gain-high": "Gain-High",
        "gsr": "GSR"  # Normalize GSR to uppercase
    }
    df_call_filled.replace(replace_dict, inplace=True)

    # Map the Call type into values to produce the heatmap
    value_map = {"No change": 0, "Homdel": 1, "Loss": 2, "Gain": 3, "Gain-High": 4, "GSR": 5} 
    color_map = {0: 'rgb(78, 75, 75)', 1: 'rgb(211, 95, 183)', 2: 'rgb(64, 176, 166)', 3: 'rgb(212, 17, 89)', 4: 'rgb(230, 98, 24)', 5: 'rgb(135, 206, 250)'} # Colour-blind friendly scales
    # numeric_df_call = df_call_filled.applymap(lambda x: value_map[x]) # Numeric-Value mapped Dataframe
    numeric_df_call = df_call_filled.stack().map(value_map).unstack()
  
    # Customize colorbar labels
    distin_value_call = np.unique(numeric_df_call.values) 
    value_map_occurred, colorscale_call = get_discrete_scale(distin_value_call)
    
    # Customize hover text 
    hover_text = get_hover_text_call(df_call_filled, df_hover, reversed)
    
    # Draw the Heatmap
    fig = go.Figure(data= go.Heatmap(
                        z = numeric_df_call.values.tolist(),  x = numeric_df_call.columns.tolist() , y = numeric_df_call.index, 
                        colorscale = colorscale_call, 
                        zmin=-0.5, zmax=5.5,  # UPDATED bounds by AK
                        #zmin=0, zmax=5,  # Explicitly set range to ensure proper color mapping
                        colorbar=dict(title = "Call Type", thickness = 10, title_side ='top', outlinewidth = 2, len = 120, lenmode = 'pixels',tickmode='array', # UPDATED
                            ticktext = list(value_map_occurred.keys()), tickvals = list(value_map_occurred.values()), ), 
                        name='', showscale=True,  ygap=2, xgap = 1, dx = 10, dy = 1,
                        hovertext=hover_text, hoverinfo="text",
                        ),      
                    )
    if reversed is True:
        x_title = "Sample ID"
        y_title = "Gene"
    else:
        x_title = "Gene"
        y_title = "Sample ID"
        
    fig.update_layout(
        width = width, height = height,
        xaxis_title = x_title, yaxis_title = y_title, #title="Heatmap of Copy Number across PDX samples",
        # --- NEW TITLE AND MARGIN CONFIGURATION --- ## added by SK to fix the title of the heatmap getting trimmed...
        title={
            'text': "Heatmap of Copy Number across PDX samples",
            'y': 0.98,          # Positions it near the top
            'x': 0.5,           # Centers it horizontally
            'xanchor': 'center',
            'yanchor': 'top',
            'font': dict(size=14) # Easily change this number to scale the text!
        },
        margin=dict(t=80), # Forces 80 pixels of blank space at the top so the title isn't cut off
        # ------------------------------------------

        plot_bgcolor='white',
        xaxis=dict(tickmode='auto',tickangle = -45, tickfont = dict(size=9), ticklen = 0.3, tickwidth = 0.1),# here font size changed to 9 by SK
        yaxis=dict(tickmode='auto',tickfont = dict(size=8), ticklen = 0.3, tickwidth = 0.1),
        hovermode='x unified',
        )
    fig = adjustHeatmapLayout(df_call_filled, fig)
    fig.update_yaxes(showgrid=False) 
    fig.update_xaxes(tickfont_family="Arial") # Change font to make the x-axis bolded
    fig_expression = plot(fig,output_type='div', filename=filename)
    return fig_expression

def adjustHeatmapLayout(heatmap_df, fig):
    # Fix the layout with large dataset 
    num_samples = len(heatmap_df.index)
    num_genes = len(heatmap_df.columns)
    if (num_genes >= 100):
        # Dynamically set width and height based on data size
        # Adjust multipliers as needed for optimal sizing
        fig.update_layout(
            width=max(800, num_genes * 25),  
            height=max(700, num_samples * 20),  
            autosize=True
        )
    return fig
### New Helper function added by SK to format the copy number values
def safe_format_copy(val):
    # 1. Catch standard empty values and Pandas NaNs
    if pd.isna(val) or val is None or val == '':
        return "N/A"

    # 2. Catch literal strings like "nan", "NaN", or "null"
    if str(val).strip().lower() in ['nan', 'na', 'n/a', 'null']:
        return "N/A"

    # 3. Safely force the value to a float and apply formatting rules
    try:
        f_val = float(val)
        
        # Final safety check for math-level NaNs
        if math.isnan(f_val):
            return "N/A"
            
        # --- NEW FORMATTING LOGIC ---
        # If it's a true zero, format as standard 0.000
        if f_val == 0.0:
            return "0.000"
            
        # If the absolute value is smaller than 0.001, use scientific notation
        if abs(f_val) < 0.001:
            return f"{f_val:.3e}"
        else:
            # Otherwise, use standard formatting with 3 decimal places
            return f"{f_val:.3f}"
            
    except (ValueError, TypeError):
        # If it's somehow text (e.g. "Pending" or "Gain"), just return the text
        return str(val)

# mew updated function added by SK
def get_hover_text_call(df_call_filled, df_hover, reversed):
    hover_text = []
    for i in range(len(df_call_filled.index)):
        row_text = []
        for j in range(len(df_call_filled.columns)):
            z_value = df_call_filled.iloc[i, j]
            copy_value = df_hover.iloc[i, j]

            # --- USE OUR NEW HELPER ---
            copy_display = safe_format_copy(copy_value)

            # If there's no copy value, hide it from the tooltip completely to keep it clean
            if copy_display == "N/A":
                if reversed is True:
                    row_text.append(f'Gene Name: {df_call_filled.index[i]}<br>Sample ID: {df_call_filled.columns[j]}<br>CNV Call: {z_value}')
                else:
                    row_text.append(f'Gene Name: {df_call_filled.columns[j]}<br>Sample ID: {df_call_filled.index[i]}<br>CNV Call: {z_value}')
            else:
                if reversed is True:
                    row_text.append(f'Gene Name: {df_call_filled.index[i]}<br>Sample ID: {df_call_filled.columns[j]}<br>CNV Call: {z_value}<br>Copy Value: {copy_display}')
                else:
                    row_text.append(f'Gene Name: {df_call_filled.columns[j]}<br>Sample ID: {df_call_filled.index[i]}<br>CNV Call: {z_value}<br>Copy Value: {copy_display}')
        hover_text.append(row_text)
    return hover_text

#### New updated code added by SK
def get_discrete_scale(distin_value_call):
    # Get the colors of Colorbar to be displayed based on the occurred CNV Calls
    value_map = {"No change": 0, "Homdel": 1, "Loss": 2, "Gain": 3, "Gain-High": 4, "GSR": 5}
    #color_map = {0: 'rgb(78, 75, 75)', 1: 'rgb(211, 95, 183)', 2: 'rgb(64, 176, 166)', 3: 'rgb(212, 17, 89)', 4: 'rgb(230, 98, 24)', 5: 'rgb(135, 206, 250)'}
    #converted to color-blind rgb for cnv plot
    color_map = {
    0: 'rgb(120,120,120)',   # gray
    1: 'rgb(204,121,167)',   # purple/pink
    2: 'rgb(0,114,178)',     # blue
    3: 'rgb(213,94,0)',      # vermillion
    4: 'rgb(230,159,0)',     # orange
    5: 'rgb(86,180,233)'     # sky blue
    }

    # Always show all possible call types in the color bar, regardless of what's in the data
    all_values = [0, 1, 2, 3, 4, 5]  # All possible CNV call values
    value_map_occurred = {}
    colorscale_call = []

    #### New code added by Shiva to create boundary for each color to get rid of gradients
    num_colors = len(all_values)
    for index, i in enumerate(all_values):
        color = color_map[i]

        # Calculate strict boundaries to prevent Plotly from blending colors
        step_start = index / num_colors
        step_end = (index + 1) / num_colors

        # Append twice to create a sharp step (no gradient)
        colorscale_call.append([step_start, color])
        colorscale_call.append([step_end, color])

        # Always include ALL labels, regardless of whether they exist in the data
        for k in value_map.keys():
            if value_map[k] == i:
                value_map_occurred[k] = i

    return (value_map_occurred, colorscale_call)



""" commented both the functions below by SK and added the new functions above
def get_hover_text_call(df_call_filled, df_hover, reversed):
    hover_text = []
    for i in range(len(df_call_filled.index)):
        row_text = []
        for j in range(len(df_call_filled.columns)):
            z_value = df_call_filled.iloc[i, j]            
            copy_value = df_hover.iloc[i, j]
            if reversed is True:
                row_text.append(f'Gene Name: {df_call_filled.index[i]}<br>Sample ID: {df_call_filled.columns[j]}<br>CNV Call: {z_value}<br>Copy Value: {copy_value}') 
            else:
                row_text.append(f'Gene Name: {df_call_filled.columns[j]}<br>Sample ID: {df_call_filled.index[i]}<br>CNV Call: {z_value}<br>Copy Value: {copy_value}') 
        hover_text.append(row_text)
    return hover_text

def get_discrete_scale(distin_value_call): # Get the colors of Colorbar to be displayed based on the occurred CNV Calls
    value_map = {"No change": 0, "Homdel": 1, "Loss": 2, "Gain": 3, "Gain-High": 4, "GSR": 5} 
    color_map = {0: 'rgb(78, 75, 75)', 1: 'rgb(211, 95, 183)', 2: 'rgb(64, 176, 166)', 3: 'rgb(212, 17, 89)', 4: 'rgb(230, 98, 24)', 5: 'rgb(135, 206, 250)'} 
    
    # Always show all possible call types in the color bar, regardless of what's in the data
    all_values = [0, 1, 2, 3, 4, 5]  # All possible CNV call values
    value_map_occurred = {}
    colorscale_call = []

    # Create colorscale for all possible values with equal spacing
    max_value = 5  # Maximum possible value (GSR)
    min_value = 0  # Minimum possible value (No change)
    
    for i in all_values:
        color = color_map[i]
        # Fixed normalization using full range (0-5) for equal spacing
        colorscale_call.append([(i - min_value)/ (max_value - min_value), color])
        
        # Always include ALL labels, regardless of whether they exist in the data
        for k in value_map.keys():
            if value_map[k] == i:
                value_map_occurred[k] = i

    return (value_map_occurred, colorscale_call)
"""

def get_hover_text(df, hover_df, reversed):
    hover_map = {0: "No change", 1: "Homdel", 2: "Loss", 3: "Gain", 4: "Gain-High", 5: "GSR"}
    hover_text = []
    if reversed == False: # Generate the hover_text of normal heatmaps
        for i in range(len(df.index)):
            row_text = []
            for j in range(len(df.columns)):
                z_value = df.iloc[i, j]            
                # if not pd.isna(z_value):
                # else: row_text.append('')  # Empty hover if z is null
                copy_value = hover_df.iloc[i, j]
                """ commented by SK
                if pd.isna(copy_value):
                    row_text.append(f'Gene Name: {df.columns[j]}<br>Sample ID: {df.index[i]}<br>CNV Call: {hover_map[z_value]}')
                else:
                    row_text.append(f'Gene Name: {df.columns[j]}<br>Sample ID: {df.index[i]}<br>CNV Call: {hover_map[z_value]}<br>Copy Value: {copy_value}') 
                """
                 # --- NEW: Safely format to 3 decimal places ---
                copy_display = safe_format_copy(copy_value)

                if copy_display == "N/A":
                    row_text.append(f'Gene Name: {df.columns[j]}<br>Sample ID: {df.index[i]}<br>CNV Call: {hover_map[z_value]}')
                else:
                    row_text.append(f'Gene Name: {df.columns[j]}<br>Sample ID: {df.index[i]}<br>CNV Call: {hover_map[z_value]}<br>Copy Value: {copy_display}')
            hover_text.append(row_text)
    else: # Generate the hover_text of reversed heatmaps
        for j in range(len(df.columns)):
            row_text = []
            for i in range(len(df.index)):
                z_value = df.iloc[i, j] 
                copy_value = hover_df.iloc[i, j]
                """ commented by SK
                if pd.isna(copy_value):
                    row_text.append(f'Gene Name: {df.columns[j]}<br>Sample ID: {df.index[i]}<br>CNV Call: {hover_map[z_value]}')
                else:
                    row_text.append(f'Gene Name: {df.columns[j]}<br>Sample ID: {df.index[i]}<br>CNV Call: {hover_map[z_value]}<br>Copy Value: {copy_value}') 
                """
                # --- NEW: Safely format to 3 decimal places ---
                copy_display = safe_format_copy(copy_value)

                if copy_display == "N/A":
                    row_text.append(f'Gene Name: {df.columns[j]}<br>Sample ID: {df.index[i]}<br>CNV Call: {hover_map[z_value]}')
                else:
                    row_text.append(f'Gene Name: {df.columns[j]}<br>Sample ID: {df.index[i]}<br>CNV Call: {hover_map[z_value]}<br>Copy Value: {copy_display}')
            hover_text.append(row_text)

    return hover_text

        
class CustomView(TemplateView):
    def get(self, request, *args, **kwargs):
        table = BrowseSamplesTable(Pdx.objects.all())
        
        samples = RequestConfig(request).configure(table)
        context = {'samples': samples}
        return render(request, 'pdx/browse_update_pdx.html', context)
   
    def findDataResult (request,pdx_id, sample):
        pdx_obj = Pdx.objects.filter(pdx_id=pdx_id).first()
        sample_obj = TumorSample.objects.filter(id=sample).first()
        
        # Get the patient ID and then the patient object, if it exists
        patient_id = TumorSample.objects.filter(id=sample).values_list('patient', flat=True).first()
        patient_obj = Patient.objects.filter(id=patient_id).first() if patient_id else None
        
        # Get the clinical object if it exists
        clinical_obj = Clinical.objects.filter(sample_id=sample).first()
        
        # TODO: Remove the temporary feature 
        # temporary feature to protect standard test data
        bUpdate = False
        bDisabled = True 
        dateMeta = datetime(2022,5,2)
        # Ensure both are offset-naive or both are offset-aware before comparison
        # Convert pdx_obj_dCreated to offset-naive by removing the timezone info
        if pdx_obj.dCreated.replace(tzinfo=None) > dateMeta:
            bUpdate = True
            bDisabled = False 
        
        # Handle the pdxBio object
        pdx_Bio_id = Pdx.objects.filter(pdx_id=pdx_id).values_list('id', flat=True).first()
        pdxBio_obj = PdxBiomarkers.objects.filter(id=pdx_Bio_id).first()
        if not pdxBio_obj and pdx_Bio_id:
            timeNow = timezone.now()
            pdxBio_obj = PdxBiomarkers(id=pdx_Bio_id, dCreated=timeNow, dAudit=timeNow)
            pdxBio_obj.save()
            
        # Initialize forms or set them to None if the related object is None
        form_pdxBio = PDXBioMarkerUpdateForm(request.POST or None, instance=pdxBio_obj) if pdxBio_obj else None
        form_sample = TumorSampleUpdateForm(request.POST or None, instance=sample_obj) if sample_obj else None
        form_patient = PatientUpdateForm(request.POST or None, instance=patient_obj) if patient_obj else None
        form_pdx = PdxUpdateForm(request.POST or None, instance=pdx_obj) if pdx_obj else None
        form_clinical = ClinicalUpdateForm(request.POST or None, instance=clinical_obj) if clinical_obj else None
        
        # Update disabled fields
        if form_pdxBio:
            form_pdxBio = CustomView.UpdatedisabledField(form_pdxBio, bDisabled)
        if form_sample:
            form_sample = CustomView.UpdatedisabledField(form_sample, bDisabled)
        if form_patient:
            form_patient = CustomView.UpdatedisabledField(form_patient, bDisabled)
        if form_pdx:
            form_pdx = CustomView.UpdatedisabledField(form_pdx, bDisabled)
        if form_clinical:
            form_clinical = CustomView.UpdatedisabledField(form_clinical, bDisabled)

        
        # Handle form submissions
        if form_sample and form_sample.is_valid():
            instance = form_sample.save(commit=False)
            instance.dAudit = timezone.now()
            instance.save()
            message = f'You have updated sample information on Tumour sample ID: {sample}'
            return render(request, 'pdx/update_success.html', {'message': message}) 
        elif form_patient and form_patient.is_valid():
            CustomView.saveFormWithTime(form_patient)
            patient = form_patient.cleaned_data.get('patient_number', 'unknown')
            message = f'You have updated patient information on Patient number: {patient}'
            return render(request, 'pdx/update_success.html', {'message': message}) 
        elif form_pdx and form_pdx.is_valid() and (form_pdxBio and form_pdxBio.is_valid()):
            CustomView.saveFormWithTime(form_pdx)
            CustomView.saveFormWithTime(form_pdxBio)
            message = f'You have updated PDX and Biomarkers information on PDX details ID: {pdx_id}'
            return render(request, 'pdx/update_success.html', {'message': message}) 
        elif form_clinical and form_clinical.is_valid():
            CustomView.saveFormWithTime(form_clinical)
            message = f'You have updated Clinical information on Tumour sample ID: {sample}'
            return render(request, 'pdx/update_success.html', {'message': message})
        
            
        context = {'form_pdx': form_pdx, 'form_pdxBio':form_pdxBio, 'form_sample':form_sample, 'form_patient': form_patient, 'form_clinical':form_clinical, 'bUpdate':bUpdate, 'pdx_obj': pdx_obj}
        return render(request, 'pdx/update_Data_Tab.html', context) 

    def UpdatedisabledField (form, bDisabled):
        for fieldname in form.fields:
            form.fields[fieldname].disabled = bDisabled
        return form
    def saveFormWithTime(form):
        instance = form.save(commit = False)
        timeNow = timezone.now()
        instance.dAudit = timeNow
        instance.save()
        
    
        

def plot(fig, *args, filename="pdxAtlas_plot", **kwargs):
    try:
        # If passed a dict (common with plot({data, layout})), ensure layout.font is Arial
        if isinstance(fig, dict):
            layout = fig.get("layout")
            if isinstance(layout, go.Layout):
                layout.update(font=dict(family="Arial"),
                              title_font=dict(family="Arial"))
            elif isinstance(layout, dict):
                if "font" in layout and isinstance(layout["font"], dict):
                    layout["font"].update({"family": "Arial"})
                else:
                    layout["font"] = {"family": "Arial"}
                # Ensure title font
                if "title" in layout and isinstance(layout["title"], dict):
                    if "font" in layout["title"] and isinstance(layout["title"]["font"], dict):
                        layout["title"]["font"].update({"family": "Arial"})
                    else:
                        layout["title"]["font"] = {"family": "Arial"}
                # Ensure axis fonts
                for axis_key in ("xaxis", "yaxis"):
                    axis_obj = layout.get(axis_key, {}) if isinstance(layout.get(axis_key), dict) else {}
                    title_obj = axis_obj.get("title", {}) if isinstance(axis_obj.get("title"), dict) else axis_obj.get("title", {})
                    # Normalize to dict with font
                    if isinstance(title_obj, dict):
                        if "font" in title_obj and isinstance(title_obj["font"], dict):
                            title_obj["font"].update({"family": "Arial"})
                        else:
                            title_obj["font"] = {"family": "Arial"}
                    else:
                        title_obj = {"font": {"family": "Arial"}}
                    axis_obj["title"] = title_obj
                    tickfont_obj = axis_obj.get("tickfont", {}) if isinstance(axis_obj.get("tickfont"), dict) else {}
                    tickfont_obj.update({"family": "Arial"})
                    axis_obj["tickfont"] = tickfont_obj
                    layout[axis_key] = axis_obj
            else:
                fig["layout"] = go.Layout(font=dict(family="Arial"),
                                           title_font=dict(family="Arial"))
        else:
            fig.update_layout(font=dict(family="Arial"),
                              title_font=dict(family="Arial"))
            fig.update_xaxes(title_font=dict(family="Arial"), tickfont=dict(family="Arial"))
            fig.update_yaxes(title_font=dict(family="Arial"), tickfont=dict(family="Arial"))
    except Exception:
        pass
    # --- KEY FIX ---
    # Never re-embed the ~3-4MB Plotly.js library inline for every single figure.
    # Load it once from the CDN in the base template (right.html) instead, and
    # tell every generated figure div to assume it's already present on the page.
    #kwargs.setdefault('include_plotlyjs', False)
    #kwargs.setdefault('config', {'displaylogo': False})
    #return _plot(fig, *args, **kwargs)
    # --- KEY FIX & CONFIGURATION ---
    # 1. Never re-embed the ~3-4MB Plotly.js library inline
    kwargs.setdefault('include_plotlyjs', False)
    
    # 2. Get the config dict if it exists, or create an empty one using setdefault
    config = kwargs.setdefault('config', {})
    
    # 3. Use setdefault INSIDE the config dict to safely add our settings
    config.setdefault('displaylogo', False)
    
    # 4. Safely set the filename download options
    image_opts = config.setdefault('toImageButtonOptions', {})
    image_opts['format'] = 'png'
    image_opts['filename'] = filename

    return _plot(fig, *args, **kwargs)
